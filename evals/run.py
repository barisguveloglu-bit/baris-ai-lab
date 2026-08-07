"""Eval koşucusu.

    python -m evals.run                       # BM25, retrieval (ücretsiz, ~1 sn)
    python -m evals.run --mode hybrid         # BM25 + embedding
    python -m evals.run --compare             # üç modu yan yana karşılaştır
    python -m evals.run --judge               # + cevap üret ve hakemle puanla
    python -m evals.run --min-recall 0.85     # eşiğin altındaysa exit 1 (CI)

Varsayılan mod bilerek model çağırmaz. Retrieval yeşil değilken cevap
kalitesine bakmak zaman ve para kaybıdır.

`--compare` bu laboratuvarın asıl amacı: "hibrit arama gerçekten iyileştirdi
mi" sorusunu senin kendi verinde sayıyla cevaplar.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from rag.retrieve import MODES, build_retriever
from rag.store import Index

from .metrics import RetrievalReport, summarize

DATASET = Path("evals/dataset.jsonl")
INDEX = Path("index/index.json")
VECTORS = Path("index/vectors.json")
RESULTS_DIR = Path("evals/results")


def load_dataset(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def retrieved_sources(retriever, question: str, k: int) -> list[str]:
    """Bulunan chunk'ların kaynak dosyaları — sıralı ve tekrarsız.

    Metrikler dosya seviyesinde: aynı dosyadan iki chunk gelmesi "iki isabet"
    sayılmamalı, yoksa recall şişer.
    """
    ordered: list[str] = []
    for hit in retriever.search(question, k=k):
        if hit.chunk.source not in ordered:
            ordered.append(hit.chunk.source)
    return ordered


def evaluate(retriever, rows: list[dict], k: int) -> tuple[RetrievalReport, list[dict]]:
    scored: list[tuple[str, list[str], list[str]]] = []
    per_question: list[dict] = []
    for row in rows:
        found = retrieved_sources(retriever, row["question"], k=k)
        scored.append((row["id"], found, row["relevant_sources"]))
        per_question.append({"id": row["id"], "question": row["question"], "retrieved": found})
    return summarize(scored), per_question


def _load_vectors():
    if not VECTORS.exists():
        return None
    from rag.embed import VectorIndex

    return VectorIndex.load(VECTORS)


def cmd_compare(index: Index, rows: list[dict], k: int) -> dict:
    """Üç modu aynı veri üzerinde koşup yan yana basar."""
    vectors = _load_vectors()
    results: list[tuple[str, RetrievalReport]] = []

    plans = [("bm25", "bm25")]
    if vectors is not None:
        plans.append(("hybrid", "hybrid"))
        plans.append(("rerank", "rerank"))
    else:
        print("Vektör indeksi yok — sadece BM25 karşılaştırılıyor.")
        print("Hibrit ve rerank için: python -m rag.cli embed\n")

    for label, mode in plans:
        try:
            retriever = build_retriever(index, mode=mode, vectors=vectors)
            report, _ = evaluate(retriever, rows, k)
            results.append((retriever.description, report))
        except Exception as exc:
            # Bir modun kurulamaması (anahtar yok, sağlayıcı erişilemiyor)
            # diğerlerinin karşılaştırmasını engellememeli. Geniş yakalıyoruz
            # çünkü sağlayıcı istemcileri her tür istisnayı fırlatabiliyor.
            print(f"[{label} atlandı] {exc}\n", file=sys.stderr)

    if not results:
        return {}

    print(f"{'mod':<38} {'R@1':>7} {'R@3':>7} {'R@5':>7} {'MRR':>7} {'hata@' + str(k):>8}")
    print("-" * 78)
    baseline_failure = None
    rows_out = []
    for name, rep in results:
        failure = 1.0 - {1: rep.recall_at_1, 3: rep.recall_at_3}.get(k, rep.recall_at_5)
        if baseline_failure is None:
            baseline_failure = failure
        print(
            f"{name:<38} {rep.recall_at_1:>6.1%} {rep.recall_at_3:>7.1%} "
            f"{rep.recall_at_5:>7.1%} {rep.mrr:>7.3f} {failure:>8.1%}"
        )
        rows_out.append(
            {
                "mode": name,
                "recall_at_1": rep.recall_at_1,
                "recall_at_3": rep.recall_at_3,
                "recall_at_5": rep.recall_at_5,
                "mrr": rep.mrr,
                "failure_rate": failure,
                "failures": rep.failures,
            }
        )

    # Anthropic'in Contextual Retrieval yazısındaki okuma biçimi: temel
    # yapılandırmaya göre başarısızlık oranındaki yüzde azalma.
    if baseline_failure and len(rows_out) > 1:
        print("\nBaşarısızlıkta azalma (BM25'e göre):")
        for row in rows_out[1:]:
            drop = (baseline_failure - row["failure_rate"]) / baseline_failure
            print(f"  {row['mode']:<38} {drop:>+6.0%}")
    elif baseline_failure == 0.0 and len(rows_out) > 1:
        print(f"\nBM25 zaten @{k} seviyesinde hata yapmıyor — fark MRR'da görülür.")

    return {"comparison": rows_out}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="evals", description="RAG eval koşucusu")
    parser.add_argument("--dataset", default=str(DATASET))
    parser.add_argument("--index", default=str(INDEX))
    parser.add_argument("-k", type=int, default=5, help="retrieval derinliği")
    parser.add_argument("--mode", choices=MODES, default="bm25")
    parser.add_argument("--compare", action="store_true", help="tüm modları karşılaştır")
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

    result = {
        "at": datetime.now(timezone.utc).isoformat(),
        "k": args.k,
        "n_questions": len(rows),
    }

    if args.compare:
        result |= cmd_compare(index, rows, args.k)
        report = None
    else:
        vectors = _load_vectors() if args.mode != "bm25" else None
        if args.mode != "bm25" and vectors is None:
            print("Vektör indeksi yok. Önce: python -m rag.cli embed", file=sys.stderr)
            return 1
        try:
            retriever = build_retriever(index, mode=args.mode, vectors=vectors)
        except (RuntimeError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1

        report, per_question = evaluate(retriever, rows, args.k)
        print(f"RETRIEVAL — {retriever.description}")
        print(report.render())

        n_negative = sum(1 for r in rows if not r["relevant_sources"])
        if n_negative:
            print(f"  ({n_negative} soru 'cevabı yok' tipinde, metriklere dahil değil)")

        result |= {
            "mode": retriever.description,
            "retrieval": {
                "recall_at_1": report.recall_at_1,
                "recall_at_3": report.recall_at_3,
                "recall_at_5": report.recall_at_5,
                "mrr": report.mrr,
                "failures": report.failures,
            },
            "questions": per_question,
        }

        if args.judge:
            _run_judge(retriever, rows, per_question, args.k, result)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSonuçlar: {out}")

    if args.min_recall is not None and report is not None:
        actual = {1: report.recall_at_1, 3: report.recall_at_3}.get(args.k, report.recall_at_5)
        if actual < args.min_recall:
            print(f"EŞİK ALTINDA: {actual:.1%} < {args.min_recall:.1%}", file=sys.stderr)
            return 1

    return 0


def _run_judge(retriever, rows: list[dict], per_question: list[dict], k: int, result: dict) -> None:
    import anthropic

    from rag.answer import answer, format_context

    from .judge import judge

    client = anthropic.Anthropic()
    grounded_total = 0
    correct_total = 0
    low_scores: list[str] = []

    print("\nÜRETİM + HAKEM")
    for row, q_result in zip(rows, per_question):
        generated = answer(retriever, row["question"], k=k, client=client)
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


if __name__ == "__main__":
    raise SystemExit(main())
