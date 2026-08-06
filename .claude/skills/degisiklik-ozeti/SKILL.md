---
description: Commit edilmemiş değişiklikleri özetler ve riskli noktaları işaretler. Kullanıcı "ne değişti", "diff'ime bak" veya commit mesajı istediğinde kullan.
allowed-tools: Bash(git diff *) Bash(git status *)
---

## Mevcut değişiklikler

!`git status --short`

!`git diff HEAD`

## Görev

Yukarıdaki değişiklikleri iki-üç madde halinde özetle. Ardından fark ettiğin
riskleri listele: eksik hata yönetimi, koda gömülmüş sabit değerler,
güncellenmesi gereken testler. Diff boşsa commit edilmemiş değişiklik olmadığını
söyle.
