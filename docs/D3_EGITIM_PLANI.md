# D3 · Veri_v7 ile Ultralytics eğitim planı

**19 Aralık 2026 · CMSE 473 · Grup 16 · D3.1 veri kabulü ve aktarım paketi hazır**

> **Son durum** — Grup 16 tüm maskelerin kontrol edilip kabul edildiğini
> ve iki gece sahnesinin farklı olduğunu teyit etti. Tam özel sürüm
> `v7-g16-20261219` ve onun 2.705 çiftlik train/val alt kümesi ayrı
> D3 denetiminden geçti. M1 değişmedi. Önceki ADAY sürümü yerine
> `LukkoTumbo_D3_RTX4050.zip` içindeki `docs/EGITIM.md` geçerli.
> Sırada ASUS ortamı, CUDA kontrolü ve izin verildiğinde pilot var.

**Öneri** — Eğitimi ve mümkünse gösterimi RTX 4050’li ASUS’ta yapalım.
Intel bilgisayar özgün kayıtları, bağımsız testi ve D2 arayüz geliştirmesini
üstlensin. Henüz yol modeli eğitilmedi. Taşınacak bir koşu veya devam
noktası yok. [Sohbet özeti](RTX4050_DEVIR.md) ve
[ASUS ajanı için talimatlar](RTX4050_AJAN.md) bu planı tamamlıyor.

| Aşama | Makine | Çıkış koşulu |
|---|---|---|
| D3.1 · Veri ve ortam | Intel ve ASUS, paralel | Kaynak kanıtları uzlaştırılmış, onaylı sürüm doğrulanmış, ASUS’ta CUDA ve ağırlık kontrolü geçmiş |
| D3.2 · Pilot | ASUS | Çalıştırma izniyle 3 epoch, süre, bellek ve etiket kontrolü |
| D3.3 · Ana eğitim | ASUS | Pilota göre belirlenen bütçeyle yeni bir koşu ve doğrulama raporu |
| D3.4 · Seçim ve test | ASUS, test ayrı | Model ve eşik sabitlendikten sonra tek bağımsız ölçüm |
| D4–D6 · Demo | Intel’de geliştirme, seçilen cihazda ölçüm | Fotoğraf, mümkünse MP4, kayıt ve prova |

Bu plan eğitim, indirme, ücretli işlem veya veri gönderme izni vermez.

## Hedef ve sabit veri sürümü

