---
description: Numarası verilen GitHub issue'sunu proje standartlarına göre düzeltir
argument-hint: [issue-numarasi]
disable-model-invocation: true
---

$ARGUMENTS numaralı GitHub issue'sunu düzelt:

1. Issue açıklamasını oku ve gerçek talebi çıkar.
2. İlgili kodu bul, mevcut desenlere uy.
3. Düzeltmeyi uygula.
4. Davranışı doğrulayan bir test yaz.
5. Issue numarasını referans veren bir commit oluştur.

Issue belirsizse tahmin etme — hangi yorumun doğru olduğunu sor.
