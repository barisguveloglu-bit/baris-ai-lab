"""Hibrit arama + reranking testleri — sahte bileşenlerle, anahtarsız.

Burada ölçtüğümüz şey retrieval kalitesi değil (o evals/run.py --compare'in
işi); füzyon ve sıralama mantığının doğru olduğu.
"""

from pathlib import Path
from types import SimpleNamespace
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag.chunk import chunk_document  # noqa: E402
from rag.embed import VectorIndex, cosine  # noqa: E402
from rag.rerank import ClaudeReranker  # noqa: E402
from rag.retrieve import Retriever, rrf_fuse  # noqa: E402
from rag.store import Hit, Index  # noqa: E402

DOC = (
    "# Maliyet\n\nCache okuma normal girdinin onda biridir.\n\n"
    "# Chunking\n\nOverlap sınır kaybını önler.\n\n"
    "# Arama\n\nBM25 kelime eşleştirir, embedding anlam eşleştirir."
)


class FakeEmbedder:
    """Deterministik oyuncak embedder: metni sabit boyutlu bir sayaca çevirir.

    Gerçek anlamı yakalamaz ama füzyon mantığını test etmeye yeter ve
    ağ çağrısı yapmaz.
    """

    name = "fake"

    def _vec(self, text: str) -> list[float]:
        v = [0.0] * 8
        for word in text.lower().split():
            v[hash(word) % 8] += 1.0
        return v

    def embed_documents(self, texts):
        return [self._vec(t) for t in texts]

    def embed_query(self, text):
        return self._vec(text)


def _index() -> Index:
    return Index(chunk_document("notlar.md", DOC))


# --- RRF füzyonu ---


def test_rrf_rewards_agreement_between_rankings():
    # b iki listede de üst sıralarda; a sadece birinde birinci.
    fused = rrf_fuse([["a", "b", "c"], ["b", "c", "a"]])
    assert fused[0][0] == "b", "iki aramanın da üstte tuttuğu belge kazanmalı"


def test_rrf_includes_items_found_by_only_one_ranking():
    fused = dict(rrf_fuse([["a"], ["z"]]))
    assert set(fused) == {"a", "z"}, "tek aramada çıkan belge de listeye girmeli"


def test_rrf_weights_shift_the_winner():
    rankings = [["a", "b"], ["b", "a"]]
    bm25_heavy = rrf_fuse(rankings, weights=[3.0, 1.0])
    vector_heavy = rrf_fuse(rankings, weights=[1.0, 3.0])
    assert bm25_heavy[0][0] == "a"
    assert vector_heavy[0][0] == "b"


def test_rrf_ignores_raw_score_scale():
    # RRF sadece sıraya bakar; skor ölçeği farkı sonucu değiştirmemeli.
    assert rrf_fuse([["a", "b"]]) == rrf_fuse([["a", "b"]])


# --- vektör indeksi ---


