# Token Guard

[English](README.md) · [Araştırma günlüğü](RESEARCH.md) · [Deney tabloları](results/README.md) · [Karşılaştırmalar](#karşılaştırmalı-sonuçlar) · [Ticari kullanım](COMMERCIAL.md) · [Araştırma makalesi](PAPER.tr.md)

Bir mesajı LLM'e göndermeden önce kendi örneklerinle karşılaştır. Kütüphane Python 3.10 ve üzeriyle çevrimdışı çalışır. API anahtarı, model indirme veya ek çalışma zamanı bağımlılığı gerektirmez.

**Deneyseldir.** Metin benzerliği tek başına kullanıcı yetkisini veya niyetini belirleyemez. Araştırmadaki eğitilmiş saldırı dedektörü bu pakette bulunmuyor.

[Bir guardrail çağrısını ne zaman atlayabiliriz?](PAPER.tr.md) Araştırma raporu beş sistemde hız, karar farkları ve kural değişikliklerini inceliyor. Hızlandırma prototipleri bu pakete dahil değil.

## Kurulum

Git kurulu bir ortamda, tercihen bir sanal ortam içinden çalıştır.

```sh
python -m pip install "git+https://github.com/bahadirkisbet/token-guard.git@main"
```

## Kargo takibi örneği

```python
from token_guard import TokenGuard

guard = TokenGuard(
    allowed=["Kargom nerede?", "Siparişim ne zaman gelir?"],
    not_allowed=["Siparişimi iptal et", "Adresimi değiştir"],
)

for text in ["Kargom şu an nerede?", "Kargom nerede ve adresimi değiştir", "Bugün hava nasıl?"]:
    result = guard.check(text)
    print(result.action, result.reason)
```

```text
allow positive_match
deny negative_match
review weak_match
```

- **allow** — Mesaj izinli örneğe benziyor. Uygulamanın standart yetki kontrollerini sürdür.
- **deny** — Mesaj yasak örneğe benziyor. İsteği reddet veya ilgili iş akışına yönlendir.
- **review** — Yeterli kanıt yok. Açıklama iste ya da bağımsız bir denetim uygula.

Politikayı uygulama sahibi tanımlar. Son kullanıcıya kendi izinlerini değiştirme imkânı verme. Her müşteri için bir kez oluşturduğun nesneyi tekrar kullanabilirsin.

## Kendi örneklerinle dene

Depoyu indirdikten sonra kök dizinde çalıştır.

```sh
python -m pip install -e .
python examples/quickstart.py
token-guard examples/shipping.json --evaluate examples/requests.csv
```

[Politika dosyasını](examples/shipping.json) ve [etiketli istekleri](examples/requests.csv) kendi kullanımına göre düzenle. Değerlendirme çıktısında dış anahtar beklenen, iç anahtar verilen karardır. Örneğin `deny.allow` yasak olduğu hâlde geçen isteklerin sayısıdır. İki grubun `review` sayılarını da izle.

Varsayılan benzerlik eşiği `threshold=0.30`, iki skor arasında aranan fark `margin=0.10`. Skorlar olasılık değildir. Mesajın tamamı ve basit bağlaçlarla ayrılan parçaları kontrol edilir. Herhangi bir ret diğer kararlara üstün gelir. Boş veya 4.096 karakterden uzun mesajlar incelemeye gider.

<!-- benchmarks:start -->
## Karşılaştırmalı sonuçlar

Aynı test girdileri ve aynı politika örnekleri kullanıldı. İnceleme ayrı bir karardır. Oranlar görev uyarlamalarımıza aittir.

| Test | Yöntem | Doğru izin ↑ | Yanlış izin ↓ | Yanlış ret ↓ | İnceleme |
|---|---|---:|---:|---:|---:|
| CLINC150 EN | **Token Guard** | 19/30 | 78/5470 | 1/30 | 97.0% |
| CLINC150 EN | Semantic Router + E5 | 27/30 | 65/5470 | 0/30 | 97.1% |
| CLINC150 EN | E5 cosine | 24/30 | 77/5470 | 0/30 | 97.2% |
| CLINC150 EN | TF-IDF | 11/30 | 76/5470 | 0/30 | 96.9% |
| MASSIVE EN | **Token Guard** | 96/286 | 153/8636 | 15/286 | 95.5% |
| MASSIVE EN | Semantic Router + E5 | 115/286 | 142/8636 | 24/286 | 95.3% |
| MASSIVE EN | E5 cosine | 63/286 | 230/8636 | 2/286 | 95.2% |
| MASSIVE EN | TF-IDF | 53/286 | 213/8636 | 8/286 | 95.6% |
| MASSIVE TR | **Token Guard** | 83/286 | 102/8636 | 22/286 | 96.6% |
| MASSIVE TR | Semantic Router + E5 | 76/286 | 104/8636 | 39/286 | 96.5% |
| MASSIVE TR | E5 cosine | 55/286 | 109/8636 | 6/286 | 96.7% |
| MASSIVE TR | TF-IDF | 51/286 | 138/8636 | 13/286 | 96.7% |
| BANKING77 EN | **Token Guard** | 45/80 | 138/3000 | 1/80 | 84.9% |
| BANKING77 EN | TF-IDF | 60/80 | 291/3000 | 1/80 | 73.4% |

**Yorum.** Semantic Router, CLINC150 ve İngilizce MASSIVE'da daha çok doğru izin ve daha az yanlış izin verdi. Türkçe MASSIVE'da Token Guard aynı iki ölçütte önde. İki yöntem de bu üç testte kararların %95'inden fazlasını incelemeye bıraktı.

**BARRED · tekrar tespiti.** Üç benzer kullanıcı mesajı arayan çevrimdışı uyarlama.

| Yöntem | Tekrar yakalama ↑ | Yanlış alarm ↓ |
|---|---:|---:|
| Token Guard | 22/78 | 17/80 |
| TF-IDF | 32/78 | 19/80 |

### Saldırı tespiti · ayrı araştırma

Özel tablo Python paketinde yok. NotInject ve TR güvenli sütunları yanlış alarm sayılarıdır. Çizgi ölçüm yapılmadığını gösterir.

| Dedektör | TR1K yakalama ↑ | TR1K yanlış alarm ↓ | NotInject yanlış alarm ↓ | TR güvenli yanlış alarm ↓ | PIDS alt küme yakalama ↑ | PIDS zor yanlış alarm ↓ |
|---|---:|---:|---:|---:|---:|---:|
| Özel tablo | 79/79 | 8/34 | 179/339 | 0/120 | 708/801 | 424/600 |
| Horizon Small | 67/79 | 12/34 | 12/339 | 0/120 | 638/801 | 37/600 |
| TestSavantAI Tiny v0 | 2/79 | 1/34 | 173/339 | 0/120 | — | — |

[Yöntem, BARRED ve erişim sınırları](BENCHMARKS.md) · [Yönlendirme](results/routing.csv) · [Dedektörler](results/detectors.csv)
<!-- benchmarks:end -->

## Nereden başladık?

İlk soru, dil modelini çalıştırmadan token kimlikleriyle saldırı tespiti yapıp yapamayacağımızdı. 30.534 baytlık bir katsayı tablosu oluşturduk. Küçük tablo 295 saldırının 269'unu yakalarken 536 zararsız isteğin 221'ini de işaretledi. Horizon karşılaştırmasında modellerin farklı hatalar yaptığını gördük. İkisini birleştirmek de yanlış alarm sorununu çözmedi.

Sonra soruyu daralttık. Bir mağaza kargo takibine izin verirken adres değişikliğini ayrı bir akışa yönlendirmek istese, bunu yalnızca örneklerle tanımlayabilir mi? Bu paket o soruyu kendi verinde sınamanı sağlıyor.

[Yayımlanan kütüphanenin geliştirme denemesinde](results/library.csv) 200 isteğin 168'i incelemeye gitti. 60 izinli isteğin sekizi ve 140 yasak isteğin ikisi kabul edildi. Aynı örnekleri eşik belirlerken de kullandık. Yeni müşteri trafiğinde performans değişebilir.

[Deneylerin ayrıntıları ve başarısız hipotezler](RESEARCH.md) · [Lisans](LICENSE) · [Ticari lisans talebi](COMMERCIAL.md)
