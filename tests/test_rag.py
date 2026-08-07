"""Model çağırmayan testler — saniyeler içinde koşar, API anahtarı istemez."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evals.metrics import reciprocal_rank, recall_at_k  # noqa: E402
from rag.chunk import chunk_document  # noqa: E402
from rag.store import Index  # noqa: E402
from rag.text import normalize, tokenize  # noqa: E402


def test_turkish_lowercase():
    # str.lower() burada bozuk sonuç verir; normalize doğrusunu yapmalı.
    assert normalize("İSTANBUL") == "istanbul"
    assert normalize("IŞIK") == "ışık"
    assert normalize("ÇĞÖŞÜ") == "çğöşü"


def test_tokenize_drops_stopwords_and_adds_stems():
    terms = tokenize("Modelin ve chunk boyutu")
    assert "ve" not in terms  # stopword
    assert "modelin" in terms
    assert "model" in terms  # kaba gövde (ilk 5 harf)
    assert "chunk" in terms


def test_stemming_matches_inflected_forms():
    # "modelden" ile "modelin" ortak gövdeden eşleşmeli.
    assert set(tokenize("modelden")) & set(tokenize("modelin"))


def test_chunking_splits_on_headings():
    doc = "# Bir\n\nBirinci gövde.\n\n## İki\n\nİkinci gövde."
    chunks = chunk_document("test.md", doc)
    assert [c.heading for c in chunks] == ["Bir", "İki"]
    assert all(c.source == "test.md" for c in chunks)
    assert len({c.id for c in chunks}) == len(chunks)  # id'ler tekil


def test_chunking_respects_max_chars_with_overlap():
    doc = "# Başlık\n\n" + "\n\n".join(f"Paragraf {i}. " + "dolgu " * 40 for i in range(10))
    chunks = chunk_document("big.md", doc, max_chars=500, overlap=100)
    assert len(chunks) > 1
    assert all(len(c.text) <= 700 for c in chunks)  # 500 + overlap payı


def test_index_finds_relevant_chunk():
    chunks = chunk_document(
        "notlar.md",
        "# Chunking\n\nOverlap sınır kaybını önler.\n\n# Maliyet\n\nCache okuma onda birdir.",
    )
    index = Index(chunks)
    hits = index.search("cache okuma maliyeti", k=2)
    assert hits, "sonuç dönmeli"
    assert hits[0].chunk.heading == "Maliyet"


def test_index_roundtrip(tmp_path):
    chunks = chunk_document("a.md", "# X\n\nBM25 terim eşleştirir.")
    path = tmp_path / "index.json"
    Index(chunks).save(path)
    loaded = Index.load(path)
    assert len(loaded) == len(chunks)
    assert loaded.search("BM25", k=1)[0].chunk.text == chunks[0].text


def test_empty_query_returns_nothing():
    index = Index(chunk_document("a.md", "# X\n\nBir metin."))
    assert index.search("", k=5) == []


def test_recall_and_mrr():
    assert recall_at_k(["a.md", "b.md"], ["b.md"], k=2) == 1.0
    assert recall_at_k(["a.md", "b.md"], ["b.md"], k=1) == 0.0
    assert reciprocal_rank(["a.md", "b.md"], ["b.md"]) == 0.5
    assert reciprocal_rank(["a.md"], ["z.md"]) == 0.0
    # Cevabı olmayan sorular metriğe girmez.
    assert recall_at_k(["a.md"], [], k=5) == 0.0
