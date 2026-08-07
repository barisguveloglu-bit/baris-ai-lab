# Başkent Işın Haritaları

Bir ülkenin sınırlarını kodla çizip **başkentinden 360° boyunca eşit açılarla düz ışınlar**
yayan, bu ışınları sınıra ilk değdikleri noktada kesen etkileşimli harita.
Hiçbir çizgi ülke sınırının dışına taşmaz.

**Sıra 01 — Türkiye / Ankara.** Sonraki ülkeler aynı motor üzerine eklenecek.

Tek dosya, bağımlılık yok: `index.html` dosyasını tarayıcıda aç.

## Nasıl çalışıyor

**1 — İzdüşüm.** Sınır noktaları (`[boylam, enlem]`) eşit dikdörtgen izdüşümle ekran
koordinatına çevrilir; boylam `cos(ortalama enlem)` ile ölçeklenir ki ülke yassı görünmesin.
İzdüşüm afin olduğu için açı hesapları doğrudan ekran düzleminde yapılabilir.

**2 — Işın–kenar kesişimi.** Her ışın için `O + t·d` (t ≥ 0) parametrik doğrusu, sınır
çokgeninin her `A→B` kenarıyla analitik olarak kesiştirilir:

```
e = B − A
den = e.x·d.y − e.y·d.x        // paralel ise 0
u   = ((O−A).x·d.y − (O−A).y·d.x) / den    // kenar üzerindeki oran, 0..1 olmalı
t   = ((O−A).x·e.y − (O−A).y·e.x) / den    // ışın üzerindeki mesafe
```

**3 — İlk çıkış noktası.** Geçerli kesişimler arasından **en küçük pozitif `t`** seçilir.
Kritik nokta bu: çokgen içbükey olduğu için (Marmara girintisi, Çanakkale Boğazı, Hatay
koridoru) bir ışın sınırı birden çok kez kesebilir. En küçük `t`, ışının ülkeyi **ilk terk
ettiği** yerdir; orada kesmek çizginin denize ya da komşu ülkeye geçmesini imkânsız kılar.

**4 — Uzunluk.** Uç nokta ters izdüşümle coğrafi koordinata döndürülür ve başkente olan
gerçek mesafe haversine ile km cinsinden hesaplanır.

Ek olarak ışınlar karaya `clipPath` ile de kırpılır — geometri zaten garanti veriyor,
bu ikinci emniyet kemeri.

## Doğrulama

Sayfadaki **“sınır dışına taşan”** sayacı her çizimde ışın uçlarını ve orta noktalarını
çift–tek (even–odd) testiyle kontrol eder ve `0` gösterir.

Bağımsız doğrulama olarak 8 / 36 / 90 / 180 / 360 / 720 / 2000 ışınlı yedi ayrı çizim,
her ışın 40 ara noktadan örneklenerek sınandı: **toplam 3394 ışının tamamı sınır içinde**,
kesişim bulunamayan ışın yok. Ölçülen mesafeler de tutarlı — kuzeye 217 km (Karadeniz),
güneye 431 km (Akdeniz), batıya 563 km (Ege), doğuya 988 km (İran sınırı).

## Kontroller

| Kontrol | Ne yapar |
| --- | --- |
| Işın sayısı | 8–720 arası; açı adımı otomatik hesaplanır (720 ışın = 0.50°) |
| Menzil halkaları | Ankara’dan 200 km aralıklı eş uzaklık eğrileri, karaya kırpılı |
| Uzunluğa göre renk | Işın kalınlığı/opaklığı uzunlukla artar |
| Tarama | Işınları saat yönünde sırayla çizer |
| Fare | Harita üzerinde imlecin açısı hesaplanıp en yakın ışın vurgulanır, yön + km okunur |

## Yeni ülke ekleme

`index.html` içindeki `COUNTRIES` kaydına bir giriş eklemek yeterli — geometri, izdüşüm,
istatistik ve çizim tarafında değişiklik gerekmez:

```js
const COUNTRIES = {
  TR: { /* ... */ },

  XX: {
    name: "Ülke adı",
    capital: { name: "Başkent", lon: 0.0, lat: 0.0 },
    rings: [[ [lon, lat], [lon, lat], /* ... saat yönünde, kapatmaya gerek yok */ ]],
    cities: [ { n: "Şehir", lon: 0.0, lat: 0.0 } ]   // isteğe bağlı referans noktaları
  }
};
```

`rings` bir **dizi dizisi**: adalar veya kopuk parçalar için birden fazla halka verilebilir,
kesişim taraması hepsini birlikte değerlendirir.

## Sınır verisi hakkında

Türkiye sınırı 117 noktalık sadeleştirilmiş bir kıyı/sınır izidir; ülke siluetini ve
ışın uzunluklarını doğru verecek çözünürlükte, ama kadastro hassasiyetinde değil.
İstanbul Boğazı iki noktadan geçilerek Trakya ile Anadolu tek bir kapalı halkada
birleştirilmiştir; bu yüzden boğazın kendisi haritada ince bir kara şeridi olarak görünür.
