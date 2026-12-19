# D2 · LukkoTumbo Detector arayüz planı

**19 Aralık 2026 · CMSE 473 · Grup 16 · Tasarım önerisi**

**D2’nin bitiş ölçütü** — Model dosyası gelmeden Intel bilgisayarda bir
yol videosu seçilebilmeli, ilk kare ve süre görülmeli, önizleme
başlatılıp durdurulabilmeli. Hatalı bir ayar düzeltilince uygulamayı
kapatmadan devam edilebilmeli. Aynı görüntü alanında tek fotoğraf da
açılabilmeli. Gerçek yol tahminlerini D4’te bağlayacağız.

## Başlangıç noktası

Rapor v0.4 §4.2.9, Şekil 37–40 görsel referans. §7.1–7.5 kullanım
akışını, §3.1.2 giriş kontrollerini ve uyarı koşullarını tanımlıyor.
Figma kaynaklarındaki ana ekran ile uyarı ekranı aynı oturumun iki anı.

Aktif `develop/final-demo` dalında [tahmin betiği](../scripts/predict.py)
var. Betik model yükleyerek başlıyor. Önizlemenin çalışması için medya
okuyucuyu modelden bağımsız tutacağız.

Raporun [27] numaralı kaynağındaki ayrı `LukkoTumbo_Detector_Fresh`
v0.3.0 projesi bulundu. Kaynaklarında PySide6, OpenCV, ayarlar,
önizleme, izleme ve uyarı bileşenleri var. Kayıtlı test ekranındaki
maskeler sentetik. Bu oturumda uygulama çalıştırılmadı. Eski projenin
D2 adı, bu daldaki D2 hedefinden daha geniş bir kapsamı anlatıyor.

**Tercih** — Önce mevcut Qt ekranının ve görüntü okuyucunun bağımsız
olarak kullanılabilirliğini doğrula. Uygun kaynakları ve testleri
inceleyip seçerek aktif dala al. Özgün projede değişiklik yapma.
Eski sanal ortamı, önbelleği, çalışma veritabanını ve deneyleri taşıma.
Uyarlama uzarsa aynı yerleşimle yalnızca dosya seçimi, önizleme,
ayarlar ve durdurmayı içeren dar kapsamlı bir pencere kur.

## Tek pencere, iki çalışma biçimi

Arayüz metinleri rapor ve Figma ile tutarlı olması için İngilizce.
Tasarımın referans boyutu 1220 × 772. Pencere küçüldüğünde video
oranını koru. Stop düğmesini görünür tut. 1366 × 768 ve kayıt alınacak
çözünürlükte kontrol et. Inter yazı tipini varsa kullan.

| Bölge | Görünüm ve davranış |
|---|---|
| Üst şerit | Koyu lacivert-yeşil `#152E37`, logo, LukkoTumbo Detector, oturum türü ve metinli durum. Sürüm ve model kimliği About altında. |
| Sol ana alan | Yaklaşık %73 genişlik. Boşken mevcut yol çizimi ve Open video. Dosya seçiminden sonra gerçek ilk kare, dosya adı ve toplam süre. Oynatmada kaynak zamanı ve ilerleme çubuğu. |
| Sağ panel | Yaklaşık %27 genişlik. Session settings altında kaynak, hız, kamera yüksekliği, açı, güven eşiği ve TTH eşiği. Birimler görünür. Start ve Stop sabit. |
| İkincil ayarlar | Model dosyası, CPU/CUDA ve kalibrasyon profili Advanced altında. Model ve kalibrasyonun kullanılabilirliği kapalıyken de özet satırında görünür. |
| Alt bölüm | Figma’daki Session status geri gelir. Örnek mesaj `Preview only · No model loaded`. Kaynak FPS, kare numarası, çıkarım süresi ve nesne sayısı ikinci planda. Ölçülmeyen değerler çizgiyle gösterilir. |
| Görüntü üzeri | Olağan maske açık mint, etiket koyu zeminli. Yalnızca uyarı koşulunu sağlayan nesne amber `#FFD06A` kontur ve WARNING metni alır. Uyarı ikinci pencere açmaz. |

**Video** varsayılan giriş. `Preview only` modeli ve sesli uyarıyı
çağırmaz. `Start detection` uygun ağırlıkla etkinleşir. İşlem sırasında
kaynak ve ayarlar kilitlenir. Stop yeni kare işlemeyi durdurur, eski
uyarıları temizler ve durum metnini günceller. Kaynak değiştiğinde
önceki maskeler taşınmaz.

**Photo** aynı pencerenin ilave seçeneği. JPG veya PNG oranı korunur.
Zaman çizgisi, hız, takip ve ses devre dışı. D4’te `Analyze image`
tek karede sınıf, güven puanı ve maskeyi gösterir. Fotoğrafla video
sürekliliği veya uyarı zamanlaması kanıtlanmaz.

