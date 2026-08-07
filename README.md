# baris-ai-lab

Çift modelli araştırma sistemi: **bağımsız bir dış AI agent araştırır, Claude
denetler.** Amaç tek modelin halüsinasyonunu ikinci bir modelle yakalamak.

```
Sen  →  /arastir <konu>
          ↓
   Gemini CLI (Google)          ← dış agent, salt-okunur
          ↓  ham bulgular + kaynaklar + kendi şüphe listesi
   Claude                       ← doğrular, hataları düzeltir
          ↓
   Sana temiz metin + denetim kaydı
```

Araştıran ve denetleyen **farklı sağlayıcıların modelleri**. Aynı model kendi
hatasını yakalamakta zayıftır; bağımsız bir model çok daha iyi yakalar.

## Kurulum

### 1. Gemini CLI

```bash
npm install -g @google/gemini-cli
```

### 2. Ücretsiz API anahtarı

Kredi kartı gerekmiyor:

1. https://aistudio.google.com/apikey
2. Google hesabınla giriş yap
3. **Create API key** → kopyala

```bash
export GEMINI_API_KEY="anahtarın"
```

Kalıcı olması için `~/.bashrc` dosyasına ekle.

> Google AI Studio'nun ücretsiz katmanı istek/dakika ve istek/gün limitleriyle
> gelir. Güncel limitler için: https://ai.google.dev/gemini-api/docs/rate-limits
> — limitler değiştiği için burada sayı yazmıyoruz.

### 3. Kontrol

```bash
./scripts/dis-arastirmaci.sh "test konusu"
```

## Kullanım

Claude Code içinde:

```
/arastir MCP protokolünde OAuth akışı nasıl çalışıyor
```

Claude alt sorulara böler, Gemini'ye araştırtır, dönen her iddiayı doğrular,
hataları düzeltir ve sonunda ne düzelttiğini **denetim kaydı** bölümünde
açıkça yazar.

Doğrudan da çağırabilirsin (denetimsiz ham çıktı):

```bash
./scripts/dis-arastirmaci.sh "konu"
./scripts/dis-arastirmaci.sh --json "konu"    # makine okunur
```

## Yapı

| Dosya | Görev |
|---|---|
| `scripts/dis-arastirmaci.sh` | Gemini CLI köprüsü — araştırmacı protokolünü enjekte eder, salt-okunur modda çalıştırır |
| `.claude/commands/arastir.md` | `/arastir` komutu — 3 aşamalı boru hattını yönetir |
| `.claude/agents/arastirmaci.md` | Yedek araştırmacı — Gemini kullanılamadığında devreye girer |

## Ayarlar

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `GEMINI_API_KEY` | — | **Zorunlu.** AI Studio anahtarı |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Daha derin araştırma için `gemini-2.5-pro` |
| `GEMINI_TIMEOUT` | `300` | Saniye |

## Güvenlik

Dış agent `--approval-mode plan` ile çalışır: **dosya yazamaz, komut
çalıştıramaz.** Sadece okur ve araştırır. Repoya yapılan her değişiklik
Claude'un denetiminden geçer.

Araştırma konusu Google'a gider. Gizli veriyle çalışacaksan konuyu ona göre
yaz veya tamamen yerel bir modele (Ollama) geç.

## Çıkış kodları

| Kod | Anlamı |
|---:|---|
| `2` | Konu verilmedi |
| `3` | `GEMINI_API_KEY` tanımlı değil |
| `124` | Zaman aşımı |
| `127` | `gemini` kurulu değil |
