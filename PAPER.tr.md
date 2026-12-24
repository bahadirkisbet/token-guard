# Bir guardrail çağrısını ne zaman atlayabiliriz?

**İngilizce ve Türkçe mesajlarda seçici yönlendirme** · Token Guard araştırma raporu · 24 Aralık 2026

[English paper](PAPER.md) · [Toplu ölçümler](results/paper/) · [Deney günlüğü](RESEARCH.md) · [Python kütüphanesi](README.tr.md)

## Özet

Bir şirketin gelen mesajları sınıflandıran bir sistemi olduğunu düşünelim. Sistemin içini göremiyoruz. Elimizde yalnızca eski mesajlar ve sistemin bunlara verdiği yanıtlar var. Bu bilgiyle bazı mesajları daha ucuza sınıflandırabilir miyiz? Hangi mesajlarda kararı asıl sisteme bırakmalıyız?

Beş yerel sistemde bunu denedik. E5 tabanlı yönlendiricide küçük model, kararların **%73,22’sini** üstlendi. Üstlendiği kararlarda asıl sistemle **%99,08** oranında aynı yanıtı verdi. Ayrı bir CPU ölçümünde ortalama yönlendirme süresi **14,66 ms’den 3,75 ms’ye** düştü. Aynı yöntem basit bir sözcük kuralını **9,8 kat yavaşlattı**.

En önemli uyarı, müşteri kuralını değiştirdiğimizde geldi. E-postayı kapsamdan çıkarıp küçük modeli olduğu gibi bıraktık. Aynı 5.901 mesajda uyuşmazlık sayısı **44’ten 435’e** çıktı. İki dilde birden en az %20 otomatik karar ve %99,99 uyum hedefini karşılayan bir ayar bulamadık.

> **Bu sonuçları nerede kullanabiliriz?** Deney bir mesajın uygulamanın görev alanına girip girmediğini ölçüyor. Bir mesaj kapsam içinde olup yine de saldırı veya kişisel veri içerebilir. Yayımlanan Python paketi örnekleri karşılaştırıp `allow`, `deny` veya `review` döndürüyor. Aşağıdaki hızlandırıcılar araştırma prototipi. Süreler yalnızca yönlendirme aşamasına ait.

## 1. İlk sorumuz hızdı

Başlangıçta bir saldırıyı LLM’i çalıştırmadan, yalnızca token kimliklerine bakarak tanıyıp tanıyamayacağımızı merak ettik. Ortalama vektörün üzerine doğrusal bir sınıflandırıcı koyduğumuzda her tokenın skora katkısını önceden hesaplayabiliriz. Benzer bir fikirle TF-IDF sınıflandırıcısının ağırlıklarını tabloya yazdık. FP16 tablo, tokenizer hariç 30.534 bayt tuttu. 568 örnekte FP32 ile aynı kararları verdi.

Ancak 339 zor ve zararsız mesajın 77’sinde sınıflandırıcı tek bir tanıdık özellik bulamadı. [İki dedektörü karşılaştırdığımızda](counts.csv) tablo 295 saldırının 269’unu yakalarken 536 zararsız mesajın 221’inde alarm verdi. Horizon aynı panelde 239 saldırıyı yakaladı ve 26 yanlış alarm verdi. Sayısal hesabı ucuzlatabilmiştik. Yanlış alarm sorunu devam ediyordu.

### Müşteri örnek verdiğinde ne değişiyor?

Bir kargo asistanı gönderi takibi yapabilsin, adres değiştiremesin. “Kargomu takip et ve ofisime yönlendir” iki ayrı talep içeriyor. İlk bölümün izin verilen örneklere benzemesi tüm cümleyi kabul etmek için yetersiz.

[Sentetik kargo deneyinde](RESEARCH.md) E5’e izin verilen beş örnek verdik. 24 kapsam içi talebin 9’unu ve 56 yasak talebin 8’ini kabul etti. Açıklama ve olumsuz örnek ekleyince doğru kabul 9’da kaldı, yanlış kabul 3’e indi. Üçü de karma talepti. Her parçanın ayrı ayrı geçmesini isteyince yanlış kabuller sıfırlandı, doğru kabuller 4’e düştü.