## Uygulama sırası

| Sıra | Yapılacak iş | Geçiş ölçütü |
|---|---|---|
| D2.1 | Bağımsız Qt ortamını ve en küçük ekranı doğrula. Önizlemeyi model yüklemeden aç. | Pencere açılıp temiz kapanır. D3 eğitim ortamı değişmez. |
| D2.2 | Video ve fotoğraf seçimi, ilk kare, süre, durumlar ve Stop. | Kısa MP4 durdurulup tekrar açılır. Bozuk dosyadan sonra geçerli dosya açılabilir. |
| D2.3 | Ayar doğrulama, durum mesajı ve Figma görsel düzeni. | Uygunsuz değer ilgili alanı işaretler. Eksik model algılamayı engeller, önizlemeyi engellemez. |
| D2.4 | Rapor için açılış, video, hatalı ayar, durdurulmuş ekran ve fotoğraf görüntülerini al. | Gerçek ekranlar ve test sonuçları aynı sürüm kimliğiyle eşleşir. |
| D4 | ASUS’tan gelen seçilmiş ağırlığı bağla. Fotoğraf, kısa MP4, ardından izleme, uyarı ve olay kaydı. | Bağımsız yol görüntüsünde gerçek çıktı. Olay geçmişi çalıştığında SQLite kaydı ve filtreli CSV satırı eşleşir. |

### Entegrasyondaki iki önemli karar

1. **Bağımlılıklar.** Eski UI, PySide6-Essentials 6.12.0, NumPy 2.4.6
   ve OpenCV 4.14.0.94 kullanıyor. D3 kilidinde NumPy 2.2.6 ve OpenCV
   4.12.0.88 var. Eğitim kilidine dokunmadan uyumlu arayüz bağımlılıklarını
   ayrı doğrula. Video okuma ve çıkarımı arayüz iş parçacığından ayır.
   Donma veya geç gelen eski kareler için durdurma ve kaynak değiştirme
   testlerini çalıştır.
2. **Model teslimi.** Seçilmiş ağırlık, SHA-256, sınıf sırası
   `0 pothole`, `1 speed_bump`, doğrulama eşiği, görüntü boyutu ve sürüm
   bilgisi birlikte gelsin. Mevcut adaptörün gerçek modelle sınıf,
   maske boyutu ve güven filtresi davranışını denetle. Arayüzde olay
   zamanını kaynak videodan al. Çıkarım süresini ve oynatma hızını ayrı
   göster. D3’te ayrılan 476 test karesini demo seçimi için kullanma.

## Prova ve kabul ölçütleri

- **TC-01–03.** Yerel video, geçersiz dosya, sıfır hız, boş eşik,
  hatalı kamera verisi ve eksik model denenir. Hız, yükseklik ve TTH
  sonlu ve pozitif, güven eşiği 0–1 dahilinde olmalı. Açıyı kayıt
  profilinin geçerli aralığıyla karşılaştır.
- **TC-04–07.** Eşik 0,70 ise 0,700 reddedilir, 0,701 kabul edilir.
  Karar yuvarlamadan önce verilir. Ekrandaki 0,70 bir tasarım örneğidir.
- **TC-08–10.** Kontrollü simülasyonda 36 km/sa ve 2,0 saniye eşiğiyle
  20 m için 2,0 s uyarı üretmez. 18 m için 1,8 s uyarı üretir. İkinci
  çukur kendi koşulunu sağlamıyorsa olağan etiketi korur. Rapordaki
  40 km/sa değerlendirme senaryosunu ayrı tut.
- **Kalibrasyon.** Yalnızca hız, yükseklik ve açı girilmesi gerçek mesafe
  için yeterli sayılmaz. Geçerli profil yoksa maske ve sınıf görülebilir.
  Mesafe ve TTH için `Unavailable` gösterilir. Mesafeye bağlı görsel
  veya sesli uyarı verilmez.
- **D4–D5.** Tekrarlanan aynı olay için ilk ses isteği bir kez yapılır.
  Ses başarısız olsa bile görsel uyarı sürer. Filtreli olay kaydı ve
  CSV kimlikleri karşılaştırılır. Teknik testte üretilen maskeler her
  karede `TEST MODE · SIMULATED DETECTIONS` etiketiyle ayrılır.

**Sunum sırası** — Model hazırsa önce gerçek fotoğraf sonucu, sonra
aynı pencerede kısa kayıt. Video yavaşsa önceden işlenmiş klibi açıkça
bu şekilde sun. Kalibrasyon yoksa uyarı kuralını ayrı simülasyonda
göster. Yol modeli hazır değilse açma, ayar kontrolü ve çalışan
önizlemeyi gösterip tespit kapsamının açık kaldığını belirt.
