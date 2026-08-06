# Claude Code Rehberi — Özellikler ve Slash Komutları

Bu rehber Claude Code'un günlük kullanımını, yerleşik slash komutlarını ve kendi
komutlarını yazmayı anlatır. Repodaki `.claude/` klasöründe çalışan örnekler var.

---

## 1. Temel kavramlar

Claude Code terminalde çalışan bir ajan. Sen konuşuyorsun, o dosyaları okuyor,
düzenliyor, komut çalıştırıyor, test koşuyor. `claude` yazarak başlatırsın.

Yapılandırma katmanları:

| Katman | Yer | Kapsam |
| --- | --- | --- |
| Kişisel | `~/.claude/` | Bütün projelerin |
| Proje | `.claude/` (repoda) | Sadece bu repo, takımla paylaşılır |
| Kurumsal | Managed settings | Tüm organizasyon |

Dört ana uzatma noktası:

- **Skill / komut** — `/isim` ile çağırdığın hazır talimat paketi
- **Subagent** — ayrı bağlamda çalışan yardımcı ajan (`.claude/agents/`)
- **Hook** — belirli olaylarda otomatik çalışan script (`settings.json`)
- **MCP** — dış servis bağlantısı (GitHub, Figma, Drive vb.)

---

## 2. Yerleşik slash komutları

Slash komutu sadece **mesajın başında** tanınır. `/` yazınca menü açılır.

### Oturum yönetimi

| Komut | Ne yapar |
| --- | --- |
| `/help` | Komut listesi |
| `/clear` | Bağlamı sıfırlayıp yeni sohbet (`/new`, `/reset`) |
| `/compact [talimat]` | Sohbeti özetleyip bağlam açar |
| `/context` | Bağlam kullanımını görselleştirir |
| `/resume` | Eski bir sohbete döner |
| `/rewind` | Kodu ve sohbeti bir checkpoint'e geri alır |
| `/branch` | Sohbeti dallandırıp farklı bir yol dener |
| `/export` | Sohbeti düz metin olarak dışa aktarır |
| `/status` | Oturum durumu |
| `/usage` | Token kullanımı ve maliyet (`/cost`) |

### Proje ve hafıza

| Komut | Ne yapar |
| --- | --- |
| `/init` | Projeyi tarayıp `CLAUDE.md` oluşturur — yeni repoda ilk iş bu |
| `/memory` | `CLAUDE.md` dosyalarını düzenler |
| `/add-dir <yol>` | Oturuma başka bir klasör ekler |
| `/cd <yol>` | Çalışma dizinini değiştirir |
| `/diff` | Commit edilmemiş değişiklikleri interaktif gösterir |

### Model ve davranış

| Komut | Ne yapar |
| --- | --- |
| `/model [model]` | Model değiştirir |
| `/effort [low\|medium\|high\|xhigh\|max]` | Düşünme derinliği |
| `/fast [on\|off]` | Hızlı mod (model küçülmez, çıktı hızlanır) |
| `/plan` | Plan moduna geçer — büyük değişiklikten önce |
| `/goal <koşul>` | Claude'a hedef verir, ona doğru çalışır |
| `/config` | Ayarlar arayüzü (`/settings`) |
| `/permissions` | İzin kurallarını yönetir |

### Uzantılar

| Komut | Ne yapar |
| --- | --- |
| `/agents` | Subagent'ları yönetir |
| `/hooks` | Hook yapılandırmasını gösterir |
| `/mcp` | MCP sunucularını yönetir |
| `/skills` | Skill görünürlüğünü ayarlar |
| `/doctor` | Kurulum sağlık kontrolü |

### Paketle gelen skill'ler (bundled)

