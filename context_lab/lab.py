"""Context Lab: aynı görevde çıplak prompt vs. kurgulanmış context karşılaştırması.

Görev: Türkçe müşteri yorumlarını duyguya göre sınıflandırmak (olumlu/olumsuz/nötr).
Model: claude-haiku-4-5 (bilerek en küçük model — amaç context'in gücünü göstermek).

Çalıştırmak için:

    export ANTHROPIC_API_KEY="sk-ant-..."
    python context_lab/lab.py
"""

import json
from pathlib import Path

import anthropic

MODEL = "claude-haiku-4-5"
ETIKETLER = ["olumlu", "olumsuz", "nötr"]

TEST_SETI = json.loads(
    (Path(__file__).parent / "test_seti.json").read_text(encoding="utf-8")
)

# ---------------------------------------------------------------------------
# YÖNTEM A — Çıplak prompt: çoğu kişinin ilk denediği şey.
# Talimat belirsiz, format tanımsız, örnek yok. Model serbest metin döndürür,
# biz de cevabın içinden etiketi "tahmin etmeye" çalışırız.
# ---------------------------------------------------------------------------


def ciplak_siniflandir(client: anthropic.Anthropic, yorum: str) -> str | None:
    yanit = client.messages.create(
        model=MODEL,
        max_tokens=256,
        messages=[
            {
                "role": "user",
                "content": f"Bu müşteri yorumunun duygusunu sınıflandır: {yorum}",
            }
        ],
    )
    metin = next((b.text for b in yanit.content if b.type == "text"), "").lower()
    # Serbest metinden etiket ayıklamak kırılgandır — bu kırılganlık da deneyin
    # bir parçası. "olumlu değil" gibi ifadeler yanlış eşleşebilir.
    bulunan = [e for e in ETIKETLER if e in metin or e.replace("ö", "o") in metin]
    return bulunan[0] if len(bulunan) == 1 else None


# ---------------------------------------------------------------------------
# YÖNTEM B — Kurgulanmış context. Uygulanan teknikler:
#   1. Net rol + kurallar + sınır durumları (XML tag'leriyle bölümlenmiş)
#   2. Few-shot örnekler (alaycı, karışık ve soru tipi zor durumlar dahil)
#   3. Structured outputs: etiket şemadaki enum ile API tarafından garanti
#   4. cache_control: sabit system prefix'i cache'e alınır (Haiku'da prefix
#      >= 4096 token olduğunda devreye girer; usage alanından izlenebilir)
# ---------------------------------------------------------------------------

SISTEM_PROMPTU = """<rol>
Sen bir e-ticaret sitesi için müşteri yorumu duygu sınıflandırıcısısın.
</rol>

<kurallar>
- Her yorumu şu üç etiketten tam olarak biriyle sınıflandır: olumlu, olumsuz, nötr
- Soru soran, bilgi isteyen veya sadece durum bildiren yorumlar (ör. "kargo geldi,
  henüz denemedim") duygu içermez: nötr
- "idare eder", "eh işte", "ne iyi ne kötü" gibi kararsız ifadeler: nötr
- Hem iyi hem kötü yön içeren karışık yorumlarda GENEL kanaate ve sonuca bak
  (ör. iade etmiş ya da pişman olmuşsa: olumsuz; "ama yine de memnunum" diyorsa: olumlu)
- Alaycı ifadelerde yüzeydeki kelimeye değil gerçek niyete bak
  (ör. "Mükemmel(!) bir haftada bozuldu" gerçekte: olumsuz)
</kurallar>

<ornekler>
Yorum: "Bir ay oldu hâlâ çalışıyor, şaşırdım(!) ama memnunum."
Etiket: olumlu

Yorum: "Muhteşem(!) kutudan çatlak çıktı."
Etiket: olumsuz

Yorum: "Ürün açıklamasında pil ömrü yazmıyor, kaç saat gidiyor?"
Etiket: nötr

Yorum: "Paketleme özensizdi ama ürün hasarsız geldi, memnunum."
Etiket: olumlu

Yorum: "Rengi güzel fakat bir beden küçük geldi, iade ettim maalesef."
Etiket: olumsuz
</ornekler>"""

CIKTI_SEMASI = {
    "type": "object",
    "properties": {
        "etiket": {"type": "string", "enum": ETIKETLER},
    },
    "required": ["etiket"],
    "additionalProperties": False,
}


def kurgulanmis_siniflandir(client: anthropic.Anthropic, yorum: str) -> str:
    yanit = client.messages.create(
        model=MODEL,
        max_tokens=256,
        system=[
            {
                "type": "text",
                "text": SISTEM_PROMPTU,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        output_config={"format": {"type": "json_schema", "schema": CIKTI_SEMASI}},
        messages=[{"role": "user", "content": f"<yorum>{yorum}</yorum>"}],
    )
    metin = next(b.text for b in yanit.content if b.type == "text")
    return json.loads(metin)["etiket"]


def main() -> None:
    client = anthropic.Anthropic()
    a_dogru = b_dogru = a_format_hatasi = 0

    print(f"Model: {MODEL} | Test seti: {len(TEST_SETI)} yorum")
    print(f"{'':2} {'A (çıplak)':<12} {'B (kurgulu)':<12} yorum")
    print("-" * 72)

    for ornek in TEST_SETI:
        yorum, dogru = ornek["yorum"], ornek["etiket"]

        a = ciplak_siniflandir(client, yorum)
        b = kurgulanmis_siniflandir(client, yorum)

        if a is None:
            a_format_hatasi += 1
        a_ok = a == dogru
        b_ok = b == dogru
        a_dogru += a_ok
        b_dogru += b_ok

        a_goster = a if a is not None else "PARSE-HATASI"
        print(
            f"{'✓' if a_ok else '✗':2} {a_goster:<12} "
            f"{'✓' if b_ok else '✗'} {b:<12} {yorum[:38]}"
        )

    n = len(TEST_SETI)
    print("-" * 72)
    print(f"A — çıplak prompt      : {a_dogru}/{n} doğru "
          f"({a_format_hatasi} yanıttan etiket ayıklanamadı)")
    print(f"B — kurgulanmış context: {b_dogru}/{n} doğru")


if __name__ == "__main__":
    main()
