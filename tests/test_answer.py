"""answer + judge akışı — sahte istemciyle, API anahtarı gerektirmez.

Amaç modelin cevap kalitesini ölçmek değil (o evals/run.py --judge'ın işi);
istek/yanıt sözleşmesinin doğru kurulduğunu doğrulamak: prompt'a kaynaklar
giriyor mu, content blokları doğru okunuyor mu, refusal ele alınıyor mu.
"""

from pathlib import Path
from types import SimpleNamespace
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evals.judge import judge  # noqa: E402
from rag.answer import answer, format_context  # noqa: E402
from rag.chunk import chunk_document  # noqa: E402
from rag.store import Index  # noqa: E402

DOC = "# Maliyet\n\nCache okuma normal girdinin onda biridir.\n\n# Chunking\n\nOverlap sınır kaybını önler."


class FakeMessages:
    def __init__(self, text: str, stop_reason: str = "end_turn"):
        self.text = text
        self.stop_reason = stop_reason
        self.last_kwargs: dict = {}

    def create(self, **kwargs):
        self.last_kwargs = kwargs
        return SimpleNamespace(
            stop_reason=self.stop_reason,
            content=[SimpleNamespace(type="text", text=self.text)],
            usage=SimpleNamespace(input_tokens=100, output_tokens=20),
        )


class FakeClient:
    def __init__(self, text: str, stop_reason: str = "end_turn"):
        self.messages = FakeMessages(text, stop_reason)


def _index() -> Index:
    return Index(chunk_document("notlar.md", DOC))


def test_answer_puts_retrieved_chunks_in_prompt():
    client = FakeClient("Cache okuma onda birdir [1].")
    result = answer(_index(), "cache okuma maliyeti", k=2, client=client)

    prompt = client.messages.last_kwargs["messages"][0]["content"]
    assert "onda biridir" in prompt, "bulunan chunk prompt'a girmeli"
    assert "SORU: cache okuma maliyeti" in prompt
    assert result.text == "Cache okuma onda birdir [1]."
    assert result.sources == ["notlar.md"]
    assert result.usage["input_tokens"] == 100


def test_answer_handles_refusal_without_crashing():
    client = FakeClient("", stop_reason="refusal")
    result = answer(_index(), "cache maliyeti", client=client)  # eşleşen bir sorgu
    assert result.refused is True
    assert result.text == ""
    assert result.hits, "reddedilse de bulunan kaynaklar korunmalı"


def test_answer_with_no_hits_says_so_without_calling_model():
    client = FakeClient("çağrılmamalı")
    result = answer(Index([]), "hiçbir şey", client=client)
    assert result.text == "Bu bilgi verilen kaynaklarda yok."
    assert client.messages.last_kwargs == {}, "boş indekste model çağrılmamalı"


def test_format_context_numbers_sources_for_citation():
    hits = _index().search("cache", k=2)
    context = format_context(hits)
    assert context.startswith("[1] notlar.md — ")
    if len(hits) > 1:
        assert "[2] notlar.md" in context


def test_judge_parses_structured_verdict():
    payload = json.dumps({"groundedness": 2, "correctness": 1, "reason": "eksik ama dayanaklı"})
    client = FakeClient(payload)
    verdict = judge("soru", "cevap", "kaynak", expected="beklenen", client=client)

    assert (verdict.groundedness, verdict.correctness) == (2, 1)
    assert verdict.reason == "eksik ama dayanaklı"

    kwargs = client.messages.last_kwargs
    assert kwargs["output_config"]["format"]["type"] == "json_schema"
    assert "BEKLENEN İÇERİK" in kwargs["messages"][0]["content"]


def test_judge_handles_refusal():
    verdict = judge("s", "c", "k", client=FakeClient("", stop_reason="refusal"))
    assert verdict.groundedness == 0 and verdict.correctness == 0