| Komut | Ne yapar |
| --- | --- |
| `/code-review [seviye]` | Diff'i hata ve iyileştirme için inceler |
| `/security-review` | Diff'te güvenlik açığı arar |
| `/simplify` | Kodu sadeleştirir |
| `/debug [açıklama]` | Debug log açıp sorunu araştırır |
| `/run`, `/verify` | Uygulamayı gerçekten çalıştırıp değişikliği doğrular |
| `/batch <talimat>` | Kod tabanında paralel toplu değişiklik |
| `/loop [aralık] [prompt]` | Bir işi periyodik tekrarlar |
| `/deep-research <soru>` | Web'de araştırıp kaynaklı rapor üretir |

Not: `/verify` ve `/code-review` sadece sen çağırınca çalışır — zaman ve token
harcayan uzun işler olduğu için kontrol sende.

---

## 3. Klavye kısayolları ve girdi biçimleri

| Girdi | Etki |
| --- | --- |
| `Shift+Tab` | İzin modunu değiştirir (plan / kabul et / normal) |
| `Esc` | Claude'u durdurur |
| `Esc Esc` | Önceki mesaja döner, düzenler |
| `Ctrl+R` | Ayrıntılı çıktı |
| `Ctrl+C` / `Ctrl+D` | İptal / çıkış |
| `↑` | Komut geçmişi |
| `#` ile başlayan satır | Doğrudan hafızaya (`CLAUDE.md`) yazar |
| `!` ile başlayan satır | Bash modu — komutu direkt çalıştırır |
| `@dosya` | Dosyayı bağlama ekler |

---

## 4. Kendi slash komutunu yazmak

Artık özel komutlar **skill** ile birleşti. İki biçim de çalışır:

- `.claude/commands/deploy.md` → `/deploy` (basit, tek dosya)
- `.claude/skills/deploy/SKILL.md` → `/deploy` (klasör, ek dosya alabilir)

Aynı isim varsa skill kazanır. Yeni yazacaksan skill biçimini tercih et.

### En basit örnek

`.claude/skills/deploy/SKILL.md`:

```markdown
---
description: Uygulamayı production'a deploy eder
disable-model-invocation: true
---

$ARGUMENTS ortamına deploy et:

1. Testleri çalıştır
2. Build al
3. Deploy et
4. Sağlık kontrolü yap
```

Artık `/deploy staging` yazabilirsin.

### Frontmatter alanları (en çok kullanılanlar)

| Alan | İşlevi |
| --- | --- |
| `description` | Ne yaptığı ve ne zaman kullanılacağı — Claude buna bakarak otomatik çağırır |
| `argument-hint` | Otomatik tamamlamada görünen ipucu, örn. `[issue-no]` |
| `arguments` | İsimli argümanlar; `$isim` olarak kullanılır |
| `disable-model-invocation: true` | Sadece sen çağırabilirsin — deploy, commit gibi yan etkili işler için |
| `user-invocable: false` | Sadece Claude çağırır — arka plan bilgisi için |
| `allowed-tools` | O tur için izin istemeden kullanılabilecek araçlar |
| `disallowed-tools` | Skill aktifken yasaklanan araçlar |
| `model`, `effort` | O skill için model / düşünme seviyesi |
| `context: fork` | Ayrı bir subagent bağlamında çalıştır |
| `agent` | `context: fork` ile hangi subagent tipi (`Explore`, `Plan`, ...) |
| `paths` | Sadece bu glob'lara uyan dosyalarla çalışırken devreye girsin |
| `hooks` | Skill yaşam döngüsüne bağlı hook'lar |

### Argüman değişkenleri

| Değişken | Anlamı |
| --- | --- |
| `$ARGUMENTS` | Tüm argümanlar |
| `$0`, `$1`, `$2` | Sıraya göre tek argüman (`$ARGUMENTS[0]` kısaltması) |
| `$isim` | `arguments` frontmatter'ında tanımlı isimli argüman |
| `${CLAUDE_SESSION_ID}` | Oturum kimliği |
| `${CLAUDE_SKILL_DIR}` | Skill'in kendi klasörü — yanındaki script'i çağırmak için |
| `${CLAUDE_PROJECT_DIR}` | Proje kökü |

