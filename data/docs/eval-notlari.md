# Eval Notları

## Neden eval

Eval, "sistem iyi çalışıyor mu" sorusunu gözle değil sayıyla cevaplama
işidir. Eval altyapısı olmadan yapılan her prompt değişikliği bir tahmindir:
bir örnekte iyileşen şey on örnekte bozulmuş olabilir ve bunu fark etmezsin.

Eval kurmanın asıl getirisi hız değil, geri alınabilirliktir. Bir değişikliğin
skoru düşürdüğünü görebiliyorsan, o değişikliği geri alabilirsin.

## Retrieval metrikleri

RAG'de eval iki katmanlıdır. Alt katman retrieval'dır ve model çağırmadan,
saniyeler içinde, ücretsiz ölçülür.

Recall@k: doğru kaynak ilk k sonuç içinde mi? 0 veya 1 döner, tüm sorular
üzerinden ortalaması alınır. Tek bir sayıyla "arama çalışıyor mu" sorusunu
cevaplar. En önemli metrik budur.

MRR (Mean Reciprocal Rank): doğru kaynak kaçıncı sırada bulundu? İlk sıradaysa
1, ikinci sıradaysa 1/2, üçüncüdeyse 1/3. Recall@k'nin göremediği şeyi görür:
doğru kaynak listede ama dibe düşmüşse recall 1 der, MRR düşük çıkar.

İkisini birlikte okumak gerekir. Recall yüksek ama MRR düşükse sıralama
bozuktur; recall düşükse arama tamamen kaçırıyordur.

## Üretim metrikleri

Üst katman cevabın kendisidir ve model çağrısı gerektirir, dolayısıyla
yavaş ve maliyetlidir. Retrieval düzelmeden buraya bakmak zaman kaybıdır.

Groundedness (dayanaklılık): cevaptaki her iddia verilen kaynaklarda var mı?
Halüsinasyonu yakalayan metrik budur.

Correctness (doğruluk): cevap sorulan soruyu gerçekten cevaplıyor mu?

Bu ikisini ayrı ölçmek gerekir çünkü bağımsızdırlar. Kaynağa sadık ama soruyu
cevaplamayan bir çıktı groundedness'tan tam alır, correctness'tan sıfır.

## LLM-as-judge

Groundedness ve correctness'i elle puanlamak ölçeklenmez. Yerine bir modele
hakemlik yaptırılır: soru, cevap ve kaynaklar verilip yapılandırılmış bir
puan istenir.

Üç kural: hakem modeli cevabı üreten modelden ayrı bir çağrıda çalıştır,
puanı serbest metin yerine şema ile (structured output) al, ve hakemin
kendisini ara sıra elle doğrula. Hakem de bir model, o da yanılır.

Puan aralığını dar tut. 0-10 yerine 0-1-2 gibi üç kademe daha tutarlı sonuç
verir; modeller 7 ile 8 arasında istikrarlı ayrım yapamaz.

## Dataset

Eval seti küçük başlar. 20-30 soru çoğu sistem için yeterlidir; asıl mesele
sayı değil kapsamdır.

Sete mutlaka konmasi gereken üç tür soru var: sistemin kolay cevapladığı
sorular (regresyon yakalar), bilinen zor sorular, ve cevabı kaynaklarda
olmayan sorular. Sonuncusu kritiktir — sistemin "bilmiyorum" diyebildiğini
ölçen tek şeydir.

Her yeni hatayı sete bir satır olarak ekle. Eval seti zamanla sistemin
hata geçmişine dönüşür ve aynı hatanın ikinci kez geçmesini engeller.
