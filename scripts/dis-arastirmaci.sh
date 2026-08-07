#!/usr/bin/env bash
#
# Dış araştırmacı köprüsü — Gemini CLI (Google) ile Claude arasında.
#
# Claude bu scripti çağırır, Gemini konuyu araştırır, ham bulgular stdout'a
# döner. Claude sonra bu bulguları doğrulayıp düzelterek kullanıcıya sunar.
#
# Gemini salt-okunur modda (--approval-mode plan) çalışır: dosya yazamaz,
# komut çalıştıramaz. Sadece okur ve araştırır.
#
# Kullanım:
#   scripts/dis-arastirmaci.sh "araştırılacak konu"
#   scripts/dis-arastirmaci.sh --json "konu"     # ham JSON çıktı
#
# Gerekli: GEMINI_API_KEY  (ücretsiz: https://aistudio.google.com/apikey)
# Model seçimi: GEMINI_MODEL env (varsayılan gemini-2.5-flash)

set -uo pipefail

MODEL="${GEMINI_MODEL:-gemini-2.5-flash}"
TIMEOUT="${GEMINI_TIMEOUT:-300}"
OUTPUT_FORMAT="text"

if [[ "${1:-}" == "--json" ]]; then
  OUTPUT_FORMAT="json"
  shift
fi

KONU="${*:-}"

if [[ -z "$KONU" ]]; then
  echo "HATA: Araştırılacak konu verilmedi." >&2
  echo "Kullanım: $0 [--json] \"konu\"" >&2
  exit 2
fi

if ! command -v gemini >/dev/null 2>&1; then
  cat >&2 <<'EOF'
HATA: gemini CLI bulunamadı.
Kurulum:  npm install -g @google/gemini-cli
EOF
  exit 127
fi

if [[ -z "${GEMINI_API_KEY:-}" ]]; then
  cat >&2 <<'EOF'
HATA: GEMINI_API_KEY tanımlı değil.

Ücretsiz anahtar alma (kredi kartı gerekmiyor):
  1. https://aistudio.google.com/apikey adresine git
  2. Google hesabınla giriş yap
  3. "Create API key" → anahtarı kopyala
  4. export GEMINI_API_KEY="anahtarın"

Kalıcı yapmak için ~/.bashrc dosyasına ekle.
EOF
  exit 3
fi

# Araştırmacı protokolü. Gemini'ye "sunum yapma, bulgu topla" diyoruz —
# çıktısı kullanıcıya değil, Claude'a gidiyor.
read -r -d '' PROTOKOL <<'EOF'
Sen bir araştırma ajanısın. Görevin bilgi TOPLAMAK, sunmak değil.
Çıktın son kullanıcıya gitmiyor — Claude adlı başka bir modele gidiyor ve o
senin bulgularını doğrulayıp hatalarını düzelttikten sonra kullanıcıya sunacak.
Bu yüzden cilalama, giriş/sonuç paragrafı yazma, tavsiye verme. Sadece bulgu.

KURALLAR
1. En az 3 bağımsız kaynak ara. Birbirini kopyalayan siteler tek kaynak sayılır.
2. Birincil kaynağı tercih et: resmî dokümantasyon > blog, kaynak kod > yazı.
3. Her bulgunun yayın tarihini not et. Hızlı değişen konularda (fiyat, sürüm,
   API) 12 aydan eski kaynağı ESKİ diye işaretle.
4. UYDURMA YOK. Bir sayıyı, tarihi, alıntıyı veya URL'yi kaynakta bizzat
   görmediysen yazma. Bulamadıysan "BULUNAMADI" yaz — bu geçerli bir bulgudur,
   başarısızlık değil.
5. Kaynaklar çelişiyorsa ikisini de yaz ve ÇELİŞKİ diye işaretle. Tek tarafı
   seçip diğerini gizleme.
6. Eksik bilgiyi mantıkla tamamlama. Eksik olduğunu söyle.

ÇIKTI FORMATI — tam olarak bu yapıda döndür, başka hiçbir şey ekleme:

## KONU
<araştırılan soru, tek cümle>

## BULGULAR
### <alt soru>
- **İddia:** <bulgu>
  **Kaynak:** <URL> (<tarih>)
  **Güven:** YÜKSEK | ORTA | DÜŞÜK
  **Not:** <varsa çelişki/eskilik uyarısı>

## ÇELİŞKİLER
<kaynakların anlaşamadığı noktalar; yoksa "Yok">

## BULUNAMAYANLAR
<araştırılan ama cevabı bulunamayan sorular; yoksa "Yok">

## DOĞRULAMA GEREKTİRENLER
<Claude'un tekrar kontrol etmesi gereken şüpheli noktalar>

Son bölüm en önemlisi: kendi çıktına şüpheyle bak, zayıf noktaları kendin
işaretle. Atladığın her şüpheli nokta kullanıcıya hatalı bilgi olarak gidebilir.
EOF

PROMPT="${PROTOKOL}

---

ARAŞTIRILACAK KONU:
${KONU}"

# --approval-mode plan  → salt-okunur; Gemini dosya yazamaz, komut çalıştıramaz
timeout "$TIMEOUT" gemini \
  -m "$MODEL" \
  -o "$OUTPUT_FORMAT" \
  --approval-mode plan \
  -p "$PROMPT"

RC=$?

if [[ $RC -eq 124 ]]; then
  echo "HATA: Gemini ${TIMEOUT}s içinde yanıt vermedi (zaman aşımı)." >&2
  exit 124
fi

if [[ $RC -ne 0 ]]; then
  echo "HATA: Gemini CLI $RC koduyla çıktı." >&2
  exit $RC
fi