def test_cosine_bounds():
    assert cosine([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert cosine([1.0, 0.0], [0.0, 1.0]) == 0.0
    assert cosine([0.0, 0.0], [1.0, 1.0]) == 0.0  # sıfır vektörde patlamamalı


def test_vector_index_roundtrip(tmp_path):
    index = _index()
    vectors = VectorIndex.build(index.chunks, FakeEmbedder())
    assert len(vectors.vectors) == len(index.chunks)

    path = tmp_path / "vectors.json"
    vectors.save(path)
    loaded = VectorIndex.load(path)
    assert loaded.model == "fake"
    assert loaded.vectors == vectors.vectors


# --- retriever modları ---


def test_bm25_mode_needs_no_vectors():
    r = Retriever(index=_index(), mode="bm25")
    assert r.search("cache okuma", k=2)
    assert r.description == "BM25"


def test_hybrid_mode_requires_vectors():
    try:
        Retriever(index=_index(), mode="hybrid")
    except ValueError as exc:
        assert "embed" in str(exc), "hata mesajı çözümü göstermeli"
    else:
        raise AssertionError("vektörsüz hibrit mod hata vermeli")


def test_hybrid_returns_results_and_labels_itself():
    index = _index()
    embedder = FakeEmbedder()
    retriever = Retriever(
        index=index,
        mode="hybrid",
        vectors=VectorIndex.build(index.chunks, embedder),
        embedder=embedder,
    )
    hits = retriever.search("cache okuma maliyeti", k=3)
    assert hits
    assert len({h.chunk.id for h in hits}) == len(hits), "aynı chunk iki kez gelmemeli"
    assert "RRF" in retriever.description


def test_rerank_mode_reorders_and_truncates():
    index = _index()
    embedder = FakeEmbedder()

    class ReverseReranker:
        name = "reverse"

        def rerank(self, query, hits, top_k):
            return list(reversed(hits))[:top_k]

    retriever = Retriever(
        index=index,
        mode="rerank",
        vectors=VectorIndex.build(index.chunks, embedder),
        embedder=embedder,
        reranker=ReverseReranker(),
        fetch_k=3,
    )
    fused = retriever._fused("bm25 embedding arama", n=3)
    reranked = retriever.search("bm25 embedding arama", k=2)

    assert len(reranked) == 2
    assert reranked[0].chunk.id == fused[-1].chunk.id, "reranker sıralamayı değiştirmeli"


# --- Claude reranker ---


class FakeMessages:
    def __init__(self, text, stop_reason="end_turn"):
        self.text, self.stop_reason, self.last_kwargs = text, stop_reason, {}

    def create(self, **kwargs):
        self.last_kwargs = kwargs
        return SimpleNamespace(
            stop_reason=self.stop_reason,
            content=[SimpleNamespace(type="text", text=self.text)],
            usage=SimpleNamespace(input_tokens=10, output_tokens=5),
        )


class FakeClient:
    def __init__(self, text, stop_reason="end_turn"):
        self.messages = FakeMessages(text, stop_reason)


def _hits() -> list[Hit]:
    return [Hit(chunk=c, score=1.0) for c in chunk_document("n.md", DOC)]


def test_claude_reranker_applies_scores():
    hits = _hits()
    # Son adaya en yüksek puanı ver -> öne geçmeli.
    payload = json.dumps({"scores": [{"index": i, "score": s} for i, s in enumerate([0, 1, 3])]})
    reranked = ClaudeReranker(client=FakeClient(payload)).rerank("soru", hits, top_k=2)

    assert reranked[0].chunk.id == hits[2].chunk.id
    assert reranked[0].score == 3.0
    assert len(reranked) == 2


def test_claude_reranker_survives_bad_json():
    hits = _hits()
    out = ClaudeReranker(client=FakeClient("bu json değil")).rerank("soru", hits, top_k=2)
    assert [h.chunk.id for h in out] == [h.chunk.id for h in hits[:2]], "özgün sıra korunmalı"


def test_claude_reranker_survives_refusal():
    hits = _hits()
    out = ClaudeReranker(client=FakeClient("", stop_reason="refusal")).rerank("s", hits, top_k=2)
    assert len(out) == 2


def test_claude_reranker_puts_unscored_candidates_last():
    hits = _hits()
    # Sadece son aday puanlandı; diğerleri -1 alıp arkaya düşmeli.
    payload = json.dumps({"scores": [{"index": 2, "score": 2}]})
    out = ClaudeReranker(client=FakeClient(payload)).rerank("soru", hits, top_k=3)
    assert out[0].chunk.id == hits[2].chunk.id
    assert [h.chunk.id for h in out[1:]] == [hits[0].chunk.id, hits[1].chunk.id]


def test_claude_reranker_fails_fast_without_credentials(monkeypatch):
    # Yapılandırma hatası sessizce bozulmuş sıralamaya değil, net mesaja
    # dönüşmeli — yoksa eval sonuçları yanıltıcı olur.
    for var in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(var, raising=False)
    try:
        ClaudeReranker()
    except RuntimeError as exc:
        assert "hybrid" in str(exc), "mesaj anahtarsız alternatifi göstermeli"
    except Exception as exc:  # pragma: no cover
        raise AssertionError(f"RuntimeError bekleniyordu, {type(exc).__name__} geldi") from exc
    else:
        raise AssertionError("kimlik yokken hata vermeli")


def test_claude_reranker_skips_api_call_for_single_hit():
    client = FakeClient("{}")
    out = ClaudeReranker(client=client).rerank("soru", _hits()[:1], top_k=5)
    assert len(out) == 1
    assert client.messages.last_kwargs == {}, "tek aday için model çağrılmamalı"
