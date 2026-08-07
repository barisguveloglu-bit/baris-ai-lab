"""Doküman -> chunk.

Chunking'i basit ama başlık-duyarlı tutuyoruz: Markdown başlıkları doğal
sınırlar, önce onlardan bölüyoruz. Bir bölüm hâlâ çok büyükse paragraf
sınırlarından, üst üste binmeli (overlap) şekilde ikinci kez bölüyoruz.

Neden overlap: bir cevabın yarısı chunk sonunda, yarısı başındaysa hiçbir
chunk tek başına soruyu cevaplayamaz. Overlap bu sınır kayıplarını kapatır.
"""

from dataclasses import dataclass, asdict
import re

MAX_CHARS = 1200
OVERLAP_CHARS = 200

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$", re.MULTILINE)


@dataclass(frozen=True)
class Chunk:
    id: str
    source: str  # dosya adı, ör. "rag-notlari.md"
    heading: str  # ait olduğu başlık ("" olabilir)
    text: str

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "Chunk":
        return Chunk(id=d["id"], source=d["source"], heading=d["heading"], text=d["text"])


def _split_by_heading(text: str) -> list[tuple[str, str]]:
    """(başlık, gövde) çiftleri döner. İlk başlıktan önceki metin "" başlığı alır."""
    matches = list(_HEADING.finditer(text))
    if not matches:
        return [("", text)]

    sections: list[tuple[str, str]] = []
    preamble = text[: matches[0].start()].strip()
    if preamble:
        sections.append(("", preamble))

    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[m.end() : end].strip()
        if body:
            sections.append((m.group(2).strip(), body))
    return sections


def _split_by_size(body: str, max_chars: int, overlap: int) -> list[str]:
    """Paragraf sınırlarını koruyarak boyuta göre böler."""
    if len(body) <= max_chars:
        return [body]

    paragraphs = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
    pieces: list[str] = []
    current = ""

    for para in paragraphs:
        candidate = f"{current}\n\n{para}" if current else para
        if len(candidate) <= max_chars:
            current = candidate
            continue
        if current:
            pieces.append(current)
            # Önceki parçanın kuyruğunu yeni parçanın başına taşı.
            tail = current[-overlap:] if overlap else ""
            current = f"{tail}\n\n{para}" if tail else para
        else:
            # Tek paragraf bile sığmıyor: sert kes.
            for i in range(0, len(para), max_chars):
                pieces.append(para[i : i + max_chars])
            current = ""

    if current:
        pieces.append(current)
    return pieces


def chunk_document(
    source: str,
    text: str,
    max_chars: int = MAX_CHARS,
    overlap: int = OVERLAP_CHARS,
) -> list[Chunk]:
    """Bir dokümanı chunk listesine çevirir."""
    chunks: list[Chunk] = []
    for heading, body in _split_by_heading(text):
        for piece in _split_by_size(body, max_chars, overlap):
            piece = piece.strip()
            if not piece:
                continue
            chunk_id = f"{source}#{len(chunks)}"
            chunks.append(Chunk(id=chunk_id, source=source, heading=heading, text=piece))
    return chunks
