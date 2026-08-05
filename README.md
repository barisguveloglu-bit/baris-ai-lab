# 🤖 Ücretsiz Multi-Agent AI Sistemi

Bilgisayara, kredi kartına ve ödemeye gerek olmadan çalışan bir **çoklu-ajan (multi-agent)**
yapay zeka sistemi. Her şey tarayıcıdan çalışır — telefon veya tabletten de yapılabilir.

---

## 🚦 Hızlı başlangıç (2 site, ~10 dakika)

### 1️⃣ Beyni al — Google AI Studio

👉 **https://aistudio.google.com**

1. Google hesabınla giriş yap
2. Sol menü → **Get API key**
3. **Create API key** → yeni proje oluşturmasına izin ver
4. `AIza...` ile başlayan anahtarı kopyala, güvenli bir yere kaydet

> Kredi kartı istemez. Ücretsiz kota bu proje için fazlasıyla yeterli.
> **Anahtarını kimseyle paylaşma, ekran görüntüsünde üzerini karala.**

### 2️⃣ Ajanları çalıştır — Google Colab

👉 **https://colab.research.google.com**

1. Giriş yap → **File** (Dosya) → **Open notebook** (Not defteri aç)
2. **GitHub** sekmesine geç
3. Arama kutusuna yapıştır: `barisguveloglu-bit/baris-ai-lab`
4. Listeden **`multi_agent_baslangic.ipynb`** dosyasını aç
5. Hücreleri **yukarıdan aşağı sırayla** çalıştır (▶️ butonu)

Bu kadar. Notebook her adımı Türkçe anlatıyor.

---

## 🧠 Sistem nasıl çalışıyor?

Üç ajan bir ekip gibi, sırayla çalışır. Her ajan bir öncekinin çıktısını girdi olarak alır:

```
        KONU
          │
          ▼
   🔍 Araştırmacı  ──►  araştırma notları
                              │
                              ▼
                        ✍️  Yazar  ──►  blog taslağı
                                            │
                                            ▼
                                      🧐 Editör  ──►  SON METİN
```

| Ajan | Rolü | Çıktısı |
|---|---|---|
| 🔍 Araştırmacı | Konuyu analiz eder | 5 maddelik araştırma notu |
| ✍️ Yazar | Notları metne çevirir | ~350 kelimelik taslak |
| 🧐 Editör | Metni cilalar | Yayına hazır son metin |

**Multi-agent sistemi tek bir yapay zekaya soru sormaktan ayıran şey bu zincir.**
Her ajanın dar bir görevi var ve çıktılar birbirini besliyor — bu, tek seferde
"bana blog yazısı yaz" demekten belirgin şekilde daha iyi sonuç verir.

---

## 💰 Neden gerçekten ücretsiz?

Bir multi-agent sistemin iki katmanı var ve ikisi de ayrı ayrı ücretsiz olmalı:

| Katman | Ne yapar | Bu projede | Maliyet |
|---|---|---|---|
| **Beyin** (LLM API) | Ajanların düşünmesi | Google Gemini (ücretsiz katman) | ₺0 — kredi kartı yok |
| **Orkestrasyon** | Ajanları tanımlar, bağlar | CrewAI (açık kaynak) | ₺0 — sınırsız |
| **Çalışma ortamı** | Kodun koştuğu yer | Google Colab (ücretsiz katman) | ₺0 |

### ⚠️ Dikkat edilecek tuzaklar

- **"Cloud" sürümleri genelde ücretsiz değil.** n8n Cloud 14 gün deneme,
  Flowise Cloud ücretli. Aynı yazılımların kendi kendine kurulan sürümü ücretsiz —
  ama onlar için bilgisayar + Docker gerekiyor.
- **Gemini ücretsiz katmanının günlük limiti var.** Normal öğrenme/deneme için
  fazlasıyla yeter; çok fazla istek atarsan `429` hatası alırsın, ertesi gün sıfırlanır.
- **Colab oturumu 90 dakika işlem yapmazsan kapanır.** Kapanırsa notebook'u
  baştan çalıştırman yeterli, hiçbir şey kaybolmaz.

---

## 🧪 Denemen gerekenler

Sistemi çalıştırdıktan sonra asıl öğrenme burada başlıyor:

1. **Konuyu değiştir** — Adım 5'teki `KONU` değişkenini değiştir, Adım 5 ve 6'yı tekrar çalıştır
2. **Karakteri değiştir** — Editör'ün `backstory`'sini "acımasızdır, metni yarı yarıya
   kısaltır" yap ve çıktının nasıl değiştiğini gör
3. **Ajan ekle** — 4. bir ajan tanımla (Başlık Uzmanı, SEO Uzmanı, Çevirmen...)
   ve zincire ekle
4. **Akışı değiştir** — `Process.sequential` yerine `Process.hierarchical` dene;
   bir yönetici ajan diğerlerini yönetmeye başlar

Her değişiklikten sonra çıktıyı okuyup neyin değiştiğini anlamaya çalış —
multi-agent tasarımı büyük ölçüde bu deneme-gözlem döngüsüyle öğreniliyor.

---

## 📚 Sonraki seviye

| Konu | Ne kazandırır |
|---|---|
| **Araçlar (Tools)** | Ajanlara gerçek web araması, hesap makinesi, dosya okuma yetkisi |
| **Hafıza (Memory)** | Ajanların önceki çalışmaları hatırlaması |
| **Hierarchical process** | Bir yönetici ajanın işi diğerlerine dağıtması |
| **GitHub Actions** | Sistemin her sabah kendiliğinden çalışması (bilgisayar gerekmez) |
| **n8n / Flowise** | Kod yerine sürükle-bırak arayüzle ajan kurma (bilgisayar gerekir) |

---

## 🆘 Sorun giderme

| Hata | Sebep | Çözüm |
|---|---|---|
| `API key not valid` | Anahtar yanlış kopyalandı | Notebook'ta Adım 2'yi tekrar çalıştır |
| `404 model not found` | Model adı değişmiş | Adım 3'te `MODEL` satırını `"gemini/gemini-3.5-flash"` yap |
| `429 quota exceeded` | Günlük ücretsiz kota doldu | Birkaç dk bekle veya ertesi gün dene |
| `NameError: llm is not defined` | Hücreler sırasız çalıştırıldı | Yukarıdan aşağı hepsini sırayla çalıştır |
| Colab koptu | 90 dk işlemsiz kaldı | Adım 1'den itibaren tekrar çalıştır |

---

## 📁 Repo içeriği

```
multi_agent_baslangic.ipynb   ← Ana dosya. Colab'da bunu aç.
README.md                     ← Bu dosya
```
