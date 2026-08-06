---
description: Oturum için günlük çalışma notu oluşturur
argument-hint: [konu] [durum]
arguments: [konu, durum]
disable-model-invocation: true
---

`notes/${CLAUDE_SESSION_ID}.md` dosyasına bir günlük notu yaz:

- **Konu:** $konu
- **Durum:** $durum
- **Tarih:** !`date +%Y-%m-%d`
- **Dal:** !`git rev-parse --abbrev-ref HEAD`

Notun altına bu oturumda yaptığın işlerin kısa bir listesini ekle. Dosya zaten
varsa üzerine yazma, sonuna ekle.
