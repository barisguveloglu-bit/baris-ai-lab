"""LLM-as-judge: üretilen cevabı kaynaklara karşı puanlar.

İki şeyi ayrı ölçüyoruz çünkü bağımsızlar:
  - groundedness: cevaptaki iddialar kaynaklarda var mı (halüsinasyon ölçer)
  - correctness:  cevap soruyu gerçekten cevaplıyor mu

Kaynağa sadık ama soruyu cevaplamayan bir çıktı groundedness'tan 2,
correctness'tan 0 alır. Tek bir "kalite" puanı bu ayrımı gizlerdi.

Puan aralığı bilerek dar (0/1/2): modeller 7 ile 8 arasında tutarlı ayrım
yapamaz, 0 ile 2 arasında yapar.
"""

from dataclasses import dataclass

import anthropic

JUDGE_MODEL = "claude-opus-5"

SYSTEM = """Sen bir değerlendirmecisin. Sana bir soru, o soruya verilen bir
cevap ve cevabın üretilmesinde kullanılan kaynaklar veriliyor.

İki ayrı boyutta puanla:

groundedness — cevaptaki iddialar kaynaklarda var mı?
  2 = her iddia kaynaklarda destekleniyor
  1 = çoğu destekleniyor ama en az bir iddia kaynaklarda yok
  0 = cevabın önemli bir kısmı uydurma

correctness — cevap sorulan soruyu cevaplıyor mu?
  2 = soruyu tam ve doğru cevaplıyor
  1 = kısmen cevaplıyor, eksik veya kısmen yanlış
  0 = soruyu cevaplamıyor

Özel durum: soru kaynaklardan cevaplanamıyorsa ve cevap bunu dürüstçe
belirtiyorsa ("bu bilgi verilen kaynaklarda yok"), her iki boyuttan da 2 ver.
Bu doğru davranıştır, başarısızlık değil.

Cevabın üslubuna, uzunluğuna veya biçimine göre puan kırma; sadece
dayanaklılık ve doğruluk."""

SCHEMA = {
    "type": "object",
    "properties": {
        "groundedness": {"type": "integer", "enum": [0, 1, 2]},
        "correctness": {"type": "integer", "enum": [0, 1, 2]},
        "reason": {"type": "string", "description": "Tek cümlelik gerekçe."},
    },
    "required": ["groundedness", "correctness", "reason"],
    "additionalProperties": False,
}


@dataclass
class Verdict:
    groundedness: int
    correctness: int
    reason: str


def judge(
    question: str,
    answer_text: str,
    context: str,
    expected: str = "",
    client: anthropic.Anthropic | None = None,
) -> Verdict:
    """Bir cevabı puanlar."""
    import json

    client = client or anthropic.Anthropic()

    parts = [f"SORU\n{question}", f"KAYNAKLAR\n{context}", f"CEVAP\n{answer_text or '(boş)'}"]
    if expected:
        parts.append(f"BEKLENEN İÇERİK (referans, birebir eşleşme aranmıyor)\n{expected}")

    response = client.messages.create(
        model=JUDGE_MODEL,
        max_tokens=4000,
        system=SYSTEM,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": "\n\n---\n\n".join(parts)}],
    )

    if response.stop_reason == "refusal":
        return Verdict(0, 0, "hakem modeli isteği reddetti")

    text = next((b.text for b in response.content if b.type == "text"), "")
    data = json.loads(text)
    return Verdict(
        groundedness=data["groundedness"],
        correctness=data["correctness"],
        reason=data["reason"],
    )