Çok kelimeli argümanı tırnağa al: `/komut "iki kelime" ikinci` → `$0` =
`iki kelime`. Metinde gerçek `$1` yazacaksan `\$1` ile kaçır.

### Dinamik bağlam enjeksiyonu

`` !`komut` `` yazarsan, komut **Claude içeriği görmeden önce** çalışır ve yerine
çıktısı geçer. Bu Claude'un komutu çalıştırması değil, ön işlemedir:

```markdown
---
description: Commit edilmemiş değişiklikleri özetler
---

## Mevcut değişiklikler

!`git diff HEAD`

## Görev

Yukarıdaki diff'i üç maddede özetle, riskli noktaları listele.
```

Çok satırlı komut için ` ```! ` ile açılan blok kullanılır:

````markdown
```!
node --version
git status --short
```
````

`!` işareti satır başında veya bir boşluktan hemen sonra olmalı; `KEY=!`cmd``
çalışmaz, düz metin kalır.

### Alt klasörler ve isim çakışması

- `apps/web/.claude/skills/deploy/SKILL.md` → `/apps/web:deploy`
- Plugin skill'leri → `/plugin-adi:skill-adi`

Monorepo'da her paket kendi skill'ini taşıyabilir; Claude o paketin dosyalarıyla
çalışırken doğru varyantı seçer.

### Komut zincirleme

Bir mesajın başında birden fazla skill dizebilirsin: `/testleri-yaz /issue-duzelt 123`
İkisi de yüklenir, `123` ikisine de argüman olarak gider. En fazla 6 skill.

### Bilmen gereken davranışlar

- Skill içeriği bir kez yüklenince **oturum boyunca bağlamda kalır**. O yüzden
  kısa tut; her satır tekrar eden token maliyeti.
- `allowed-tools` izni sadece o tur geçerli, sonraki mesajında düşer.
- Skill dosyalarını düzenlersen Claude Code değişikliği **yeniden başlatmadan**
  yakalar.
- `SKILL.md` 500 satırı geçmesin; detayı yanına ayrı dosya olarak koy ve
  `SKILL.md` içinden referans ver.

---

## 5. Bu repodaki örnekler

| Dosya | Komut | Gösterdiği şey |
| --- | --- | --- |
| `.claude/skills/degisiklik-ozeti/SKILL.md` | `/degisiklik-ozeti` | Dinamik bağlam enjeksiyonu (`` !`git diff` ``) |
| `.claude/skills/issue-duzelt/SKILL.md` | `/issue-duzelt 42` | `$ARGUMENTS`, `argument-hint`, manuel çağrı |
| `.claude/skills/repo-arastir/SKILL.md` | `/repo-arastir auth akışı` | `context: fork` + `agent: Explore` |
| `.claude/commands/gunluk-not.md` | `/gunluk-not` | Eski `commands/` biçimi, isimli argümanlar |

Denemek için repo kökünde `claude` başlat ve `/degisiklik-ozeti` yaz.

---

## 6. Öğrenme sırası önerisi

1. `/init` çalıştır, `CLAUDE.md` oluştur.
2. Bir hafta yerleşik komutlarla çalış: `/plan`, `/diff`, `/code-review`, `/compact`.
3. Üçüncü kez aynı talimatı yapıştırdığında onu skill'e çevir.
4. Yan etkili işlere (`deploy`, `commit`) `disable-model-invocation: true` koy.
5. Otomatik davranış istiyorsan (her düzenlemeden sonra formatla gibi) skill değil
   **hook** yaz — onu Claude değil, harness çalıştırır, yani garantidir.

---

## Kaynaklar

- Skill'ler: https://code.claude.com/docs/en/skills
- Komut referansı: https://code.claude.com/docs/en/commands
- Hook'lar: https://code.claude.com/docs/en/hooks
- Subagent'lar: https://code.claude.com/docs/en/sub-agents
