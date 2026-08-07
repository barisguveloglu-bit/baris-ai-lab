"""Komut satırı arayüzü.

    python -m rag.cli ingest data/docs                  # indeksle (BM25)
    python -m rag.cli embed                             # vektörleri üret
    python -m rag.cli search "soru" --mode hybrid       # ara
    python -m rag.cli ask "soru" --mode rerank          # ara + cevapla
"""

import argparse
import sys
from pathlib import Path

from .chunk import chunk_document
from .retrieve import MODES, build_retriever
from .store import Index

DEFAULT_INDEX = Path("index/index.json")
DEFAULT_VECTORS = Path("index/vectors.json")
DOC_SUFFIXES = {".md", ".txt", ".markdown"}


def _load_index(path_str: str) -> Index | None:
    path = Path(path_str)
    if not path.exists():
        print(
            f"İndeks yok: {path}\nÖnce çalıştır: python -m rag.cli ingest data/docs",
            file=sys.stderr,
        )
        return None
    return Index.load(path)


def _load_vectors(path_str: str, mode: str):
    """Hibrit/rerank modları için vektör indeksini yükler."""
    if mode == "bm25":
        return None

    from .embed import VectorIndex

    path = Path(path_str)
    if not path.exists():
        print(
            f"Vektör indeksi yok: {path}\n"
            f"'{mode}' modu için önce çalıştır: python -m rag.cli embed",
            file=sys.stderr,
        )
        return False  # False = hata, None = gerekmiyor
    return VectorIndex.load(path)


def _build(args) -> object | None:
    """CLI argümanlarından retriever kurar; hata varsa None döner."""
    index = _load_index(args.index)
    if index is None:
        return None

    vectors = _load_vectors(args.vectors, args.mode)
    if vectors is False:
        return None

    try:
        return build_retriever(
            index, mode=args.mode, vectors=vectors, reranker_name=args.reranker
        )
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return None


def cmd_ingest(args: argparse.Namespace) -> int:
    source_dir = Path(args.source)
    if not source_dir.is_dir():
        print(f"Klasör bulunamadı: {source_dir}", file=sys.stderr)
        return 1

    files = sorted(p for p in source_dir.rglob("*") if p.suffix.lower() in DOC_SUFFIXES)
    if not files:
        print(f"{source_dir} içinde işlenecek doküman yok.", file=sys.stderr)
        return 1

    chunks = []
    for path in files:
        doc_chunks = chunk_document(path.name, path.read_text(encoding="utf-8"))
        chunks.extend(doc_chunks)
        print(f"  {path.name}: {len(doc_chunks)} chunk")

    Index(chunks).save(Path(args.index))
    print(f"\n{len(files)} doküman, {len(chunks)} chunk -> {args.index}")

    if Path(args.vectors).exists():
        print("Not: vektör indeksi artık eski. Tazelemek için: python -m rag.cli embed")
    return 0


def cmd_embed(args: argparse.Namespace) -> int:
    index = _load_index(args.index)
    if index is None:
        return 1

    from .embed import VectorIndex, VoyageEmbedder

    try:
        embedder = VoyageEmbedder(args.model) if args.model else VoyageEmbedder()
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    where = "yerel" if getattr(embedder, "is_local", False) else "API"
    print(f"{len(index)} chunk gömülüyor — model {embedder.name} ({where})...")
    if embedder.is_local:
        print("(ilk çalıştırmada model indirilecek, biraz sürebilir)")

    vectors = VectorIndex.build(index.chunks, embedder)
    vectors.save(Path(args.vectors))
    dim = len(next(iter(vectors.vectors.values()), []))
    print(f"{len(vectors.vectors)} vektör ({dim} boyut) -> {args.vectors}")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    retriever = _build(args)
    if retriever is None:
        return 1

    hits = retriever.search(args.question, k=args.k)
    print(f"mod: {retriever.description}\n")
    if not hits:
        print("Eşleşme yok.")
        return 0

    for i, hit in enumerate(hits, start=1):
        title = hit.chunk.source + (f" — {hit.chunk.heading}" if hit.chunk.heading else "")
        preview = " ".join(hit.chunk.text.split())[:160]
        print(f"[{i}] {title}  (skor {hit.score:.4f})")
        print(f"    {preview}...\n")
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    retriever = _build(args)
    if retriever is None:
        return 1

    from .answer import answer

    result = answer(retriever, args.question, k=args.k)
    if result.refused:
        print("Model bu isteği reddetti (stop_reason=refusal).", file=sys.stderr)
        return 2

    print(result.text)
    print(f"\n--- kaynaklar ({retriever.description}) ---")
    for i, hit in enumerate(result.hits, start=1):
        title = hit.chunk.source + (f" — {hit.chunk.heading}" if hit.chunk.heading else "")
        print(f"[{i}] {title}")
    if result.usage:
        print(
            f"\ntoken: {result.usage['input_tokens']} girdi / "
            f"{result.usage['output_tokens']} çıktı"
        )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rag", description="Küçük bir RAG hattı")
    parser.add_argument("--index", default=str(DEFAULT_INDEX))
    parser.add_argument("--vectors", default=str(DEFAULT_VECTORS))
    sub = parser.add_subparsers(dest="command", required=True)

    def add_search_flags(p):
        p.add_argument("-k", type=int, default=5, help="kaç sonuç")
        p.add_argument("--mode", choices=MODES, default="bm25")
        p.add_argument("--reranker", choices=("claude", "voyage"), default="claude")

    p_ingest = sub.add_parser("ingest", help="dokümanları indeksle")
    p_ingest.add_argument("source", nargs="?", default="data/docs")
    p_ingest.set_defaults(func=cmd_ingest)

    p_embed = sub.add_parser("embed", help="chunk vektörlerini üret")
    p_embed.add_argument("--model", default=None, help="embedding modeli")
    p_embed.set_defaults(func=cmd_embed)

    p_search = sub.add_parser("search", help="sadece ara (cevap üretmez)")
    p_search.add_argument("question")
    add_search_flags(p_search)
    p_search.set_defaults(func=cmd_search)

    p_ask = sub.add_parser("ask", help="ara ve Claude ile cevapla")
    p_ask.add_argument("question")
    add_search_flags(p_ask)
    p_ask.set_defaults(func=cmd_ask)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
