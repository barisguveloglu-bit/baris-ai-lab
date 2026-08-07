# RAG Notları

## RAG nedir

RAG (Retrieval-Augmented Generation), modele soruyu sormadan önce kendi
verinden ilgili parçaları bulup bağlama koyma tekniğidir. Model cevabı
hafızasından değil, önüne konan kaynaklardan üretir.

Kazandırdığı üç şey: modelin eğitim verisinde olmayan bilgiyi kullanabilmesi,
cevabın kaynağını gösterebilmesi (atıf), ve veri değiştiğinde modeli yeniden
eğitmek yerine sadece indeksi güncellemenin yeterli olması.

## Chunking

Doküman modele bütün olarak verilmez; parçalara (chunk) bölünür. Chunk çok
büyükse bağlama alakasız metin girer ve model dağılır; çok küçükse cevabın
tamamı tek parçada bulunmaz.

Pratik başlangıç: 800-1500 karakter arası chunk, aralarında 100-200 karakter
overlap. Overlap'in sebebi sınır kaybıdır — bir cevabın yarısı bir chunk'ın
sonunda, yarısı diğerinin başındaysa hiçbir chunk tek başına yeterli olmaz.

Markdown gibi yapılı dokümanlarda önce başlıklardan bölmek, kör karakter
sayısına göre bölmekten daha iyi sonuç verir. Başlık aynı zamanda güçlü bir
arama sinyalidir, indekse dahil edilmelidir.

## BM25 mi embedding mi

BM25 klasik bir terim eşleştirme algoritmasıdır: sorgudaki kelimelerin
dokümanda ne sıklıkta geçtiğine ve o kelimelerin korpusta ne kadar nadir
olduğuna bakar. Bağımlılığı ve maliyeti yoktur.

Embedding tabanlı arama metni vektöre çevirir ve anlamsal yakınlığa bakar.
"Araba nasıl çalışır" sorgusuyla "otomobil motoru" metnini eşleştirebilir;
BM25 bunu kaçırır.

Buna karşılık BM25 nadir ve tam eşleşmesi gereken terimlerde — ürün adları,
hata kodları, kısaltmalar, özel isimler — embedding'den daha güvenilirdir.
Üretimde en iyi sonuç genellikle ikisini birleştiren hibrit aramadan çıkar.

## Türkçe'de arama

Türkçe eklemeli bir dildir: "model", "modeli", "modelin", "modelden" aynı
kökten türer ama BM25 için bunlar dört farklı terimdir. Bu, recall'u düşürür.

Tam bir Türkçe stemmer kurmadan önce denenecek ucuz çözüm, token'ın ilk 5
harfini ek bir terim olarak indekslemektir. Kaba ama eklerin çoğunu kırpar ve
gözle görülür fayda sağlar.

İkinci tuzak `str.lower()`. Python'da "İSTANBUL".lower() çağrısı araya
birleşik bir nokta karakteri koyar. Türkçe metinlerde küçük harfe çevirmeyi
manuel eşleme ile yapmak gerekir.

## Sık yapılan hata

En sık hata, retrieval katmanını ölçmeden doğrudan cevap kalitesine bakmaktır.
Cevap kötü geldiğinde prompt değiştirilir, model büyütülür, sıcaklık ayarlanır
— oysa sorun çoğu zaman doğru chunk'ın hiç bulunamamış olmasıdır.

Kural: önce retrieval'ı ölç. Doğru kaynak ilk k sonuç içinde değilse, hiçbir
prompt iyileştirmesi cevabı düzeltemez.
