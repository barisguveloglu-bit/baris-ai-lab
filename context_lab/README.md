# Context Lab

Amaç: **iyi kurgulanmış context'in, en küçük model olan Haiku'yu bile ne kadar
kaliteli hale getirdiğini sayıyla göstermek.**

Aynı görev (Türkçe müşteri yorumu duygu sınıflandırma, 20 örneklik test seti)
`claude-haiku-4-5` ile iki şekilde çözülür:

| | Yöntem A — çıplak prompt | Yöntem B — kurgulanmış context |
|---|---|---|
| Talimat | Tek cümle, belirsiz | Rol + kurallar + sınır durumları (XML tag'li) |
| Örnek | Yok | 5 few-shot örnek (alaycı, karışık, soru tipleri dahil) |
| Çıktı | Serbest metin, elle ayıklanır | `output_config` json_schema — etiket enum ile **garantili** |
| Cache | Yok | Sabit system prefix'te `cache_control` |

## Çalıştırma

```bash
pip install -r ../requirements.txt   # repo kökünden: pip install -r requirements.txt
export ANTHROPIC_API_KEY="sk-ant-..."
python context_lab/lab.py
```

Çıktıda her yorum için iki yöntemin tahminini ve sonda toplam skoru görürsün.
Yöntem A'da ayrıca "yanıttan etiket ayıklanamadı" sayısı vardır — serbest metin
çıktısının üretimde neden güvenilmez olduğunu gösterir.

## Buradan kendi işine geçerken

1. `test_seti.json`'u kendi gerçek verinle değiştir (15-20 örnek yeter, zor
   durumları mutlaka koy).
2. `SISTEM_PROMPTU`'ndaki kuralları ve few-shot örnekleri kendi görevine uyarla.
3. Skoru ölç → prompt'u değiştir → tekrar ölç. Ölçmeden yapılan her "iyileştirme"
   tahminden ibarettir.

Not: Haiku 4.5'te prompt cache'in devreye girmesi için sabit prefix'in en az
~4096 token olması gerekir; bu lab'daki kısa system prompt o eşiğin altında
kalabilir. Gerçek işinde prefix'e doküman/örnek ekledikçe cache kazancı başlar.
