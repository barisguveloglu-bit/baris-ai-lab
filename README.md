# baris-ai-lab

Kendi verin üzerinde arama yapıp cevap üreten bir **RAG** hattı ve üstüne
doğruluğu ölçen bir **eval** katmanı.

Yapay zeka mühendisliğinde en yüksek getirili iki alan bunlar: RAG modele
bilmediği veriyi kullandırır, eval de "iyi çalışıyor mu" sorusunu gözle
değil sayıyla cevaplar. Fine-tuning'in çözdüğü sanılan problemlerin çoğunu
bu ikisi çözer, hem çok daha ucuza.

## Kurulum

```bash
pip install -r requirements.txt
cp .env.example .env    # ANTHROPIC_API_KEY'i doldur
```

Anahtar sadece cevap üretmek için gerekli. İndeksleme, arama ve eval'in
retrieval katmanı anahtarsız çalışır.

## Kullanım

```bash
# 1. Dokümanları indeksle
python -m rag.cli ingest data/docs

# 2. Sadece ara — model çağrısı yok, ücretsiz
python -m rag.cli search "prompt cache neden tutmuyor"

# 3. Ara ve Claude ile cevapla
python -m rag.cli ask "eval neden fine-tuning'den önce gelir"

# 4. Ölç
python -m evals.run              # retrieval metrikleri (~1 sn, ücretsiz)
python -m evals.run --judge      # + cevap üret ve hakem modelle puanla
```

Kendi verinle çalıştırmak için `data/docs/` içine `.md` / `.txt` dosyalarını
koyup `ingest`'i tekrar çalıştırman yeterli.

## Nasıl çalışıyor

```
doküman ──▶ chunk ──▶ BM25 indeks ──▶ arama ──▶ Claude ──▶ atıflı cevap
                                         │
                                         └──▶ eval: recall@k, MRR, hakem
```

| Dosya | İş |
|---|---|
| `rag/text.py` | Türkçe-duyarlı tokenizasyon |
| `rag/chunk.py` | Başlık-duyarlı, overlap'li chunking |
| `rag/store.py` | BM25 indeks + JSON kalıcılık |
| `rag/answer.py` | Retrieve + Claude ile cevap üretimi |
| `rag/cli.py` | `ingest` / `search` / `ask` |
| `evals/metrics.py` | Recall@k, MRR |
| `evals/judge.py` | LLM-as-judge (dayanaklılık + doğruluk) |
| `evals/run.py` | Eval koşucusu |

## Verilen kararlar

**Neden embedding değil BM25?** Sıfır bağımlılık, sıfır maliyet, anahtarsız
çalışır ve testler saniyeler içinde döner. Küçük/orta korpuslarda ve terim
eşleşmesinin önemli olduğu verilerde (ürün adları, hata kodları,
kısaltmalar) embedding'e yakın sonuç verir. Asıl sebep sıralama: ölçümü
önce buraya kurarsan, embedding eklediğinde "gerçekten daha iyi mi"
sorusunu sayıyla cevaplayabilirsin. Ters sırada bunu yapamazsın.

Geçiş yapmak istediğinde `Index.search` imzasını koruyup içini değiştirmen
yeterli — `answer` ve eval katmanı aynı kalır.

**Türkçe için iki özel çözüm.** Python'da `"İSTANBUL".lower()` araya birleşik
nokta koyar, bu yüzden küçük harfe çevirme manuel eşleme ile yapılıyor. Ve
Türkçe eklemeli olduğu için ("model", "modelin", "modelden" BM25'e göre üç
ayrı terim) token'ın ilk 5 harfi de ayrı bir terim olarak indeksleniyor —
tam bir stemmer değil ama recall'u belirgin şekilde artırıyor.

**Eval neden iki katmanlı?** Alt katman retrieval'dır: model çağırmaz,
ücretsizdir, saniyeler sürer. Üst katman cevap kalitesidir: yavaş ve
maliyetlidir. Doğru kaynak ilk k sonuçta değilse hiçbir prompt iyileştirmesi
cevabı düzeltemez — bu yüzden `--judge` opsiyonel ve varsayılan kapalı.

**Dayanaklılık ve doğruluk neden ayrı puan?** Bağımsızlar. Kaynağa sadık ama
soruyu cevaplamayan bir çıktı dayanaklılıktan tam, doğruluktan sıfır alır.
Tek bir "kalite" puanı bu ayrımı gizlerdi.

## Eval seti

`evals/dataset.jsonl` — 27 soru, üç tür:

- Sistemin cevaplaması gereken sorular (regresyon yakalar)
- Birden fazla kaynak gerektiren sorular
- **Cevabı kaynaklarda olmayan sorular** (`neg-*`) — sistemin uydurmak yerine
  "bilmiyorum" diyebildiğini ölçen tek şey bu

Her yeni hatayı sete bir satır olarak ekle. Zamanla sistemin hata geçmişine
dönüşür ve aynı hatanın ikinci kez geçmesini engeller.

Mevcut skorlar (15 chunk, k=5):

```
Recall@1    91.7%
Recall@3   100.0%
Recall@5   100.0%
MRR         0.958
```

## Test

```bash
pytest tests/ -q      # 15 test, API anahtarı gerektirmez
```

`tests/test_answer.py` sahte bir istemciyle çalışır: prompt'a kaynakların
girdiğini, content bloklarının doğru okunduğunu ve `stop_reason=refusal`
durumunun ele alındığını doğrular.

## CI

```bash
python -m evals.run --min-recall 0.85   # eşiğin altındaysa exit 1
```

## Sonraki adımlar

1. Kendi verini `data/docs/` içine koy, eval setini o veriye göre yaz
2. Hibrit arama: BM25 skorunu embedding skoruyla birleştir, eval'de karşılaştır
3. Reranker: ilk 20 sonucu getirip modelle yeniden sırala, MRR'a bak
4. Prompt cache: sistem promptu büyüdüğünde `cache_control` ekle
   (`data/docs/maliyet-notlari.md` bunun tuzaklarını anlatıyor)
