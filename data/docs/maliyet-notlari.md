# Maliyet Notları

## Model fiyatları

Claude API'de fiyat milyon token başınadır ve girdi/çıktı ayrı fiyatlanır.

| Model | Girdi ($/1M) | Çıktı ($/1M) |
|---|---|---|
| Claude Opus 5 | 5.00 | 25.00 |
| Claude Sonnet 5 | 3.00 | 15.00 |
| Claude Haiku 4.5 | 1.00 | 5.00 |

Çıktı token'ı girdiden yaklaşık beş kat pahalıdır. Uzun bağlam gönderip kısa
cevap almak, kısa bağlam gönderip uzun cevap almaktan genellikle daha ucuzdur.

## Prompt cache

Prompt caching, isteğin başındaki değişmeyen kısmı sunucuda saklar. Sonraki
isteklerde o kısım yeniden işlenmez.

Cache'den okuma normal girdi fiyatının yaklaşık onda biridir. Cache'e yazma
5 dakikalık TTL'de 1.25 kat, 1 saatlik TTL'de 2 kattır.

Başabaş noktası TTL'e bağlıdır: 5 dakikalık cache iki istekte kendini
amorti eder, 1 saatlik cache üç istek gerektirir.

## Cache prefix eşleşmesidir

Prompt cache önek (prefix) eşleşmesiyle çalışır. İstek `tools` -> `system` ->
`messages` sırasıyla render edilir ve N'inci bayttaki tek bir değişiklik,
N'den sonraki her şeyin cache'ini geçersiz kılar.

Bunun pratik sonucu: sistem promptunun başına tarih, oturum kimliği veya
rastgele bir değer koyarsan hiçbir şey cache'lenmez. Değişmeyen içerik başta,
değişen içerik sonda olmalıdır.

Sessiz cache kırıcılar: sistem promptunda `datetime.now()`, üretilen UUID'ler,
`sort_keys=True` olmadan `json.dumps`, kullanıcıya göre değişen tool listesi.
Aynı önekle art arda gönderilen isteklerde `cache_read_input_tokens` sıfır
kalıyorsa bunlardan biri vardır.

## Effort

`output_config.effort` modelin ne kadar düşünüp ne kadar token harcayacağını
ayarlar: low, medium, high, xhigh, max. Varsayılan high'dır.

Claude Opus 5'te low ve medium beklenenden güçlüdür; önceki modellerden
taşınan effort ayarları genellikle bu modelde doğru ayar değildir. Kendi eval
setinde bir tarama yapıp seviyeyi rotaya göre seçmek gerekir.

Dikkat: effort düşürmek cevabın uzunluğunu güvenilir biçimde kısaltmaz. Çıktı
uzunluğunu kısaltmak istiyorsan prompt'a açık bir kısalık talimatı ekle.

## Nereden tasarruf edilir

Sıralama önemlidir. Önce ölçüm ekle — hangi çağrının ne harcadığını
görmeden yapılan optimizasyon tahmindir.

Sonra sırasıyla: değişmeyen büyük bağlamı cache'le, rotaya göre daha küçük
model seç, effort seviyesini eval ile ayarla, ve deterministik adımları
modelden çıkarıp koda taşı. Girdisi çıktısını tamamen belirleyen bir adım
için model çağırmaya gerek yoktur.
