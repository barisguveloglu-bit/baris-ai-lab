# baris-ai-lab

Kendi verin üzerinde arama yapıp cevap üreten bir **RAG** hattı ve üstüne
doğruluğu ölçen bir **eval** katmanı.

Üç arama modu var ve hangisinin daha iyi olduğunu tahmin etmiyorsun —
`--compare` ile kendi verinde ölçüyorsun.

---

## Hemen dene (API anahtarı gerekmeden)

Arama ve ölçüm katmanının tamamı anahtarsız çalışır. Embedding modeli de
yerel çalışıyor, yani hibrit aramayı hiçbir hesap açmadan deneyebilirsin.

```bash
git clone https://github.com/barisguveloglu-bit/baris-ai-lab
cd baris-ai-lab
pip install -r requirements.txt

python -m rag.cli ingest data/docs                    # indeksle
python -m rag.cli search "cache neden tutmuyor"       # ara
python -m evals.run                                   # ölç
```

Hibrit aramayı da açmak için (hâlâ anahtarsız):

```bash
pip install "voyageai[local]"
python -m rag.cli embed                               # ilk seferde model iner
python -m evals.run --compare                         # modları karşılaştır
```

Cevap üretmek ve reranking için Anthropic anahtarı gerekir:

```bash
cp .env.example .env && export ANTHROPIC_API_KEY=sk-ant-...
python -m rag.cli ask "eval neden fine-tuning'den önce gelir" --mode rerank
```

### Neyin neye ihtiyacı var

| Ne yapıyorsun | Gereken |
|---|---|
| `ingest`, `search --mode bm25`, `evals.run` | **Hiçbir şey** |
| `embed`, `--mode hybrid` | `pip install "voyageai[local]"` — anahtar yok |
| `ask`, `--judge`, `--mode rerank` | `ANTHROPIC_API_KEY` |
| `--mode rerank --reranker voyage` | `VOYAGE_API_KEY` |

---

## Arama modları

| Mod | Ne yapar | Maliyet |
|---|---|---|
| `bm25` | Kelime eşleştirme | Ücretsiz, anahtarsız |
| `hybrid` | BM25 + embedding, RRF ile birleştirilmiş | Yerel modelle ücretsiz |
| `rerank` | Hibrit + son eleme | Sorgu başına 1 model çağrısı |

```bash
python -m rag.cli search "soru" --mode hybrid
python -m rag.cli ask "soru" --mode rerank
python -m evals.run --mode hybrid
```

## Ölçülen sonuçlar

Bu repodaki örnek korpusta (3 doküman, 15 chunk, 27 soru), `k=1`:

```
mod                                        R@1     R@3     R@5     MRR   hata@1
------------------------------------------------------------------------------
BM25                                    91.7%   91.7%   91.7%   0.917     8.3%
BM25 + voyage-4-nano (RRF)             100.0%  100.0%  100.0%   1.000     0.0%
```

Hibrit arama BM25'in kaçırdığı iki soruyu yakaladı.

**Ama bu sayıyı fazla ciddiye alma:** 15 chunk'lık bir korpusta %100'e
çıkmak kolay. Anthropic'in gerçek ölçekte ölçtüğü iyileşme %49'du. Bu
tablonun değeri mutlak sayılarda değil, **kendi verinde aynı ölçümü
yapabiliyor olmanda.**

---

## Nasıl çalışıyor

```
                     ┌──▶ BM25 ────────┐
doküman ─▶ chunk ─┤                 ├─▶ RRF ─▶ rerank ─▶ Claude ─▶ atıflı cevap
                     └──▶ embedding ───┘                    │
                                                            └──▶ eval
```

| Dosya | İş |
|---|---|
| `rag/text.py` | Türkçe-duyarlı tokenizasyon |
| `rag/chunk.py` | Başlık-duyarlı, overlap'li chunking |
| `rag/store.py` | BM25 indeks + JSON kalıcılık |
| `rag/embed.py` | Embedding sağlayıcısı + vektör indeksi (kosinüs) |
| `rag/retrieve.py` | RRF füzyonu + üç arama modu |
| `rag/rerank.py` | Claude ve Voyage reranker'ları |
| `rag/answer.py` | Retrieve + Claude ile cevap üretimi |
| `rag/cli.py` | `ingest` / `embed` / `search` / `ask` |
| `evals/metrics.py` | Recall@k, MRR |
| `evals/judge.py` | LLM-as-judge (dayanaklılık + doğruluk) |
| `evals/run.py` | Eval koşucusu, `--compare` |