[Ultralytics YOLO26n-seg](https://docs.ultralytics.com/tasks/segment/) ile
iki sınıflı örnek segmentasyonu için ince ayar planlıyoruz. Rapor v0.4’teki
Şekil 43 Colab akışını gösteriyor. Yerel koşu gerçekleşirse şekli, metni,
REQ-030/031 ile izlenebilirliği ve sunumdaki ortam bilgisini gerçek koşuya
göre gözden geçir. Colab yalnızca izinli yedek seçenek. Sınıflar
`0 pothole` ve `1 speed_bump` olarak kalır. Aynı ağırlıklar önce tek
bir fotoğrafta, ardından videodan çözülen karelerde denenir.

| Bölüm | Görüntü | Çukur içeren | Kasis içeren | İkisi | Negatif | Çukur maskesi | Kasis maskesi |
|---|---:|---:|---:|---:|---:|---:|---:|
| Eğitim | 2.227 | 537 | 1.412 | 17 | 295 | 1.591 | 1.533 |
| Doğrulama | 478 | 115 | 160 | 3 | 206 | 408 | 164 |
| Test | 476 | 115 | 301 | 3 | 63 | 463 | 339 |
| Toplam | 3.181 | 767 | 1.873 | 23 | 564 | 2.462 | 2.036 |

İki sınıfın olduğu kareler her iki görüntü sayısına da dahildir.
Eğitimde kasis içeren kare sayısı daha yüksek. Çukur ve kasis maskesi
sayıları birbirine yakın. İlk koşuda sınıf ağırlıkları veya ek örnekleme
kullanmayalım. Küçük ve çoklu çukurlardaki kaçırmaları ayrıca inceleyelim.

Özel envanterin SHA-256 değeri
`1bb2bbe26c5bd45de0994ce0a98a79bfe3765bd55f2aa2a152d1618ed52c6db6`.
D1’de seçilen 736 grup, bölüm atamaları ve kapsam korunur. Kaynakların
indirilirken taşıdığı test etiketleriyle proje bölümleri farklıdır.
Yalnızca projenin kendi ayrımına göre ölçüm raporlanır.

## 1. Eğitim öncesi doğrulama

**Kontrol edilenler.** Özel kaynak kopyasında 3.181 JPG/TXT çifti,
4.498 çokgen ve 736 grup tekrar denetlendi. Dosya özetleri ve sınıf
sayıları tutarlı. Birebir aynı RGB görüntüsü ve bölümler arasında ortak
grup bulunmadı. 59 kaydın iki eşleşen kaynağı var. Bu nedenle 3.240
kaynak eşleşmesi 3.181 ayrı görüntüyü temsil ediyor.

| Kanıt | Eğitim | Doğrulama | Test | Toplam |
|---|---:|---:|---:|---:|
| Ayrı maske kararı bulunan pozitif | 41 | 15 | 15 | 71 |
| Kaynakta negatif olarak teyit edilmiş | 295 | 206 | 63 | 564 |
| Ayrı kabul kaydı eşleşmeyen pozitif | 1.891 | 257 | 398 | 2.546 |

**İlk taslaktaki kabul adımları · geçmiş kayıt**

1. REQ-024 kapsamında mevcut insan incelemelerini dosya kimlikleriyle
   eşleştir. Kaynakta çizim bulunması, eski bir düzeltme işareti ve kalite
   kararı farklı kanıtlardır. Kalan 2.546 pozitif karede 4.257 çokgen
   bulunuyor. Önce ekipteki mevcut inceleme kayıtlarını kullan, yalnızca
   eksik kararları tamamla. İnceleyen ve tarihi uydurma. D1’deki 3.181
   kaydın tamamında `training_approval=False` korunuyor.
2. OpenCV 4.12 dHash taramasındaki tek bölümler arası adayın uzaklığı 4.
   Görüntülerde dar, ıslak bir sokak ve geniş, ışıklı bir kavşak var.
   Öneri ikisini de tutmak. Önceki toplu saklama kararını çift bazında
   teyit et. [Doğrulayıcı](../scripts/validate_dataset.py) şu anda her
   eşleşmeyi engelliyor. İnsan kararı varsa yalnızca iki dosya özeti ve
   karar kaydıyla sınırlı çözüm ekle. Yeni eşleşmeleri ve değişen dosyaları
   engelleyen testleri çalıştır. Genel eşiği değiştirme.
3. Özgün v7’yi koru. Yeni özel sürümde `manifest.json` için inceleyen,
   zaman, kaynak, grup, kayıt, bölüm, negatif durumu ve kabul edilen
   çokgenleri kaydet. [Yayımlama biçiminde](../scripts/publish_reviewed.py)
   koordinatlar sekiz ondalık. Bellekteki denemede 2.603 etikette metin,
   2.428 etikette en az bir sayısal değer değişti. Geometri kontrolünden
   4.498 çokgen geçti. Yeni dosya özetlerini, kimlik eşlemesini, eksik
   görüntüleri ve sınıf sayılarını yayımlama sonrasında tekrar denetle.
4. Proje doğrulayıcısı üç bölümü de istiyor. Onaylı tam sürümü kaynak
   bilgisayardaki bağımsız proje ortamında doğrula. Kaynak video kimlikleri
   biliniyorsa tek bölüme ait olduklarını denetle. Geçen raporu, tam
   manifest özetini ve onaylı train/val dosyalarının özet listesini sakla.
   ASUS’a yalnızca bu raporun test kimlikleri içermeyen özeti ve **onaylı**
   train/val kopyası geçsin. D3 giriş noktası dosya listesini ve özetleri
   bu sürümle karşılaştırsın. Kapsam değişirse yeniden say ve doğrula.

İlk aday ZIP yalnızca geçiş ve bütünlük kontrolü içindi. Son paket
onaylı kopyayı ve ayrı D3 doğrulayıcısını içerir. Özgünler, test
dosyaları ve tam inceleme kayıtları Intel’de kalır.
Git’e özel veri, kullanıcı yolu veya yeni ağırlık ekleme.

## 2. Ortam ve pilot koşu

Intel Core i7-1165G7 ve Iris Xe bulunan makinede NVIDIA GPU görünmüyor.
İkinci cihazın ekran görüntüsünde Ryzen 7 7735HS, 16 GB RAM ve RTX 4050
Laptop GPU görülüyor. Ayrılmış bellek 5.921 MB. Paylaşılan 7.805 MB’ı
GPU bütçesine katma. [Ekim ayındaki M1 denemesi](development-history/M1_STATUS.md)
benzer donanımla COCO8 üzerinde yapılmış. Süreyi buradan tahmin etme.

1. ASUS’ta priz bağlantısı, soğutma, uyku ayarları, boş disk ve GPU belleğini
   kontrol et. [Kurulum yönergesini](../.isolation/portable/README.md)
   ve [ajan kontrollerini](RTX4050_AJAN.md) izle. Hedef sürümler depoya
   sabitlenmiş Python 3.11.17, [PyTorch 2.7.1+cu126 ve torchvision
   0.22.1+cu126](https://pytorch.org/get-started/previous-versions/)
   ile Ultralytics 8.4.158. CUDA matris işlemi başarısızsa sorunu kaydet,
   CPU’ya otomatik geçme. Önceden sürücü değiştirme.
2. [Model envanterindeki](../configs/model_assets.json) yerel
   `models/yolo26n-seg.pt` dosyasını ASUS’ta da doğrula. Bu genel amaçlı
   başlangıç ağırlığıdır. [M1 betiğini](../scripts/train.py) koru. Ayrı
   D3 giriş noktası, onaylı kopya ve yeni koşu dizini kullansın. Windows’ta
   ana çağrıyı `if __name__ == "__main__":` korumasına al. Yeni YAML içinde
   veri kökünü ASUS’ta çöz. `train: images/train`, `val: images/val` ve
   iki sınıfı belirt. Test yolu ekleme. Değerlendirmede `split=val` açık
   olsun. Mevcut değerlendirme betiği üç bölüm ister ve varsayılan olarak
   testi seçer. İki bölümlü D3 kopyasında o betiği çağırma.
3. Çalıştırma izniyle yeni bir dizinde 3 epoch dene. Başlangıçta
   `device=0`, `imgsz=640`, `batch=4`, `workers=0`, `cache=False`,
   `close_mosaic=0` kullan. AMP’yi dene ve gerçekten etkin olup olmadığını
   kaydet. Çevrimdışı kontrol ek dosya isterse otomatik indirme yapma.
   Gerekirse AMP kapalı, daha küçük batch ile yeni pilot yap.
4. Eğitim ve doğrulama sırasında tepe VRAM’i, süreleri, 2.227/478
   sayımlarını, atlanan etiketleri, boş negatifleri, sınıfları, çizilmiş
   maskeleri ve sonlu kayıpları kontrol et. Bellek yetmezse batch’i önce
   2’ye, gerekirse 1’e düşür. Pilotun amacı işleyişi ve maliyeti ölçmek.
5. İkinci ve üçüncü epoch’un doğrulama dahil ortalama süresi t olsun.
   Hazırlık, son değerlendirme, aktarım ve prova için süre ayırdıktan sonra
   kalan eğitim süresini t’ye böl. Aşağı yuvarlayıp 40 ile sınırla. Çok
   kısa bir koşu kalıyorsa ana eğitimi otomatik başlatma. 19 Aralık öğlen
   hâlâ engel varsa paralelde yedek demoyu prova et.

## 3. Ana koşu için öneri

Ayarlar başlangıç önerisidir. Pilot sorunsuzsa doğrulanmış aynı ön eğitim
ağırlığından temiz bir koşu başlat. Pilotun son ağırlığıyla birleştirme.

| Ayar | Öneri | Gerekçe |
|---|---|---|
| Görev ve boyut | `segment`, 640 × 640 | Kaynak boyutu ve raporla uyum |
| Epoch / patience | En fazla 40 / 8 | Doğrulama ilerlemesi durursa süreyi koru |
| GPU, batch, workers | `device=0`, 4 / 0 | Pilotun doğruladığı batch’i kullan, 6 GB sınıfındaki GPU’da bellek payı bırak |
| Optimizasyon | `optimizer=auto`, `amp=True` | GPU uyumluluğunu pilotta doğrula ve seçilen ayarları kaydet |
| Tekrarlanabilirlik | `seed=42`, `deterministic=True` | Veri bölümünü ve çalışma ayarlarını sabit tut |
| Artırma | `mosaic=0.25`, `close_mosaic=5`, `flipud=0`, `fliplr=0.5`, `mixup=0` | Yol yönünü koru, küçük nesnelerde aşırı küçülmeyi kontrol et |
| Kayıt | `cache=False`, `save=True`, `save_period=5` | Ara sonuçları koru ve bellek kullanımını sınırlı tut |

Kısa koşuda son beş epoch ayarını toplam epoch’tan küçük olacak şekilde
yeniden belirle. ASUS kullanılamazsa izinli bir Colab GPU oturumunu
değerlendir. Özel veriyi buluta taşıma ve ücretli işlem ayrı kararlardır.

Her koşuda yeni kimlik, yapılandırma, veri sürümü, GPU kaydı,
`results.csv`, doğrulama eğrileri, örnek tahminler, `best.pt`, `last.pt`
ve ağırlık özetlerini özel olarak sakla. Seçilen dosyayı tekrar açıp
sınıf sırası ve ayrı bir fotoğraftaki tahmini doğrula. Model ve eşik
kilitlendikten sonra Intel’deki teste erişmek için ya modeli doğrulanmış
değerlendirme ortamına getir ya da test kopyasını o zaman ASUS’a aktar.

## 4. Model seçimi ve bağımsız test

- **Doğrulama.** `best.pt` ile başla. Kayıt noktası veya ayar
  karşılaştırmalarını yalnızca 478 doğrulama karesinde yap. Maske
  mAP50–95’i ve her sınıfın recall değerini birlikte incele.
- **Önerilen çalışma eşiği.** Önce düşük bir çıkarım alt sınırıyla
  tahminleri sakla. 0,05–0,95 aralığını 0,05 adımla tara. Yuvarlanmamış
  güven puanının eşikten büyük olmasını şart koş. Her karede sınıf başına
  tahminleri azalan puanla sırala. Her tahmini kalan gerçek maskeler
  arasında en yüksek maske IoU değerine sahip olanla, IoU en az 0,50
  ise bir kez eşleştir. Eşitlikte özgün sıra belirleyici olsun.
  Eşleşen, fazladan ve kaçırılan maskeleri TP, FP, FN olarak kaydet.
- **Karar kuralı.** Her iki sınıfta da recall en az 0,75 olan eşikler
  içinde iki sınıfın F1 ortalamasını en yüksek yapan ortak eşiği seç.
  Eşitlikte daha az yanlış alarm üreteni, yine eşitse daha yüksek eşiği
  kullan. Hedefe ulaşılamazsa en yüksek ortalama F1 noktasını ve sınıf
  bazında açığı bildir. Bu değerler henüz ölçülmedi.
- **Yanlış alarmlar.** Negatif karelerden en az bir tahmin üretenlerin
  oranını ve toplam yanlış tahmin sayısını ayrıca ver. Eğitimdeki 295
  negatif tek gündüz serisinden, doğrulamadaki 206 negatif tek gece
  serisinden geliyor. Doğrulamanın %43,1’i negatif. Bu sonuçları genel
  gece performansı olarak yorumlama.
- **Test.** Ağırlık özeti, eşik, çözünürlük, ön işleme, eşleştirme ve
  değerlendirme ayarlarını kaydet. Ardından 476 test karesini bir kez
  değerlendir. Sabit eşikteki precision, recall, TP, FP, FN ile güven
  eğrisinden hesaplanan maske AP50 ve AP50–95’i ayrı sun. İki sınıfın
  ortalamasını mAP olarak raporla. Standart Ultralytics özetini sabit
  eşik ölçümü yerine kullanma. Test sonucuyla ayar değiştirme.
- **Sınırlamalar.** Bazı maskeler kutu kökenli. Ayna nedeniyle ayrılan
  görünür parçalar ayrı örnekler sayılabilir. Fiziksel kasis sayısını
  etiket satırlarından çıkarma.

## 5. Sunum için kontrol

19 Aralık hedefi ayrı bir çukur fotoğrafı, bir kasis fotoğrafı ve bir
negatif görüntü ile yerel çıkarım. Ardından aynı modeli kısa bir MP4’te
deneyelim. Pilot ve eğitim sürerken D2 arayüzü bağımsız ilerleyebilir.
Rapordaki 15 FPS ve 150 ms hedeflerini gerçek sunum bilgisayarında
uçtan uca ölçelim. Çevrimdışı işlenmiş videoyu açıkça böyle tanıtalım.
Gerekirse kayıt için doğrulanmış fotoğraf demosuna dönelim. 20 Aralık
için prova ve kayıt süresini koruyalım.

## Teknik kaynaklar

[Ultralytics örnek segmentasyonu](https://docs.ultralytics.com/tasks/segment/)
ve [eğitim ayarları](https://docs.ultralytics.com/modes/train/) model ve
kayıt seçeneklerini açıklar. [Doğrulama belgesi](https://docs.ultralytics.com/modes/val/)
ölçüm ayarları için kullanılabilir. [Colab kaynak sınırları](https://research.google.com/colaboratory/faq.html)
nedeniyle GPU erişimi garanti edilmez.
[Ultralytics bulut eğitimi](https://docs.ultralytics.com/platform/train/cloud-training/)
ayrı bir çalıştırma seçeneğidir.