Peki sonucu örnekleri seçişimiz mi belirliyordu? [20 farklı seçimde](results/paper/v86-matched.csv) Token Guard ve Semantic Router + E5’e aynı örnekleri verdik. Geliştirme kümesinde izin ve ret sayılarını eşleştirdik. Bir sistemin üstün sayılması için hem daha fazla doğru kabul hem daha az yanlış kabul gerekiyordu.

| Veri | Token Guard üstün | Semantic Router üstün | Sonuç belirsiz |
|---|---:|---:|---:|
| MASSIVE Türkçe | 5 | 3 | 12 |
| MASSIVE İngilizce | 1 | 9 | 10 |

Tek bir örnek seçimiyle genel üstünlük iddiasında bulunamayız. Buradan yeni bir soruya geçtik. Mevcut sistemi koruyup yalnızca bazı çağrıları atlayabilir miyiz?

## 2. Önce yalnızca incelemeye gidecek mesajları tahmin ettik

Bir mesajın vektörü üç ayrı kuralda kullanılabiliyor. Bir kuralın sonucunu önceden bilsek bile diğer ikisi vektöre ihtiyaç duyuyorsa pahalı hesaplama devam ediyor. [İlk denemede](results/paper/v98-means.csv) kütüphane doğrudan izin veya ret vererek kural hesaplarının %3,85’ini, ortak E5 hesaplarının yalnızca %1,93’ünü atladı. Seçim başına ortalama yanlış kabul 265,8’den 470,6’ya çıktı.

Sonraki deneylerde küçük modele tek bir yetki verdik. Tüm kuralların inceleme isteyeceğini öngörüyorsa mesajı doğrudan incelemeye gönderebiliyordu. Diğer durumlarda Semantic Router ve E5 normal şekilde çalıştı. Bunun için kuralların karar eşiğine göre en yüksek skor farkını ridge regresyonuyla tahmin ettik. Eşiği, geliştirme kümesinde hiçbir doğrudan kararı kaybetmeyecek şekilde seçtik.

11.448 mesajı 20 farklı örnek seçimiyle değerlendirdik. İngilizce CLINC’te bir, İngilizce ve Türkçe MASSIVE’de üçer kural vardı. Böylece 228.960 mesaj değerlendirmesi ve 466.880 kural kararı oluştu. Bir mesaj birden fazla kararı değiştirebilir.

| Yöntem | Atlanan veya erken biten tam çalışma | Kararı değişen mesaj | İncelemeye kayan doğru izin / ret |
|---|---:|---:|---:|
| 128 boyutlu statik vektör | 98.990 | 110 | 16 / 55 |
| Token sayımı | 126.006 | 93 | 7 / 39 |
| Token ve komşu çift sayımı | 127.677 | 77 | 9 / 39 |
| E5’in 9. katmanında erken çıkış | 134.709 | 90 | 13 / 44 |
| Sayım ve statik model aynı fikirdeyse | 85.900 | 14 | 1 / 6 |

[600 mesajlık CPU ölçümlerinde](results/paper/v100-cpu.csv) token ve çift sayımı süreyi 6,963’ten 3,215 ms’ye indirdi. İkinci modelin de onayını istediğimiz ayrı koşuda süre 7,227’den 4,757 ms’ye düştü. Dokuzuncu katmanda daha sık erken çıkabilsek de ilk dokuz katmanın maliyeti yüzünden ortalama süre 6,049 ms kaldı.

[Kural sayılarını 4/6/6’ya çıkardığımız](results/paper/v100-wide.csv), örnekleri ve kotaları da değiştirdiğimiz panelde iki modelin uzlaşmasıyla atlanan oran %37,52’den %10,44’e indi. Bu düşüşü tek başına kural sayısına bağlayamayız. İnceleme maliyetini ölçmedik. Uygulama incelemeyi otomatik onaya çevirirse bu deneyin varsayımı bozulur.

## 3. Sistemin içini hiç görmeden ilerleyebilir miyiz?

Bu kez yalnızca geçmiş mesajlar ve ikili kararlar var. Asıl sisteme **öğretmen**, onu taklit eden küçük modele **öğrenci** diyoruz. Her öğretmen için ayrı öğrenci eğitiyoruz. Bu kez öğrenci doğrudan karar da verebiliyor.

```mermaid
flowchart LR
    A[Mesaj] --> B[Öğrenci skoru]
    B -->|Yüksek| C[Kapsam içinde önerisi]
    B -->|Düşük| D[Kapsam dışında önerisi]
    B -->|İki eşik arasında| E[Asıl sisteme sor]
    C --> F[Uygulamanın kararı]
    D --> F
    E --> F
```

