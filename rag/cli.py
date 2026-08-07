"""Komut satırı arayüzü.

    python -m rag.cli ingest data/docs
    python -m rag.cli search "prompt cache ne zaman işe yarar"
    python -m rag.cli ask "eval neden fine-tuning'den önce gelir"
"""

import argparse
import sys
from pathlib import Path

from .chunk import chunk_document
from .store import Index

DEFAULT_INDEX = Path("index/index.json")
DOC_SUFFIXES = {".md", ".txt", ".markdown"}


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

    index = Index(chunks)
    index.save(Path(args.index))
    print(f"\n{len(files)} doküman, {len(chunks)} chunk -> {args.index}")
    return 0


def _load_index(path_str: str) -> Index | None:
    path = Path(path_str)
    if not path.exists():
        print(f"İndeks yok: {path}\nÖnce çalıştır: python -m rag.cli ingest data/docs", file=sys.stderr)
        return None
    return Index.load(path)


def cmd_search(args: argparse.Namespace) -> int:
    index = _load_index(args.index)
    if index is None:
        return 1

    hits = index.search(args.question, k=args.k)
    if not hits:
        print("Eşleşme yok.")
        return 0

    for i, hit in enumerate(hits, start=1):
        title = hit.chunk.source + (f" — {hit.chunk.heading}" if hit.chunk.heading else "")
        preview = " ".join(hit.chunk.text.split())[:160]
        print(f"[{i}] {title}  (skor {hit.score:.2f})")
        print(f"    {preview}...\n")
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    index = _load_index(args.index)
    if index is None:
        return 1

    from .answer import answer  # anthropic'i sadece gerçekten gerekince yükle

    result = answer(index, args.question, k=args.k)
    if result.refused:
        print("Model bu isteği reddetti (stop_reason=refusal).", file=sys.stderr)
        return 2

    print(result.text)
    print("\n--- kaynaklar ---")
    for i, hit in enumerate(result.hits, start=1):
        title = hit.chunk.source + (f" — {hit.chunk.heading}" if hit.chunk.heading else "")
        print(f"[{i}] {title}")
    if result.usage:
        print(f"\ntoken: {result.usage['input_tokens']} girdi / {result.usage['output_tokens']} çıktı")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rag", description="Küçük bir RAG hattı")
    parser.add_argument("--index", default=str(DEFAULT_INDEX), help="indeks dosyası yolu")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest", help="dokümanları indeksle")
    p_ingest.add_argument("source", nargs="?", default="data/docs", help="doküman klasörü")
    p_ingest.set_defaults(func=cmd_ingest)

    p_search = sub.add_parser("search", help="sadece arama yap (API çağrısı yok)")
    p_search.add_argument("question")
    p_search.add_argument("-k", type=int, default=5)
    p_search.set_defaults(func=cmd_search)

    p_ask = sub.add_parser("ask", help="ara ve Claude ile cevapla")
    p_ask.add_argument("question")
    p_ask.add_argument("-k", type=int, default=5)
    p_ask.set_defaults(func=cmd_ask)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
