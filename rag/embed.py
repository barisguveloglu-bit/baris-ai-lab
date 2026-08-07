"""Embedding katmanı — anlamsal arama.

BM25 kelime eşleştirir, embedding anlam eşleştirir. "Araba nasıl çalışır"
sorgusuyla "otomobil motoru" metnini BM25 kaçırır, embedding yakalar.
İkisi birbirinin körlüğünü kapatır — füzyon için bkz. rag/retrieve.py.

Sağlayıcı olarak Voyage kullanıyoruz; Anthropic'in Contextual Retrieval
yazısında ölçüm yaptığı sağlayıcı da bu.

İki çalışma şekli var:
  - voyage-4-nano  -> tamamen YEREL çalışır, API anahtarı istemez
                      (pip install "voyageai[local]")
  - voyage-3.5 vb. -> API üzerinden, VOYAGE_API_KEY gerekir

Model adları zamanla değişiyor; ikisi de RAG_EMBED_MODEL ortam değişkeniyle
ezilebilir, böylece bir yeniden adlandırma kodu bozmaz.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
import json
import math
import os

from .chunk import Chunk
from .store import Hit

# Yerel varsayılan: anahtar istemediği için "hemen dene" yolu bu.
DEFAULT_MODEL = os.environ.get("RAG_EMBED_MODEL", "voyage-4-nano")
LOCAL_MODELS = frozenset({"voyage-4-nano"})
BATCH_SIZE = 128


class Embedder(Protocol):
    """Herhangi bir embedding sağlayıcısının uyması gereken sözleşme."""

    name: str

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class VoyageEmbedder:
    """Voyage embedding modeli (yerel veya API)."""

    def __init__(self, model: str = DEFAULT_MODEL):
        try:
            import voyageai
        except ImportError as exc:  # pragma: no cover - kurulum yolu
            raise RuntimeError(
                "voyageai kurulu değil.\n"
                '  Yerel (anahtarsız):  pip install "voyageai[local]"\n'
                "  API üzerinden:       pip install voyageai  + VOYAGE_API_KEY"
            ) from exc

        self.name = model
        self.is_local = model in LOCAL_MODELS
        if not self.is_local and not os.environ.get("VOYAGE_API_KEY"):
            raise RuntimeError(
                f"'{model}' API üzerinden çalışır ama VOYAGE_API_KEY tanımlı değil.\n"
                "Anahtarsız denemek için: RAG_EMBED_MODEL=voyage-4-nano"
            )
        # Yerel modelde anahtar gerekmiyor; istemci yine de yapılandırılıyor.
        self._client = voyageai.Client(api_key=os.environ.get("VOYAGE_API_KEY", "local"))

    def _embed(self, texts: list[str], input_type: str) -> list[list[float]]:
        vectors: list[list[float]] = []
        for i in range(0, len(texts), BATCH_SIZE):
            batch = texts[i : i + BATCH_SIZE]
            result = self._client.embed(texts=batch, model=self.name, input_type=input_type)
            vectors.extend(result.embeddings)
        return vectors

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        # input_type önemli: Voyage doküman ve sorguyu farklı kodlar,
        # doğru etiketi vermek retrieval kalitesini ölçülebilir artırır.
        return self._embed(texts, "document")

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text], "query")[0]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


@dataclass
class VectorIndex:
    """Chunk vektörleri + kosinüs araması.

    Saf Python; laboratuvar ölçeğinde (binlerce chunk) yeterli. Yüz binlere
    çıkarsan burayı faiss/pgvector ile değiştir — arayüz aynı kalır.
    """

    model: str
    vectors: dict[str, list[float]]  # chunk_id -> vektör

    @staticmethod
    def build(chunks: list[Chunk], embedder: Embedder) -> "VectorIndex":
        # Başlığı metne ekliyoruz: BM25 tarafında da öyle yapıyoruz, iki
        # arama aynı içeriği görsün diye.
        texts = [f"{c.heading}\n{c.text}".strip() for c in chunks]
        vectors = embedder.embed_documents(texts)
        return VectorIndex(
            model=embedder.name,
            vectors={c.id: v for c, v in zip(chunks, vectors)},
        )

    def search_ids(self, query_vector: list[float], k: int) -> list[tuple[str, float]]:
        scored = ((cid, cosine(query_vector, vec)) for cid, vec in self.vectors.items())
        return sorted(scored, key=lambda kv: (-kv[1], kv[0]))[:k]

    def search(self, query: str, k: int, embedder: Embedder, by_id: dict[str, Chunk]) -> list[Hit]:
        qv = embedder.embed_query(query)
        return [
            Hit(chunk=by_id[cid], score=score)
            for cid, score in self.search_ids(qv, k)
            if cid in by_id
        ]

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": 1, "model": self.model, "vectors": self.vectors}
        path.write_text(json.dumps(payload), encoding="utf-8")

    @staticmethod
    def load(path: Path) -> "VectorIndex":
        payload = json.loads(path.read_text(encoding="utf-8"))
        return VectorIndex(model=payload["model"], vectors=payload["vectors"])