Ölçümlerde uygulama iki öneriyi de doğrudan kabul etti. Gerçek bir müşteride ilk adım olarak gölge çalışmayı öneriyoruz. Öğrenci önerisini kaydeder, asıl sistem her mesajı değerlendirir. Bu aşamada hız kazancı beklenmez.

### Veri ve deney düzeni

[MASSIVE](https://arxiv.org/abs/2204.08582) veri kümesinde takvim, alarm, liste ve e-posta senaryolarını kapsam içinde saydık. Böylece öğretmenle uyumu ve veri kümesinin doğru cevabını ayrı ayrı ölçebildik. NFKC, harf büyüklüğü ve boşluk normalizasyonundan sonra yinelenen metinleri test, geliştirme, eğitim önceliğiyle ayıkladık. Aynı kaynak isteğin çevirilerini bölümler arasında ayırmadık.

| Bölüm | Metin | Kaynak istek | Kullanım |
|---|---:|---:|---|
| Geliştirme, kimliği 3’e bölünenler | 7.672 | 645 | Öğretmenleri kurmak |
| Eğitim havuzu | 100.000 | 11.514 | Öğrenciyi eğitmek ve eşik seçmek |
| Resmî test | 2.965 İngilizce + 2.936 Türkçe | 2.974 | Sonuçları ölçmek |

12 dildeki havuzda İngilizce ve Türkçeye öncelik verdik. Her bütçenin yaklaşık beşte birini eşik seçimine ayırdık. Kaynak kimliğiyle seçim numarasının toplamı 5’e tam bölünüyorsa örneği kalibrasyona aldık. 0, 1 ve 2 numaralı seçimlerde aynı testi kullandık. **17.703 değerlendirmede 5.901 farklı metin var.** Çeviriler arasında da bağımlılık var.

### Beş öğretmen, üç öğrenci

- **E5** 12 katmandan sonra en yakın niyet merkezini buluyor. **E5-3** ilk üç katmanın çıktısını lojistik sınıflandırıcıya veriyor.
- **SmolLM2-135M** son tokenın temsilini lojistik sınıflandırıcıya veriyor. Bu deneyde metin üretmiyor.
- **Kural motoru** çok dilli sözcük köklerini arıyor. **Hibrit** bu motor, E5-3 ve SmolLM2 arasında çoğunluk oyu kullanıyor. İlk iki yanıt aynıysa üçüncüye sormuyor.

İlk öğrenci tokenları ve sıralı komşu çiftleri sayıyor. İkincisi 128 boyutlu INT8 token vektörlerini ölçekleyip topluyor. Her ikisinde de vektörü birim uzunluğa getirip lojistik regresyon eğittik. Üçüncü yöntem iki modelin karar skorlarının ortalamasını alıyor. Skorlar olasılık olarak yorumlanamaz. [İngilizce sürüm](PAPER.md) özelliklerin hesaplanışını ve model ayarlarını ayrıntılandırıyor.

İzin ve ret için ayrı eşikler seçtik. İki dili birlikte değerlendirerek en az 30 örnek içeren ve öğretmenle gözlenen uyuşmazlığı en fazla %1 olan en geniş skor aralığını aldık. Eşit puanları bölmedik. Koşul sağlanmazsa o yönde karar vermedik. 100 örneklik bütçede kalibrasyon kümesi zaten çok küçüktü. Bu kural çok daha sıkı olan %99,99 test hedefini garanti etmiyor.

## 4. Ne kazandık, hangi kararlar değişti?

**Kapsama oranı** öğrencinin üstlendiği kararların tüm mesajlara oranı. **Uyum** yalnızca üstlenilen kararlarda öğretmenle eşleşme oranı. **Görev doğruluğu** ise tüm mesajlarda MASSIVE senaryosuna göre doğru yanıtların oranı.

### 100.000 örnekle iki skorun ortalaması

| Öğretmen | Kapsama | Uyum | Öğretmene göre ek izin / ret | Görev doğruluğu, önce → sonra |
|---|---:|---:|---:|---:|
| E5 | %73,22 | %99,08 | 27 / 92 | %93,26 → %93,67 |
| E5-3 | %70,51 | %99,05 | 29 / 89 | %90,26 → %90,79 |
| SmolLM2 | %17,19 | %98,59 | 7 / 36 | %81,82 → %82,06 |
| Kural motoru | %99,46 | %99,34 | 14 / 103 | %89,98 → %89,99 |
| Hibrit | %84,01 | %99,21 | 25 / 92 | %91,63 → %91,93 |

E5 örneğinde öğrenci 17.703 kararın 12.963’ünü verdi. Bunların 119’u öğretmenden farklıydı. Öğrenciye bıraktığımız bölümde uyum %99,08, asıl sisteme dönenleri de sayarsak %99,33. Öğretmen de hata yapabildiği için farklı bir karar bazen görev doğruluğunu artırabiliyor. Küçük artışların başka müşterilere taşınacağını bilmiyoruz.

### Daha fazla veri ve farklı özellikler

| E5 öğrencisi | Örnek | Kapsama | Uyum |
|---|---:|---:|---:|
| Birleşik, EN/TR | 100 | %0 | Tanımsız |
| Birleşik, EN/TR | 1.000 | %57,93 | %97,64 |
| Birleşik, EN/TR | 10.000 | %72,54 | %98,69 |
| Birleşik, 12 dil | 10.000 | %58,32 | %98,86 |
| Birleşik, 12 dil | 100.000 | %73,22 | %99,08 |
| Token ve çiftler, 12 dil | 100.000 | %76,05 | %99,00 |
| Statik vektör, 12 dil | 100.000 | %31,01 | %99,64 |

[Aynı birleşik model](results/paper/routes.csv) 100.000 örnekte İngilizce mesajların %78,21’ini %99,28 uyumla, Türkçe mesajların %68,19’unu %98,85 uyumla üstlendi. Türkçede hem daha az karar alabildik hem de aldığımız kararlarda daha sık ayrıştık.

### Gerçek CPU süresi

Apple M5 üzerinde her sistem için aynı 120 İngilizce ve 120 Türkçe mesajı iki yoldan geçirdik. Isınmış modeller, tek mesaj, iki Torch iş parçacığı, FP32, rastgele sıra, ilk seçim ve 100.000 örnek kullandık. Tokenizasyon, öğrenci ve gerektiğinde asıl sisteme dönüş süreye dahil. Ağ, kurulum, eğitim ve sonraki işlemler hariç. p95, isteklerin yaklaşık %95’inin altında kaldığı süreyi gösteriyor.

| Sistem | Ortalama ms | p95 ms | Atlanan / 240 | Değişen / 240 |
|---|---:|---:|---:|---:|
| E5 | 14,66 → 3,75 | 31,45 → 20,36 | 177 | 3 |
| E5-3 | 6,42 → 2,23 | 10,82 → 9,84 | 177 | 3 |
| SmolLM2 | 63,91 → 54,29 | 137,99 → 146,60 | 42 | 1 |
| Kural motoru | 0,00456 → 0,04477 | 0,00833 → 0,07203 | 239 | 4 |
| Hibrit | 11,29 → 5,04 | 51,80 → 32,84 | 198 | 4 |

Kural motoru öğrenci çalışmadan önce zaten çok ucuzdu. SmolLM2’de ortalama iyileşirken yavaş istekler daha uzun sürdü. [CPU tablosunda](results/paper/times.csv) öğretmenin MPS FP16 ve CPU FP32 karar farklarını da kaydettik. E5-3’te beş, hibritte iki fark vardı. Süre karşılaştırmasında iki yol da CPU referansını kullandı. Asıl modeller bellekte kalıyor. Statik tablo ve ölçekler 13,33 MiB ekliyor. Tepe RAM kullanımını ölçmedik.

## 5. Sonucu zorladığımızda ne oldu?

**Daha sıkı eşikler.** Her dilde ve yönde en yüksek yanlış kalibrasyon skorunun üzerinde en az 100 örnek istedik. [İlk seçimde birleşik E5 öğrencisi](results/paper/strict.csv) 2.384 otomatik kararın 7’sinde öğretmenden ayrıldı. Altısı Türkçeydi. Kalibrasyonda sıfır hata, testte sıfır hata getirmedi.

**Eğitim örneklerine bağımlılık.** [80 koşuda](results/paper/stability.csv) beş öğretmen, iki bütçe ve sekiz yeni seçim kullandık. Kaynak istekleri rastgele beş gruba böldük. Her seferinde bir grubu çıkararak token öğrencisini yeniden eğittik. Beş öğrenci aynı yönde karar verirse en düşük güveni temsil eden skoru kullandık. İki yöntemde de sıkı eşik uyguladık. 100.000 örnekle her öğretmen için 47.208 tekrarlı değerlendirmede tutarlı bir iyileşme görmedik.

| Öğretmen | Tek model, karar / fark | Beş model, karar / fark |
|---|---:|---:|
| E5 | 15.656 / 48 | 15.934 / 48 |
| E5-3 | 19.178 / 23 | 19.029 / 22 |
| Hibrit | 22.604 / 62 | 22.694 / 63 |

Sekiz E5 koşusunda tek model koşu başına 1.304–2.368, beşli yöntem 1.289–2.301 karar üstlendi. Tam bütçede eşik seçimi için kullanılan gruplar beş seçimde bir tekrarlanıyor. Bu aralıklar örnek seçimine ve yeniden eğitime duyarlılığı gösteriyor. Koşular birbirinden bağımsız değil.

**Kural değişikliği.** Dün “E-postalarımı listele” kapsam içindeydi. Bugün müşteri e-posta desteğini kapattı. Öğretmen yeni kuralı biliyor. Eski öğrenci kendinden emin olduğunda öğretmene hiç sormuyor. [Bu değişikliği uyguladığımızda](results/paper/drift.csv) öğretmenin değiştirdiği 521 kararın 397’sinde eski onay korundu. Toplam uyuşmazlık 44’ten 435’e çıktı. Bu nedenle öğrenciyi belirli bir kural ve model sürümüne bağlamak gerekiyor.

**Mesaj kaynağı değişikliği.** Örtüşen metinleri ayıkladıktan sonra 5.458 İngilizce [CLINC](https://arxiv.org/abs/1909.02027) mesajında otomatik verilen 2.750 kararın 129’u E5’ten farklıydı. 128 boyutlu statik uzayda en yakın İngilizce eğitim örneğine kosinüs benzerliği için kalibrasyon medyanını (0,7914) eşik alınca [280 otomatik kararda iki fark](results/paper/novelty.csv) kaldı. Otomatik kararların yaklaşık %90’ından vazgeçtik. Ek arama süresini ölçmedik.

## 6. Ne öneriyoruz?

[Seçici sınıflandırma](https://arxiv.org/abs/1705.08500) hangi örnekleri üstleneceğimizi, [bilgi damıtma](https://arxiv.org/abs/1503.02531) başka bir modelden öğrenmeyi, [DeeBERT](https://arxiv.org/abs/2004.12993) ağ içinde erken çıkmayı anlamak için yararlı. Burada araştırdığımız mesele, müşteri sisteminin yalnızca son kararını görebildiğimizde ne kadar işten tasarruf edebildiğimiz.

**İlk uygulamada karar yetkisi müşteride kalmalı.** Önerileri mevcut sistemle yan yana kaydedip ek izinleri ve ek retleri her dil ve sürüm için ayrı ölçmek gerekir. Kural veya model değişince eski öğrenciyi devreden çıkarmalıyız. Zorunlu güvenlik kontrolleri bağımsız çalışmalı.

Aynı benchmarkları araştırma boyunca tekrar kullandık. Canlı müşteri trafiği, eşzamanlı yük veya ticari API denemedik. 5.901 bağımsız örnekte hiç hata görmeseydik bile binom varsayımıyla tek taraflı %95 üst hata sınırı yaklaşık %0,051 olurdu. Bizim otomatik karar kümelerimiz daha küçük ve birbirine bağımlı. Bir sonraki anlamlı sınama, dondurulmuş bir kuralı daha sonra toplanmış yeni mesajlarda inceleme ve geri dönüş maliyetleriyle birlikte ölçmek.

## 7. Sonuçları kontrol etmek

Depo kökünde Python 3.10 veya üzeriyle `python3 check.py` çalıştırın. [Veri sözlüğü](results/README.md) tabloları açıklıyor. Kontroller toplu sayaçları ve hesapları doğruluyor. Model çıkarımlarını ve donanım ölçümlerini yeniden üretmiyor. Özel ağırlıklar, mesaj metinleri ve istek bazındaki kayıtlar yayına dahil edilmedi.