---

## Verilen kararlar

**Neden BM25 ve embedding birlikte?** Anthropic'in
[Contextual Retrieval](https://www.anthropic.com/engineering/contextual-retrieval)
ölçümü: sadece embedding %5.7 başarısızlık, embedding + BM25 %2.9 (%49
azalma), reranking eklenince %1.9 (%67 azalma). İkisi birbirinin körlüğünü
kapatıyor — BM25 nadir terimlerde (ürün adı, hata kodu, kısaltma) güçlü,
embedding eş anlamlıda güçlü.

**Neden RRF (Reciprocal Rank Fusion)?** BM25 skoru sınırsız bir sayı,
kosinüs benzerliği -1 ile 1 arasında. Bunları toplayamazsın; normalize
etmek de korpusa göre değişen kırılgan bir iş. RRF skorları tamamen atıp
sadece **sıralara** bakar, böylece ölçek problemi ortadan kalkar.
`weights` ile hangi aramaya ne kadar güveneceğini ayarlayabilirsin.

**Neden reranker varsayılanı Claude?** Elindeki anahtarla çalışır, yeni bir
sağlayıcı hesabı gerektirmez. Voyage'ın `rerank-2.5`'i daha ucuz ve hızlı,
`--reranker voyage` ile açılır.

**Neden reranker hatada sıralamayı bozmuyor?** Model bozuk JSON döndürürse
veya isteği reddederse, arama sonucu olduğu gibi geçer — kötü sıralama,
sıralama yokluğundan iyidir. Ama **anahtar eksikse baştan hata verir**:
yapılandırma hatasının sessizce düşük eval skoruna dönüşmesi, düzeltmesi en
zor hata türüdür.

**Neden eval iki katmanlı?** Alt katman retrieval'dır: model çağırmaz,
ücretsizdir, saniyeler sürer. Üst katman cevap kalitesidir: yavaş ve
maliyetlidir. Doğru kaynak ilk k sonuçta değilse hiçbir prompt iyileştirmesi
cevabı düzeltemez — bu yüzden `--judge` opsiyonel ve varsayılan kapalı.

**Dayanaklılık ve doğruluk neden ayrı puan?** Bağımsızlar. Kaynağa sadık ama
soruyu cevaplamayan bir çıktı dayanaklılıktan tam, doğruluktan sıfır alır.

---

## Eval seti

`evals/dataset.jsonl` — 27 soru, üç tür:

- Sistemin cevaplaması gereken sorular (regresyon yakalar)
- Birden fazla kaynak gerektiren sorular
- **Cevabı kaynaklarda olmayan sorular** (`neg-*`) — sistemin uydurmak yerine
  "bilmiyorum" diyebildiğini ölçen tek şey bu

Her yeni hatayı sete bir satır olarak ekle. Zamanla sistemin hata geçmişine
dönüşür ve aynı hatanın ikinci kez geçmesini engeller.

## Test

```bash
pytest tests/ -q      # 31 test, API anahtarı gerektirmez
```

Sahte istemci, sahte embedder ve sahte reranker ile çalışır: RRF füzyonunun
doğruluğunu, reranker'ın bozuk çıktıya dayanıklılığını ve `refusal`
durumunun ele alındığını doğrular.

## CI

```bash
python -m evals.run --min-recall 0.85   # eşiğin altındaysa exit 1
```

---

## Bilinen eksikler

Anthropic'in tavsiye ettiği ama henüz yapmadıklarımız:

- **Contextual retrieval** — her chunk'ı embed etmeden önce başına dokümandaki
  yerini anlatan 50-100 token'lık açıklama eklemek. Prompt cache ile milyon
  token başına ~1 dolara mal oluyor.
- **Hakem kalibrasyonu** — hakemin puanlarının doğru olup olmadığını insan
  etiketiyle karşılaştırmadık. Şu an ölçüm aletini ölçmedik.
- **Hakeme "Bilinmiyor" kaçış kapısı** — şu an 0/1/2 dışına çıkamıyor.
- **Gerçek hatalardan gelen eval soruları** — mevcut 27 soru sentetik.

Ayrıca: bilgi tabanın **200.000 token'ın (~500 sayfa) altındaysa** Anthropic
RAG kurmamanı, her şeyi doğrudan prompt'a koyup cache'lemeni öneriyor. Bu
repo, verin o eşiği geçtiğinde hazır olsun diye duruyor.
