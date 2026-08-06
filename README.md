# baris-ai-lab

Ajan merkezi. Buradaki tanımlar `kanal-sitesi` deposunu denetleyen yedi
uzmanı tarif ediyor.

## Filo

Yedi ajan, yedi ayrı iş. Hiçbiri dosya değiştirmez — **hepsi sadece raporlar.**
Düzeltme kararı Barış'ın.

| # | Ajan | İşi | Model |
|---|---|---|---|
| 1 | `canon-denetcisi` | `LORE.md` ↔ `data.js` senkronu, mekanik tutarlılık | sonnet |
| 2 | `anlati-surekliligi` | Canon'un iç mantığı: zaman çizelgesi, güç dengesi, çelişkiler | opus |
| 3 | `erisilebilirlik-bekcisi` | WCAG kontrastı, odak halkası, `hidden`, hareket azaltma | sonnet |
| 4 | `performans-denetcisi` | Varlık ağırlığı, `defer` sırası, ölü CSS | sonnet |
| 5 | `paylasim-seo` | Meta etiketler, Open Graph, sitemap, canonical | sonnet |
| 6 | `dil-editoru` | Türkçe imla, terim tutarlılığı, spoiler sızıntısı | sonnet |
| 7 | `baglanti-devriyesi` | Kırık iç/dış bağlantı, YouTube adresi | haiku |

1 ve 2 birbirine benziyor ama farklılar: **canon denetçisi mekanik** bakar
(isimler eşleşiyor mu, sayılar tutuyor mu), **anlatı sürekliliği anlamsal**
bakar (hikaye kendi kurallarını çiğniyor mu).

## İki çalışma biçimi

**1. Birlikte — sen çağırınca**

```
/tam-denetim
```

Yedisi de **aynı anda** koşar, bulgular tek tabloda toplanır. İş yoğun
olduğunda kullanılacak biçim bu.

Daraltmak için konu ver: `/tam-denetim sadece metin`

Tek bir uzman istiyorsan doğrudan çağır: "dil-editoru ajanını çalıştır".

**2. Ayrı ayrı — kendi takvimlerinde**

Her ajanın haftada bir kendi günü var. Günde en fazla bir ajan koşar; yük
haftaya yayılır, kullanım limiti zorlanmaz.

| Gün | Saat (TR) | Ajan |
|---|---|---|
| Pazartesi | 09:00 | Canon Denetçisi |
| Salı | 09:00 | Anlatı Sürekliliği |
| Çarşamba | 09:00 | Erişilebilirlik Bekçisi |
| Perşembe | 09:00 | Dil Editörü |
| Cuma | 09:00 | Paylaşım & SEO |
| Cumartesi | 10:00 | Performans Denetçisi |
| Pazar | 10:00 | Bağlantı Devriyesi |

Bulgu varsa telefona bildirim gelir. **Bulgu yoksa ses çıkmaz** — her hafta
"her şey yolunda" bildirimi yok.

## Ortak kurallar

Yedi tanımın hepsinde şunlar yazılı:

- **Dosya değiştirme yok.** Ajanların `Edit` ve `Write` araçları yok.
- **İçerik uydurma yok.** Eksik derebeyi adı, boş `VIDEOLAR`, netleşmemiş
  zaman çizelgesi → *eksik* diye raporlanır, doldurulmaz. Uydurulmuş
  mitolojik isim, "yakında", örnek başlık üretilmez.
- **Bilinçli kararlar bug değil.** `kanal-sitesi/CLAUDE.md` içindeki
  "Denetim sonrası eklenen kurallar" bölümü bir denetimin sonucudur.
  `outline: none` yokluğu, `hidden` kullanımı, `defer` sırası, ölçülmüş
  renk paleti — bunlar doğru hâl.
- **Ölçüm olmadan iddia yok.** "Kontrast düşük görünüyor" değil,
  "3.8:1, AA için 4.5 gerekiyor".

## Deterministik zemin

Ajanların altında `kanal-sitesi/arac/denetim.mjs` var — bağımlılıksız bir
Node betiği. 81 il eksiksizliğini, cephe dağılımını, LORE ↔ data.js
senkronunu, menü ve sitemap bütünlüğünü ölçer.

`arac/denetim-testi.sh` ise denetimin kendisini denetler: depoyu geçici bir
kopyada kasten bozup yakalanıp yakalanmadığına bakar. 12 vaka.

Bu katman ajanlardan **önce** kuruldu, bilerek. Ajan ancak ölçebildiği kadar
iyidir; ölçüm olmadan her hafta "iyi görünüyor" deyip geçer.

## Takvimi değiştirmek

Ajanların takvimi Routine olarak tanımlı. Durdurmak, sıklığını değiştirmek
veya yeni ajan eklemek için Claude'a söyle — `list_triggers` ile hepsini
görebilir.
