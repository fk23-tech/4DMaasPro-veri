# 4D Maaş Pro – resmî veriler

4D Maaş Pro uygulamasının indirdiği herkese açık veriler: asgari ücret, gelir vergisi dilimleri, engellilik indirimi ve dinî bayram tarihleri. Kişisel bilgi içermez.

Her gün Çalışma ve Sosyal Güvenlik Bakanlığı, Gelir İdaresi Başkanlığı ve Diyanet İşleri Başkanlığı sayfaları kontrol edilir; değişiklik varsa `asgari-ucret.json` güncellenir. Veri okunamazsa ya da tutarlar birbirini doğrulamıyorsa son bilinen veriler korunur.

## JSON alanları

- `asgariUcretler`: yıla göre aylık brüt ve net asgari ücret
- `vergiDilimleri`: yıla göre resmî tarifenin dört dilim sınırı (%15, %20, %27, %35; üstü %40)
- `vergiDilimleriBeklenen`: resmî tarife yayımlanana kadar kullanılan beklenen sınırlar
- `yil`, `gecerlilikBaslangic`, `asgariBrut`, `asgariNet`, `kaynak`: içinde bulunulan yılın asgari ücreti

- `engellilikIndirimi`: yıla göre aylık tutarlar (1., 2., 3. derece; [GİB](https://www.gib.gov.tr))

`diniBayramlar`: Ramazan ve Kurban bayramlarının ilk günleri ([Diyanet dinî günler listesi](https://vakithesaplama.diyanet.gov.tr/dinigunler.php?yil=2026)). Tarihi sabit tatiller uygulamanın içindedir.

Kaynak: [Çalışma ve Sosyal Güvenlik Bakanlığı](https://www.csgb.gov.tr/tr/poco-pages/asgari-ucret/)
