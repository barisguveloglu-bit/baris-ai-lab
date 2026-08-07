"""Reranking — son eleme.

Arama katmanı hızlı ama kaba: 20 aday getirir, sıralaması kusurludur.
Reranker bu 20 adayı tek tek soruyla karşılaştırıp yeniden sıralar. Pahalı
olduğu için 20 adaya uygulanır, tüm korpusa değil.

Anthropic'in Contextual Retrieval ölçümünde son %18'lik iyileşme buradan
geliyordu: hibrit arama başarısızlığı %5.7'den %2.9'a indiriyor, reranking
%1.9'a indiriyor.

İki uygulama var:
  - ClaudeReranker (varsayılan): elindeki ANTHROPIC_API_KEY ile çalışır,
    yeni bir sağlayıcı gerektirmez.
  - VoyageReranker: rerank-2.5; daha ucuz ve hızlı, ayrı anahtar ister.
"""

from typing import Protocol
import os

from .store import Hit

# Adayları kısaltıyoruz: reranker'a tam metin göndermek maliyeti şişirir,
# alaka kararı için ilk birkaç yüz karakter genelde yeterli.
SNIPPET_CHARS = 600
CLAUDE_MODEL = "claude-opus-5"
VOYAGE_RERANK_MODEL = os.environ.get("RAG_RERANK_MODEL", "rerank-2.5")


class Reranker(Protocol):
    name: str

    def rerank(self, query: str, hits: list[Hit], top_k: int) -> list[Hit]: ...


def _snippet(hit: Hit) -> str:
    head = f"{hit.chunk.source}"
    if hit.chunk.heading:
        head += f" — {hit.chunk.heading}"
    body = " ".join(hit.chunk.text.split())[:SNIPPET_CHARS]
    return f"{head}\n{body}"


# --- Claude tabanlı reranker ---

CLAUDE_SYSTEM = """Sana bir soru ve numaralandırılmış aday metin parçaları veriliyor.
Her adayın soruyu cevaplamaya ne kadar yaradığını puanla:

  3 = soruyu doğrudan cevaplıyor
  2 = kısmen cevaplıyor veya önemli bir parçasını içeriyor
  1 = konuyla ilgili ama soruyu cevaplamıyor
  0 = alakasız

Her aday için tam olarak bir puan ver, hiçbirini atlama. Adayın uzunluğuna
veya üslubuna göre değil, sadece soruya yararına göre puanla."""

CLAUDE_SCHEMA = {
    "type": "object",
    "properties": {
        "scores": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "score": {"type": "integer", "enum": [0, 1, 2, 3]},
                },
                "required": ["index", "score"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["scores"],
    "additionalProperties": False,
}


class ClaudeReranker:
    """Claude ile listwise reranking — tek çağrıda tüm adayları puanlar."""

    name = "claude"

    def __init__(self, client=None, model: str = CLAUDE_MODEL):
        self.model = model
        # Kimlik bilgisini burada doğruluyoruz, ilk çağrıda değil. Yapılandırma
        # hatası sessizce bozulmuş sıralamaya değil, net bir mesaja dönüşmeli —
        # aşağıdaki graceful degradation sadece MODEL ÇIKTISI kusurlu olduğunda
        # devreye girer, anahtar eksikliğinde değil.
        if client is None:
            import anthropic

            client = anthropic.Anthropic()
            if not (client.api_key or client.auth_token):
                raise RuntimeError(
                    "Claude reranker için kimlik bulunamadı.\n"
                    "  ANTHROPIC_API_KEY tanımla, ya da `ant auth login` çalıştır.\n"
                    "  Anahtarsız devam etmek için: --mode hybrid"
                )
        self._client = client

    def _get_client(self):
        return self._client

    def rerank(self, query: str, hits: list[Hit], top_k: int) -> list[Hit]:
        import json

        if len(hits) <= 1:
            return hits[:top_k]

        candidates = "\n\n".join(f"[{i}] {_snippet(h)}" for i, h in enumerate(hits))
        response = self._get_client().messages.create(
            model=self.model,
            max_tokens=4000,
            system=CLAUDE_SYSTEM,
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": CLAUDE_SCHEMA}},
            messages=[{"role": "user", "content": f"SORU: {query}\n\nADAYLAR\n\n{candidates}"}],
        )

        # Reranker başarısız olursa arama sonucunu bozmak yerine olduğu gibi
        # bırakıyoruz — kötü sıralama, sıralama yokluğundan iyidir.
        if response.stop_reason == "refusal":
            return hits[:top_k]

        text = next((b.text for b in response.content if b.type == "text"), "")
        try:
            scores = {item["index"]: item["score"] for item in json.loads(text)["scores"]}
        except (json.JSONDecodeError, KeyError, TypeError):
            return hits[:top_k]

        # Puanlanmayan aday -1 alır ve sona düşer; eşitlikte özgün sıra korunur.
        order = sorted(range(len(hits)), key=lambda i: (-scores.get(i, -1), i))
        return [Hit(chunk=hits[i].chunk, score=float(scores.get(i, -1))) for i in order[:top_k]]


# --- Voyage tabanlı reranker ---


class VoyageReranker:
    """Voyage rerank-2.5 — amaca özel eğitilmiş, ucuz ve hızlı."""

    name = "voyage"

    def __init__(self, model: str = VOYAGE_RERANK_MODEL):
        try:
            import voyageai
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("voyageai kurulu değil: pip install voyageai") from exc
        if not os.environ.get("VOYAGE_API_KEY"):
            raise RuntimeError("VOYAGE_API_KEY tanımlı değil (Voyage reranker yerel çalışmaz).")
        self.model = model
        self._client = voyageai.Client()

    def rerank(self, query: str, hits: list[Hit], top_k: int) -> list[Hit]:
        if len(hits) <= 1:
            return hits[:top_k]
        documents = [_snippet(h) for h in hits]
        result = self._client.rerank(query, documents, model=self.model, top_k=top_k)
        return [Hit(chunk=hits[r.index].chunk, score=r.relevance_score) for r in result.results]


def get_reranker(name: str = "claude", client=None) -> Reranker:
    if name == "claude":
        return ClaudeReranker(client=client)
    if name == "voyage":
        return VoyageReranker()
    raise ValueError(f"Bilinmeyen reranker: {name!r} (claude | voyage)")
