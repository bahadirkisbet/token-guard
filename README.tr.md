# Token Guard

[English](README.md) · [Araştırma günlüğü](RESEARCH.md) · [Deney tabloları](results/README.md) · [Ticari kullanım](COMMERCIAL.md)

Bir mesajı LLM'e göndermeden önce kendi örneklerinle karşılaştır. Kütüphane Python 3.10 ve üzeriyle çevrimdışı çalışır. API anahtarı, model indirme veya ek çalışma zamanı bağımlılığı gerektirmez.

**Deneyseldir.** Metin benzerliği tek başına kullanıcı yetkisini veya niyetini belirleyemez. Araştırmadaki eğitilmiş saldırı dedektörü bu pakette bulunmuyor.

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

## Nereden başladık?

İlk soru, dil modelini çalıştırmadan token kimlikleriyle saldırı tespiti yapıp yapamayacağımızdı. 30.534 baytlık bir katsayı tablosu oluşturduk. Küçük tablo 295 saldırının 269'unu yakalarken 536 zararsız isteğin 221'ini de işaretledi. Horizon karşılaştırmasında modellerin farklı hatalar yaptığını gördük. İkisini birleştirmek de yanlış alarm sorununu çözmedi.

Sonra soruyu daralttık. Bir mağaza kargo takibine izin verirken adres değişikliğini ayrı bir akışa yönlendirmek istese, bunu yalnızca örneklerle tanımlayabilir mi? Bu paket o soruyu kendi verinde sınamanı sağlıyor.

[Yayımlanan kütüphanenin geliştirme denemesinde](results/library.csv) 200 isteğin 168'i incelemeye gitti. 60 izinli isteğin sekizi ve 140 yasak isteğin ikisi kabul edildi. Aynı örnekleri eşik belirlerken de kullandık. Yeni müşteri trafiğinde performans değişebilir.

[Deneylerin ayrıntıları ve başarısız hipotezler](RESEARCH.md) · [Lisans](LICENSE) · [Ticari lisans talebi](COMMERCIAL.md)
