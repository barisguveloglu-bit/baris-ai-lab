"""BM25 tabanlı arama indeksi.

Neden BM25, neden embedding değil:

- Sıfır bağımlılık, sıfır API çağrısı, sıfır maliyet. Anahtar olmadan çalışır,
  testleri saniyeler içinde döner.
- Küçük/orta korpuslarda ve terim eşleşmesinin önemli olduğu alan diline
  (ürün adları, hata kodları, kısaltmalar) sahip verilerde embedding'e yakın,
  bazen daha iyi sonuç verir.
- Ölçümü (eval) önce buraya kurarsan, embedding eklediğinde "gerçekten daha
  iyi mi" sorusunu sayıyla cevaplayabilirsin. Tersi sırayla çalışmaz.

Embedding'e geçmek istediğinde `Index.search` imzasını koruyup içini
değiştirmen yeterli; üst katmanlar (answer, eval) aynı kalır.
"""

from dataclasses import dataclass
from pathlib import Path
import json
import math

from .chunk import Chunk
from .text import tokenize

K1 = 1.5
B = 0.75


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


class Index:
    """Bellekte BM25 indeksi; diske JSON olarak yazılır."""

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self._by_id = {c.id: c for c in chunks}

        # postings[term][chunk_id] = terim frekansı
        self._postings: dict[str, dict[str, int]] = {}
        self._lengths: dict[str, int] = {}

        for chunk in chunks:
            # Başlığı da indeksle: çoğu zaman en yoğun sinyal orada.
            terms = tokenize(f"{chunk.heading}\n{chunk.text}")
            self._lengths[chunk.id] = len(terms)
            for term in terms:
                self._postings.setdefault(term, {})
                self._postings[term][chunk.id] = self._postings[term].get(chunk.id, 0) + 1

        self._avgdl = (sum(self._lengths.values()) / len(self._lengths)) if self._lengths else 0.0

    def __len__(self) -> int:
        return len(self.chunks)

    def _idf(self, term: str) -> float:
        n_docs = len(self.chunks)
        df = len(self._postings.get(term, ()))
        if df == 0:
            return 0.0
        # Okapi BM25 IDF (tek terimli korpuslarda negatife düşmesin diye +1).
        return math.log(1 + (n_docs - df + 0.5) / (df + 0.5))

    def search(self, query: str, k: int = 5) -> list[Hit]:
        """Sorguya en uygun k chunk'ı skorla birlikte döner."""
        if not self.chunks:
            return []

        scores: dict[str, float] = {}
        for term in set(tokenize(query)):
            postings = self._postings.get(term)
            if not postings:
                continue
            idf = self._idf(term)
            for chunk_id, tf in postings.items():
                dl = self._lengths[chunk_id]
                norm = tf * (K1 + 1) / (tf + K1 * (1 - B + B * dl / self._avgdl))
                scores[chunk_id] = scores.get(chunk_id, 0.0) + idf * norm

        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
        return [Hit(chunk=self._by_id[cid], score=score) for cid, score in ranked]

    # --- kalıcılık ---

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": 1, "chunks": [c.to_dict() for c in self.chunks]}
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def load(path: Path) -> "Index":
        payload = json.loads(path.read_text(encoding="utf-8"))
        return Index([Chunk.from_dict(d) for d in payload["chunks"]])
