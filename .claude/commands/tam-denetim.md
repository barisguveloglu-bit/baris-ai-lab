---
description: Yedi denetim ajanının tamamını aynı anda kanal-sitesi üzerine salar ve bulguları tek raporda toplar.
---

`kanal-sitesi` deposuna **tam denetim** yap. Yedi uzmanın hepsini **aynı anda**
çalıştır — tek bir mesajda yedi `Agent` çağrısı yap ki paralel koşsunlar,
sırayla değil.

Salınacak ajanlar:

| Ajan | Bakacağı |
|---|---|
| `canon-denetcisi` | LORE ↔ data.js senkronu, mekanik tutarlılık |
| `anlati-surekliligi` | Canon'un iç mantığı, zaman çizelgesi, güç dengesi |
| `erisilebilirlik-bekcisi` | WCAG, odak halkası, `hidden`, hareket azaltma |
| `performans-denetcisi` | Varlık ağırlığı, `defer` sırası, ölü CSS |
| `paylasim-seo` | Meta etiketler, OG, sitemap, canonical |
| `dil-editoru` | Türkçe imla, terim tutarlılığı, spoiler sızıntısı |
| `baglanti-devriyesi` | Kırık iç/dış bağlantı, YouTube adresi |

Her birine şunu ilet: depo `kanal-sitesi`, hiçbir dosyayı değiştirme, sadece
raporla, içerik uydurma.

$ARGUMENTS varsa denetimi o konuya daralt ve ilgisiz ajanları salma —
örneğin "sadece metin" dendiyse `dil-editoru` ve `anlati-surekliligi`
yeterlidir. Boşsa yedisini birden sal.

## Raporları birleştirirken

Yedi raporu olduğu gibi arka arkaya yapıştırma. Tek bir tabloda topla:

```
# Tam Denetim — <tarih>

| Ajan | Durum | Kritik | Önemli | Küçük |
|---|---|---|---|---|
| Canon Denetçisi | temiz | 0 | 0 | 0 |
...

## Kritik bulgular
<hepsi, hangi ajandan geldiği belirtilerek>

## Önemli bulgular
<hepsi>

## Küçük bulgular
<tek satır özetler>

## Eksikler — uydurulmadı
<ajanların "eksik" dediği, doldurulması Barış'a kalan şeyler>
```

Sonra **kendi değerlendirmeni** ekle: bulgular arasında çelişen var mı, hangi
üçü önce ele alınmalı, hangileri aslında bilinçli karar olduğu için
görmezden gelinmeli.

Ajanlar birbirinin alanına girip aynı şeyi iki kez raporlarsa **tekilleştir**
ve hangi ajanların aynı şeyi gördüğünü not et — o bulgu muhtemelen gerçek.

## Kurallar

- Hiçbir ajan dosya değiştirmez. Sen de bu komutta değiştirme — bu bir
  **denetim** komutu. Düzeltme ayrı bir iş, Barış onayıyla yapılır.
- `CLAUDE.md` içindeki "Denetim sonrası eklenen kurallar" bilinçli
  kararlardır. Bir ajan bunları bulgu diye yazdıysa raporunda **eleyip**
  neden elediğini yaz.
- Bulgu yoksa raporu kısa tut. Yedi ajan da temiz döndüyse birkaç satır yeter.
