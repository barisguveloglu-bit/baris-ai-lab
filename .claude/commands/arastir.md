---
description: Konuyu dış agent'a (Gemini CLI) araştırtır, sonucu doğrulayıp düzelterek temiz metin olarak sunar
argument-hint: <araştırılacak konu>
---

Araştırılacak konu: **$ARGUMENTS**

Bu üç aşamalı bir işlem. Sırayla yap, aşama atlama.

Mimarideki ayrım önemli: **araştırmayı sen yapmıyorsun.** Dış agent yapıyor,
sen onu yönetiyor ve çıktısını denetliyorsun. Kendin araştırmaya başlarsan
sistemin varlık sebebi ortadan kalkar — iki bağımsız modelin birbirini
kontrol etmesi.

## Aşama 1 — Dış agent'ı çalıştır

```bash
./scripts/dis-arastirmaci.sh "<konu ve alt sorular>"
```

Konuyu ham haliyle geçme; önce 3-6 alt soruya böl ve hepsini tek prompt
içinde ver. Konu bu repoyla ilgiliyse hangi dosyalara bakması gerektiğini
de yaz.

Konu genişse scripti farklı alt alanlarla 2-3 kez çağır. Aynı alanı iki kez
verme — çakışan bulgular zaman kaybı.

**Çıkış kodlarına göre davran:**
- `3` (GEMINI_API_KEY yok) → kullanıcıya scriptin bastığı kurulum adımlarını
  göster ve sor: anahtarı kuracak mı, yoksa dahili `arastirmaci` agent'ıyla
  mı devam edelim. Sessizce dahiliye düşme — kullanıcı hangi modelin
  araştırdığını bilmeli.
- `124` (zaman aşımı) → konuyu daralt ve bir kez daha dene. Yine olmazsa
  dahili agent'a geç ve bunu kullanıcıya söyle.
- `127` (gemini kurulu değil) → `npm install -g @google/gemini-cli`
- Diğer sıfırdan farklı kodlar → hata metnini kullanıcıya olduğu gibi aktar,
  kendi tahminini gerçek gibi sunma.

## Aşama 2 — Doğrula ve düzelt (senin asıl işin, atlanamaz)

Gemini'nin çıktısını **olduğu gibi kullanıcıya verme.** Bu aşama sistemin
tamamının değer kaynağı:

1. **DOĞRULAMA GEREKTİRENLER** bölümündeki her maddeyi kendin kontrol et —
   WebFetch/WebSearch ile kaynağa git, iddiayı gerçekten söylüyor mu bak.
2. **Güveni DÜŞÜK** olan her iddiayı ya bağımsız doğrula ya da çıkar.
3. **Kod iddialarını** Read/Grep ile repoda bizzat gör. "Şu dosyada şu var"
   demesi yeterli değil.
4. **URL'leri aç.** Halüsinasyonun en sık yeri düzgün görünen ama var olmayan
   linklerdir. Açılmayan her linki işaretle.
5. **Çok spesifik sayı ve tam alıntılara şüpheyle bak** — uydurmanın diğer
   klasik yeri burası.
6. **Tarihleri bugüne göre kontrol et.** Eski bilgiyi ya güncelle ya da
   "şu tarih itibarıyla" diye işaretle.
7. **ÇELİŞKİLER** bölümünü çöz; çözemiyorsan çelişki olarak sun, tek tarafı
   seçip diğerini gizleme.

Gemini'nin sonucunu ne peşinen doğru ne peşinen yanlış kabul et. Kontrol et,
düzelt, doğru çıkanı doğru olarak onayla.

## Aşama 3 — Kullanıcıya sun

Temiz, okunabilir bir metin yaz. Ham agent çıktısını yapıştırma.

- Doğrudan cevapla başla, süreç anlatımıyla değil
- Her önemli iddianın yanında kaynak linki olsun
- Emin olmadığın şeyi emin olmadığını söyleyerek yaz
- Bulunamayan bilgiyi sessizce atlama, "bulunamadı" diye belirt

Sonuna şu bölümü **her zaman** ekle:

```
## Denetim kaydı
- Araştıran: Gemini <model> · Doğrulayan: Claude
- Kontrol edilen iddia: <n> · Düzeltilen: <n> · Çıkarılan: <n>
- <düzeltme varsa: agent ne demişti → gerçek neydi, tek satır>
```

Bu bölüm kullanıcının sisteme güvenmesinin tek yolu. Hiç düzeltme
gerekmediyse "Düzeltme gerekmedi, tüm iddialar doğrulandı" yaz — ama bunu
ancak gerçekten hepsini kontrol ettiysen yaz.

Uzunluk konuya göre: basit soruya 3 paragraf, karmaşık konuya bölümlü rapor.
Doldurma yapma.
