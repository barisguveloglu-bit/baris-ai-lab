"""Eval koşucusu.

    python -m evals.run                    # sadece retrieval (ücretsiz, ~1 sn)
    python -m evals.run --judge            # + cevap üret ve hakemle puanla
    python -m evals.run --min-recall 0.85  # eşiğin altındaysa exit 1 (CI için)

Varsayılan mod bilerek model çağırmaz. Retrieval yeşil değilken cevap
kalitesine bakmak zaman ve para kaybıdır.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from rag.store import Index

from .metrics import summarize

DATASET = Path("evals/dataset.jsonl")
INDEX = Path("index/index.json")
RESULTS_DIR = Path("evals/results")


def load_dataset(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def retrieved_sources(index: Index, question: str, k: int) -> list[str]:
    """Bulunan chunk'ların kaynak dosyaları — sıralı ve tekrarsız.

    Metrikler dosya seviyesinde: aynı dosyadan iki chunk gelmesi "iki isabet"
    sayılmamalı, yoksa recall şişer.
    """
    ordered: list[str] = []
    for hit in index.search(question, k=k):
        if hit.chunk.source not in ordered:
            ordered.append(hit.chunk.source)
    return ordered


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="evals", description="RAG eval koşucusu")
    parser.add_argument("--dataset", default=str(DATASET))
    parser.add_argument("--index", default=str(INDEX))
    parser.add_argument("-k", type=int, default=5, help="retrieval derinliği")
    parser.add_argument("--judge", action="store_true", help="cevap üret ve hakemle puanla")
    parser.add_argument("--min-recall", type=float, default=None, help="Recall@k eşiği (CI)")
    parser.add_argument("--limit", type=int, default=None, help="sadece ilk N soru")
    args = parser.parse_args(argv)

    index_path = Path(args.index)
    if not index_path.exists():
        print(f"İndeks yok: {index_path}\nÖnce: python -m rag.cli ingest data/docs", file=sys.stderr)
        return 1

    index = Index.load(index_path)
    rows = load_dataset(Path(args.dataset))
    if args.limit:
        rows = rows[: args.limit]

    print(f"{len(rows)} soru, {len(index)} chunk, k={args.k}\n")

    # --- 1. katman: retrieval ---
    scored_rows: list[tuple[str, list[str], list[str]]] = []
    per_question: list[dict] = []

    for row in rows:
        found = retrieved_sources(index, row["question"], k=args.k)
        scored_rows.append((row["id"], found, row["relevant_sources"]))
        per_question.append({"id": row["id"], "question": row["question"], "retrieved": found})

    report = summarize(scored_rows)
    print("RETRIEVAL")
    print(report.render())

    n_negative = sum(1 for r in rows if not r["relevant_sources"])
    if n_negative:
        print(f"  ({n_negative} soru 'cevabı yok' tipinde, retrieval metriklerine dahil değil)")

    result = {
        "at": datetime.now(timezone.utc).isoformat(),
        "k": args.k,
        "n_questions": len(rows),
        "retrieval": {
            "recall_at_1": report.recall_at_1,
            "recall_at_3": report.recall_at_3,
            "recall_at_5": report.recall_at_5,
            "mrr": report.mrr,
            "failures": report.failures,
        },
        "questions": per_question,
    }

    # --- 2. katman: üretim + hakem ---
    if args.judge:
        import anthropic

        from rag.answer import answer, format_context

        from .judge import judge

        client = anthropic.Anthropic()
        grounded_total = 0
        correct_total = 0
        low_scores: list[str] = []

        print("\nÜRETİM + HAKEM")
        for row, q_result in zip(rows, per_question):
            generated = answer(index, row["question"], k=args.k, client=client)
            if generated.refused:
                print(f"  {row['id']:8s}  model reddetti")
                q_result["refused"] = True
                continue

            verdict = judge(
                question=row["question"],
                answer_text=generated.text,
                context=format_context(generated.hits),
                expected=row.get("expected", ""),
                client=client,
            )
            grounded_total += verdict.groundedness
            correct_total += verdict.correctness
            if verdict.groundedness < 2 or verdict.correctness < 2:
                low_scores.append(row["id"])

            q_result |= {
                "answer": generated.text,
                "groundedness": verdict.groundedness,
                "correctness": verdict.correctness,
                "reason": verdict.reason,
            }
            print(
                f"  {row['id']:8s}  dayanak {verdict.groundedness}/2  "
                f"doğruluk {verdict.correctness}/2  {verdict.reason[:70]}"
            )

        n = len(rows)
        print(f"\n  Ortalama dayanaklılık  {grounded_total / n:.2f} / 2")
        print(f"  Ortalama doğruluk      {correct_total / n:.2f} / 2")
        if low_scores:
            print(f"  Tam puan alamayanlar: {', '.join(low_scores)}")

        result["generation"] = {
            "groundedness": grounded_total / n,
            "correctness": correct_total / n,
            "below_max": low_scores,
        }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSonuçlar: {out}")

    if args.min_recall is not None:
        actual = {1: report.recall_at_1, 3: report.recall_at_3}.get(args.k, report.recall_at_5)
        if actual < args.min_recall:
            print(f"EŞİK ALTINDA: {actual:.1%} < {args.min_recall:.1%}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
