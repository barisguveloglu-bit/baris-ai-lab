# Claude Code'u Mobilde "izin sormadan" çalıştırmak

## Kısa cevap

O YouTube'da paylaşılan komut **sadece kendi bilgisayarındaki terminal için** geçerli:

```bash
echo "alias cc='claude --dangerously-skip-permissions'" >> ~/.zshrc && source ~/.zshrc
```

Mobilde (Claude mobil uygulaması / claude.ai/code) **terminal yok**. Oturum, Anthropic'in
bulutunda izole bir konteynerde açılıyor, repo GitHub'dan taze klonlanıyor ve `claude`
komutunu senin yerine sistem başlatıyor. Yani yazacağın bir `cc` komutu yok → alias'ın
karşılığı da yok. `~/.zshrc` her oturumda sıfırlandığı için oraya yazmak da işe yaramaz.

## Mobildeki gerçek karşılığı

Resmî dokümanın dediği gibi: *"To change settings for a cloud session, use environment
variables or commit settings files to the repository."*

Yani ayarı **repoya commit'liyorsun**. Bu repoda o dosya: [`.claude/settings.json`](../.claude/settings.json)

```json
{
  "permissions": {
    "defaultMode": "bypassPermissions",
    "allow": ["Read", "Glob", "Grep", "Edit", "Write", "Bash", "..."],
    "deny": ["Bash(rm -rf /*)", "Read(./.env)", "..."]
  }
}
```

- `defaultMode: "bypassPermissions"` → `--dangerously-skip-permissions` bayrağının bire bir
  karşılığı.
- `allow` listesi bilerek ayrıca duruyor: bazı kurulumlar güvenlik gereği proje
  dosyasından gelen `bypassPermissions`'ı yok sayabiliyor. O durumda bile `allow` listesi
  devrede kalır ve pratikte izin sorusu görmezsin. Kemer + askı.
- `deny` her zaman `allow`'u ezer — geri dönüşü olmayan birkaç şeyi (repo silme, force
  push, `.env` / SSH anahtarı okuma) dışarıda tuttum.

Dosya commit'lendiği için **telefondan açtığın her yeni oturumda otomatik geçerli**.
Kurulum yok, tek seferlik.

## Daha yumuşak alternatifler

`defaultMode` değerini değiştirerek dozu ayarlayabilirsin:

| Değer | Ne yapar |
|---|---|
| `bypassPermissions` | Hiç sormaz. `--dangerously-skip-permissions` ile aynı. (şu anki ayar) |
| `auto` | Bir sınıflandırıcı karar verir: güvenli işler geçer, riskli olanlar sorulur. **Önerilen orta yol.** |
| `acceptEdits` | Dosya düzenlemelerini sormadan yapar, komutları sorar. |
| `default` | Standart — her hassas işlemde sorar. |

## Dikkat

`bypassPermissions` adı üstünde: Claude repoda ne isterse yapar, sormadan. Bulut oturumu
izole bir VM'de çalıştığı ve kimlik bilgileri konteynerin dışında tutulduğu için buradaki
risk lokal makinede aynı bayrağı açmaktan **belirgin şekilde düşük** — ama yine de
Claude'un push'ladığı diff'i PR'da gözden geçirmeden merge etme.

## Bonus: paylaşılan komutta yazım hatası var

```bash
echo "alias cc='claude --dangerously-skip-permissions" >> ~/.zshrc
#                                                    ^ kapanış tırnağı eksik
```

Bu haliyle `~/.zshrc` dosyasına kapanmamış tırnak içeren bozuk bir satır yazar ve
zsh'ın açılışta hata vermesine yol açar. Lokalde denersen doğrusu:

```bash
echo "alias cc='claude --dangerously-skip-permissions'" >> ~/.zshrc && source ~/.zshrc
```
