"""Retrieve + generate: bulunan chunk'ları Claude'a verip cevap üretir."""

from dataclasses import dataclass, field
from typing import Protocol

import anthropic

from .store import Hit

MODEL = "claude-opus-5"


class Searcher(Protocol):
    """`Index` (sadece BM25) ve `Retriever` (hibrit/rerank) bunu karşılar.

    Bu katman hangi arama modunun çalıştığını bilmez ve bilmemeli — mod
    değiştirmek cevap üretimini etkilemesin diye.
    """

    def search(self, query: str, k: int = 5) -> list[Hit]: ...

SYSTEM = """Sana numaralandırılmış kaynak parçaları ve bir soru veriliyor.

Kurallar:
- Cevabı YALNIZCA verilen kaynaklardan üret. Kaynaklarda olmayan bir şeyi
  kendi bilginden ekleme.
- Kullandığın her bilginin sonuna kaynak numarasını [1] biçiminde koy.
  Birden fazla kaynak kullandıysan [1][3] gibi yaz.
- Kaynaklar soruyu cevaplamaya yetmiyorsa, tahmin etme; şunu yaz:
  "Bu bilgi verilen kaynaklarda yok." ve varsa kısmen ilgili olanı belirt.
- Türkçe, sade ve kısa yaz. Soru ne kadarını gerektiriyorsa o kadar."""


@dataclass
class Answer:
    question: str
    text: str
    hits: list[Hit] = field(default_factory=list)
    refused: bool = False
    usage: dict = field(default_factory=dict)

    @property
    def sources(self) -> list[str]:
        """Cevabı üretirken bağlama giren dosya adları (tekrarsız, sıralı)."""
        seen: list[str] = []
        for hit in self.hits:
            if hit.chunk.source not in seen:
                seen.append(hit.chunk.source)
        return seen


def format_context(hits: list[Hit]) -> str:
    """Chunk'ları modelin atıf verebileceği numaralı bloklara çevirir."""
    blocks = []
    for i, hit in enumerate(hits, start=1):
        title = f"{hit.chunk.source}" + (f" — {hit.chunk.heading}" if hit.chunk.heading else "")
        blocks.append(f"[{i}] {title}\n{hit.chunk.text}")
    return "\n\n---\n\n".join(blocks)


def answer(
    searcher: Searcher,
    question: str,
    k: int = 5,
    client: anthropic.Anthropic | None = None,
    effort: str = "medium",
) -> Answer:
    """Soruyu arar ve Claude ile cevaplar.

    `searcher` bir `Index` (BM25) veya `Retriever` (hibrit/rerank) olabilir.
    """
    hits = searcher.search(question, k=k)
    if not hits:
        return Answer(question=question, text="Bu bilgi verilen kaynaklarda yok.", hits=[])

    client = client or anthropic.Anthropic()
    prompt = f"KAYNAKLAR\n\n{format_context(hits)}\n\n---\n\nSORU: {question}"

    response = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        output_config={"effort": effort},
        messages=[{"role": "user", "content": prompt}],
    )

    # Opus 5'te güvenlik sınıflandırıcıları isteği reddedebilir: HTTP 200 döner
    # ama content boş/kısmi olur. content[0]'a körlemesine erişmeden önce bak.
    if response.stop_reason == "refusal":
        return Answer(question=question, text="", hits=hits, refused=True)

    text = "\n".join(b.text for b in response.content if b.type == "text").strip()
    return Answer(
        question=question,
        text=text,
        hits=hits,
        usage={
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
        },
    )
