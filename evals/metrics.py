"""Retrieval metrikleri.

Bu katman model çağırmaz: ücretsiz, deterministik ve saniyeler içinde döner.
Cevap kalitesine bakmadan önce buranın yeşil olması gerekir — doğru kaynak
ilk k sonuçta değilse hiçbir prompt iyileştirmesi cevabı düzeltemez.
"""

from dataclasses import dataclass


def recall_at_k(retrieved: list[str], relevant: list[str], k: int) -> float:
    """İlgili kaynaklardan en az biri ilk k sonuçta mı? 1.0 veya 0.0.

    Kasıtlı olarak "en az biri" — bir soruyu cevaplamak için genelde tek doğru
    kaynak yeter. Tüm ilgili kaynakların bulunmasını ölçmek isteseydik bu
    coverage olurdu, farklı bir metrik.
    """
    if not relevant:
        # Cevabı korpusta olmayan sorular: "hiçbir şey bulunmaması" beklenmez,
        # bu metrik onlar için tanımsızdır. run.py bunları ayrı ele alır.
        return 0.0
    return 1.0 if any(source in relevant for source in retrieved[:k]) else 0.0


def reciprocal_rank(retrieved: list[str], relevant: list[str]) -> float:
    """İlk ilgili sonucun sırasının tersi. 1. sıra -> 1.0, 3. sıra -> 0.33."""
    if not relevant:
        return 0.0
    for rank, source in enumerate(retrieved, start=1):
        if source in relevant:
            return 1.0 / rank
    return 0.0


@dataclass
class RetrievalReport:
    n: int
    recall_at_1: float
    recall_at_3: float
    recall_at_5: float
    mrr: float
    failures: list[str]  # doğru kaynağın hiç bulunamadığı soru id'leri

    def render(self) -> str:
        lines = [
            f"  Recall@1   {self.recall_at_1:6.1%}",
            f"  Recall@3   {self.recall_at_3:6.1%}",
            f"  Recall@5   {self.recall_at_5:6.1%}",
            f"  MRR        {self.mrr:6.3f}",
        ]
        if self.failures:
            lines.append(f"  Bulunamadı ({len(self.failures)}): {', '.join(self.failures)}")
        return "\n".join(lines)


def summarize(rows: list[tuple[str, list[str], list[str]]]) -> RetrievalReport:
    """rows: (soru_id, bulunan_kaynaklar_sirali, ilgili_kaynaklar)"""
    scored = [r for r in rows if r[2]]  # cevaplanabilir sorular
    if not scored:
        return RetrievalReport(0, 0.0, 0.0, 0.0, 0.0, [])

    n = len(scored)
    return RetrievalReport(
        n=n,
        recall_at_1=sum(recall_at_k(r, rel, 1) for _, r, rel in scored) / n,
        recall_at_3=sum(recall_at_k(r, rel, 3) for _, r, rel in scored) / n,
        recall_at_5=sum(recall_at_k(r, rel, 5) for _, r, rel in scored) / n,
        mrr=sum(reciprocal_rank(r, rel) for _, r, rel in scored) / n,
        failures=[qid for qid, r, rel in scored if reciprocal_rank(r, rel) == 0.0],
    )
