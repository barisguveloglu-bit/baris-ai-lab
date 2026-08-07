"""Arama hattı — üç mod, tek arayüz.

    bm25    : sadece kelime eşleştirme (anahtarsız, ücretsiz)
    hybrid  : BM25 + embedding, RRF ile birleştirilmiş
    rerank  : hybrid + son eleme

Üçü de `search(query, k) -> list[Hit]` sözleşmesine uyar, böylece answer.py
ve eval katmanı hangi modun çalıştığını bilmek zorunda kalmaz.

Neden RRF (Reciprocal Rank Fusion): BM25 skoru sınırsız bir sayı, kosinüs
benzerliği -1 ile 1 arasında. Bunları doğrudan toplayamazsın, normalize
etmek de korpusa göre değişen kırılgan bir iş. RRF skorları tamamen atıp
sadece SIRALARA bakar — ölçek problemi ortadan kalkar.
"""

from dataclasses import dataclass

from .embed import Embedder, VectorIndex
from .rerank import Reranker
from .store import Hit, Index

MODES = ("bm25", "hybrid", "rerank")

# RRF sabiti. 60 literatürdeki standart varsayılan: ilk sıraların üstünlüğünü
# korurken kuyruğun tamamen ezilmesini engelleyecek kadar büyük.
RRF_K = 60

# Reranker'a kaç aday gider. Arama derinliği (fetch_k) döndürülen sonuçtan
# (k) fazla olmalı: reranker'ın düzeltecek bir şeyi olsun diye.
DEFAULT_FETCH_K = 20


def rrf_fuse(
    rankings: list[list[str]],
    weights: list[float] | None = None,
    rrf_k: int = RRF_K,
) -> list[tuple[str, float]]:
    """Birden fazla sıralamayı tek sıralamada birleştirir.

    rankings: her biri sıralı chunk_id listesi (en iyi ilk)
    Dönen: (chunk_id, füzyon_skoru) — skora göre azalan.
    """
    weights = weights or [1.0] * len(rankings)
    scores: dict[str, float] = {}
    for ranking, weight in zip(rankings, weights):
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + weight / (rrf_k + rank)
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))


@dataclass
class Retriever:
    """Arama modlarını birleştiren tek giriş noktası."""

    index: Index
    mode: str = "bm25"
    vectors: VectorIndex | None = None
    embedder: Embedder | None = None
    reranker: Reranker | None = None
    fetch_k: int = DEFAULT_FETCH_K
    weights: tuple[float, float] = (1.0, 1.0)  # (bm25, embedding)

    def __post_init__(self):
        if self.mode not in MODES:
            raise ValueError(f"Bilinmeyen mod: {self.mode!r} ({' | '.join(MODES)})")
        if self.mode in ("hybrid", "rerank") and (self.vectors is None or self.embedder is None):
            raise ValueError(
                f"'{self.mode}' modu vektör indeksi ister.\n"
                "Önce çalıştır: python -m rag.cli embed"
            )
        if self.mode == "rerank" and self.reranker is None:
            raise ValueError("'rerank' modu bir reranker ister.")

    @property
    def description(self) -> str:
        if self.mode == "bm25":
            return "BM25"
        base = f"BM25 + {self.embedder.name} (RRF)"
        return base if self.mode == "hybrid" else f"{base} + {self.reranker.name} rerank"

    def _fused(self, query: str, n: int) -> list[Hit]:
        by_id = {c.id: c for c in self.index.chunks}

        bm25_ranking = [h.chunk.id for h in self.index.search(query, k=self.fetch_k)]
        query_vector = self.embedder.embed_query(query)
        vector_ranking = [cid for cid, _ in self.vectors.search_ids(query_vector, k=self.fetch_k)]

        fused = rrf_fuse([bm25_ranking, vector_ranking], weights=list(self.weights))
        return [Hit(chunk=by_id[cid], score=score) for cid, score in fused[:n] if cid in by_id]

    def search(self, query: str, k: int = 5) -> list[Hit]:
        if self.mode == "bm25":
            return self.index.search(query, k=k)
        if self.mode == "hybrid":
            return self._fused(query, n=k)
        # rerank: geniş getir, dar ele
        candidates = self._fused(query, n=self.fetch_k)
        return self.reranker.rerank(query, candidates, top_k=k)


def build_retriever(
    index: Index,
    mode: str = "bm25",
    vectors: VectorIndex | None = None,
    reranker_name: str = "claude",
    client=None,
    fetch_k: int = DEFAULT_FETCH_K,
) -> Retriever:
    """Moda göre gereken parçaları kurar. Sadece gerektiğinde import eder."""
    embedder = None
    reranker = None

    if mode in ("hybrid", "rerank"):
        from .embed import VoyageEmbedder

        model = vectors.model if vectors else None
        embedder = VoyageEmbedder(model) if model else VoyageEmbedder()

    if mode == "rerank":
        from .rerank import get_reranker

        reranker = get_reranker(reranker_name, client=client)

    return Retriever(
        index=index,
        mode=mode,
        vectors=vectors,
        embedder=embedder,
        reranker=reranker,
        fetch_k=fetch_k,
    )
