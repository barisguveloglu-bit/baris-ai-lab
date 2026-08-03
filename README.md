# baris-ai-lab — Claude'a Bağlı AI Agent

Bu repo, Claude'a bağlanan ve araç (tool) kullanabilen basit bir AI agent içerir.
Agent terminalden seninle Türkçe sohbet eder; gerektiğinde hesap yapar, dosya
okur/yazar ve saati söyler. Kendi araçlarını ekleyerek büyütebilirsin.

## Hızlı Başlangıç

1. **API anahtarı al:** [platform.claude.com](https://platform.claude.com) üzerinden
   bir Anthropic hesabı aç ve API Keys bölümünden anahtar oluştur.

2. **Kur ve çalıştır:**

   ```bash
   pip install -r requirements.txt
   export ANTHROPIC_API_KEY="sk-ant-..."   # kendi anahtarın
   python agent.py
   ```

3. **Dene:**

   ```
   Sen: (3+5) * 2**4 kaç eder? Sonucu calisma_alani içine sonuc.txt olarak kaydet.
   ```

   Agent önce `hesap_makinesi` aracını, sonra `dosya_yaz` aracını çağırıp sonucu raporlar.

## Nasıl Çalışıyor?

`agent.py` içinde iki ana parça var:

- **Araçlar:** `@beta_tool` ile işaretlenmiş sıradan Python fonksiyonları.
  SDK, fonksiyon imzasından ve docstring'den aracın şemasını otomatik üretir.
- **Agent döngüsü:** `client.beta.messages.tool_runner(...)` — Claude bir araç
  çağırmak istediğinde SDK fonksiyonu çalıştırır, sonucu Claude'a geri besler ve
  Claude işini bitirene kadar bu döngüyü sürdürür. Elle döngü yazmana gerek yok.

## Yeni Araç Eklemek

Bir fonksiyon yaz, `@beta_tool` ile işaretle, `main()` içindeki `araclar`
listesine ekle — hepsi bu:

```python
@beta_tool
def hava_durumu(sehir: str) -> str:
    """Bir şehir için güncel hava durumunu döndürür.

    Args:
        sehir: Şehir adı, örn. "İstanbul".
    """
    # Burada gerçek bir API çağırabilirsin
    return f"{sehir}: 24°C, güneşli"
```

Araç açıklamalarını (docstring) özenli yaz — Claude, aracı *ne zaman*
kullanacağına bu açıklamalara bakarak karar verir.

## Agent Kurmanın 4 Yolu (hangisi ne zaman?)

| Yaklaşım | Kim ne yapar | Ne zaman seç |
|---|---|---|
| **1. Messages API — elle döngü** | Agent döngüsünü (`while stop_reason == "tool_use"`) kendin yazarsın | Döngünün tamamına hükmetmek istediğinde |
| **2. Tool Runner** *(bu repodaki yöntem)* | Sadece araç fonksiyonlarını yazarsın, döngüyü SDK yönetir | Kendi araçlarınla özel bir agent — çoğu durum için en iyi başlangıç |
| **3. Managed Agents** | Anthropic hem döngüyü çalıştırır hem oturum başına sandbox (bash, dosya, kod çalıştırma) barındırır | Sunucu tarafında kalıcı, versiyonlu, uzun soluklu agent'lar; cron ile zamanlanmış işler |
| **4. Claude Agent SDK** | Claude Code'un motoru kütüphane olarak: hazır Read/Write/Bash/Grep araçları, alt-agent'lar, MCP desteği | Dosya sistemi + terminal odaklı, "pilli-hazır" bir kodlama agent'ı istiyorsan ([docs](https://code.claude.com/docs/en/agent-sdk)) |

## Sonraki Adımlar

- **MCP sunucuları bağla:** GitHub, Linear, Slack gibi hazır entegrasyonları
  `mcp_servers` parametresiyle agent'a verebilirsin.
- **Sunucu taraflı araçlar:** Web araması (`web_search`) ve kod çalıştırma
  (`code_execution`) araçlarını `tools` listesine eklemen yeterli — Anthropic
  tarafında çalışırlar, senin kod yazmana gerek kalmaz.
- **Streaming:** Uzun yanıtlar için `stream=True` ile yanıtı kelime kelime akıt.
- **Zamanlanmış / kalıcı agent'lar:** Managed Agents ile agent'ı Anthropic
  altyapısında sürekli çalışan bir servise dönüştür
  ([docs](https://platform.claude.com/docs/en/managed-agents/overview)).
