> Sanitized historical report. Statements describe its original milestone, not the current migration. Private originals remain local.

# M2 FARZAD AUDIT

Tarih: 2026-10-16T22:28:03.037791+03:00. M2-1A tamamlandı; insan incelemesi bekleniyor. Nihai iki sınıflı veri hazır DEĞİL.

## Arşiv ve güvenli çıkarma

Tespit edilen dosya: `Farzadpotholedataset.zip`. Diğer iki ZIP bu görevde açılmadı/işlenmedi.
Boyut: 62,132,662 bayt (59.25 MiB).
SHA256: `5f637c1bba3787629b836ce5f49d177104de2cfa96a67dc869cab7c1f140faf1`.
CRC: başarılı. 1564 dosya; açılmış boyut 62,724,891 bayt.
Kök: `Pothole_Segmentation_YOLOv8/`; train/images, train/labels, valid/images, valid/labels, data.yaml, iki README ve sample_video.mp4. Video korunarak çıkarıldı; görüntü/anotasyon sayılarına dahil edilmedi veya eğitim girdisi yapılmadı.

Çıkarma öncesinde tüm üye adları kontrol edildi: mutlak/UNC/drive yolları, traversal, ters eğik çizgi, ADS, Windows aygıt adları, son boşluk/nokta, link/reparse girdileri, şifreleme ve case-insensitive çakışmalar reddedilir. Boyut/oran sınırları uygulandı. `extractall` kullanılmadı. Bütün dosyalar yeni kök altında exclusive-create ile oluşturuldu. Kaynak ZIP ve çıkarılmış tüm dosyaların son hashleri eşleşti; candidate görüntüler de kaynakla byte-identical. Veri indirilmedi, ortam değiştirilmedi.

## Kaynak, sınıf ve split

Arşiv data.yaml ve README: Farzad `pothole_segmentation_yolov8` v1; CC BY 4.0; kaynak URL https://universe.roboflow.com/farzad/pothole_segmentation_yolov8/dataset/1.
Orijinal `names: ['Pothole']`, nc=1; gözlenen satır sınıfları: {"0": 2047}.
Eşleştirme: kaynak `0:Pothole` → hedef `0:pothole`. Ek sınıf üretilmedi. speed_bump bu arşivde yok.

| Korunan kaynak split | Görüntü | Geçerli poligon |
|---|---:|---:|
| train | 720 | 1846 |
| val | 60 | 201 |
| test | 0 | 0 |

Toplam gerçek görüntü: **780**. Bunlar bağımsız özgün örnekler değildir.
Dosya adındaki `.rf.` öncesinden çıkarılan **300** kaynak grubu; grup büyüklükleri: {"3": 240, "1": 60}. Kimlikler dosya adından çıkarılmıştır, bağımsız sürüş kimliği kanıtı değildir. drive_group_id bilinmiyor.

Orijinal YAML train/val yolları `../train/images`, `../valid/images`: bu arşivde YAML'ın bir üstüne çözümlenirse yanlış yere gider. Kaynak YAML değiştirilmedi veya runtime'a yüklenmedi; bulunan gerçek dizinler açıkça kullanıldı. Test split'i yok; yapay test üretilmedi.

## Etiket ve görüntü kalitesi

- Etiket satırı: **2047**.
- Geometrik olarak geçerli poligon: **2047**.
- Hatalı poligon/satır: **0**; nedenler: {}.
- Eksik etiket: **0**; boş etiket: **0**; yetim etiket: **0**.
- Decode edilemeyen görüntü: **0**.
- Tekrarlanan kapanış/ardışık köşesi güvenle çıkarılan satır: **2047**. Bu değişiklik yalnızca yeni kopyada, şekli değiştirmeden yapıldı. Kaynak satırlar korundu.

YOLO polygon kontrolü: tam sınıf ID'si, en az üç xy çifti, çift koordinat sayısı, sonlu [0,1] koordinatlar, en az üç farklı köşe, pozitif alan ve öz-kesişim kontrolü. Beş alanlı detection satırı poligon kabul edilmez. Normalize edilmiş çıktı yazıldıktan sonra tekrar doğrulandı. Geometrik geçerlilik semantik doğruluk veya insan onayı değildir; eksik nesne etiketleri otomatik saptanmış sayılmaz.

Tam kayıtlar ve bozuk satırların orijinal metinleri `pending-review-manifest.json` ve `records/*.json` içinde. Hatalı bir instance varsa görüntünün tamamı candidate dışına alındı; geçersiz satırı düşürüp eksik etiketli eğitim örneği oluşturulmadı. Tüm sorunlu/şüpheli kayıtlar `quarantine.json` içinde listelendi. Dönüşüm: {"staged_pending_review": 780}. İlk otomatik taramada işaretlenen görüntü: 14; aile bazında genişletilmiş son inceleme listesinde: 16.

## Tekrarlar ve veri sızıntısı

- Aynı dosya SHA256 grubu: 0.
- Aynı decode edilmiş piksel grubu: 0.
- Train/val ortak inferred parent grubu: 0.
- Train/val ortak tam piksel grubu: 0.
- dHash≤4 veya pHash≤6 aday çifti: 49; farklı parent: 6; train/val arası: **1**.

Perceptual hash normal/yatay çevrilmiş görüntü üzerinden hesaplandı. Bunlar kesin kopya kararı değildir; adaylar insan incelemesine ayrıldı. Crop/rotasyon/ağır dönüşümler taramadan kaçabilir. Kaynak grup ayrımı ve bilinen tam kopya kontrolü gelecekteki split için zorunlu. Aynı parent'ın varyantları farklı split'lere konmayacak. Aynı yol/sürüş karesi ilişkileri henüz bilinmediğinden sızıntı yok garantisi verilemez. Tam çift listesi `duplicate-and-leakage-analysis.json` içinde. Mevcut kaynak split'i kayıt amaçlı korundu; temiz nihai train/val/test olarak onaylanmadı.

## Ayrı dönüşüm ve inceleme

Çıkarılmış orijinaller: `datasets/raw/farzad-m21a-20261016-extracted/Pothole_Segmentation_YOLOv8`.
İnceleme/dönüşüm kökü: `datasets/staging/farzad-m21a-20261016`.
Geçerli kaynak görüntülerin yeni kopyaları ve normalize polygon etiketleri `candidate/images` ve `candidate/labels` altında. `data.audit-only.yaml` yalnızca tek sınıflı denetim alanını tanımlar; configs/data.yaml ve nihai datasets/processed değiştirilmedi. Eğitim manifesti oluşturulmadı.

Galeri: [farzad-m21a-20261016/gallery-v2/index.html](../datasets/staging/farzad-m21a-20261016/gallery-v2/index.html).
**20 farklı muhafazakâr benzerlik grubundan ve farklı decode görüntüden 20 örnek**: train/val ve sorunlu örnekleri kapsar; popülasyon için rastgele başarı tahmini değildir. Orijinal görüntü, mevcut geçerli poligonların overlay'i, türetilmiş bounding box ve birleşik maske gösterilir. Instance poligonları JSON'da ayrıdır. Hatalı satırlar geçerli maske gibi gösterilmez.

İnceleme kılavuzu: `datasets/staging/farzad-m21a-20261016/ANNOTATION_REVIEW_GUIDE.md`.
Galeri kabul/ret/düzeltme notlarını tarayıcıda saklar, kullanıcı adıyla JSON dışa aktarır; dosya veya dataset otomatik yayımlamaz. JSON'u aynı çalışmanın reviews/ klasörüne yeni adla kaydedin.

Pending review: **780**. İnsan onaylı: **0**. MobileSAM çalıştırılmadı; mevcut poligonlar kullanıldı. Gerçek model eğitimi başlatılmadı. Nihai iki sınıflı dataset hazır değil.

## Sonraki adım

Galerideki 20 örneği kontrol edin; reddedilecek/düzeltilecek maskeleri not edip review JSON'unu kaydedin. Geçersiz satırlar ve sızıntı adayları ayrıca çözülmeden temiz pilot yayınlanamaz. Bu örneklerin kabulü kalan görüntüleri otomatik onaylamaz. Sonra insan onaylı küçük pothole pilotu, speed_bump kaynakları ve güvenli grup bazlı split ile birleştirme değerlendirilebilir.

Çalıştırılan komut: `.venv/Scripts/python.exe -B scripts/import_farzad_m21a.py --zip datasets/raw/Farzadpotholedataset.zip --run-id farzad-m21a-20261016`.
Meteora/eski M1'e erişim veya yazma, Git mutasyonu, indirme, CUDA/PyTorch değişikliği yapılmadı.

## Son görsel kontrol ve veri sızıntısı bulgusu

İlk gallery/ sürümünde farklı kaynak kimlikleri altında görsel tekrarlar bulundu. Bu ilk çıktı korundu; kullanıcı incelemesi için **gallery-v2/index.html** kullanılmalıdır. Dosya adı parent'ları, tam piksel tekrarları ve perceptual aday çiftleri transitif olarak birleştirilerek 295 muhafazakâr benzerlik grubu oluştu. Bu sayı kesin özgün fotoğraf sayısı değildir. Yeni galeri 20 farklı benzerlik grubundan seçildi; aynı bulunan tekrar ailesi galeride iki kez yer almıyor.

Train `pic-142-_jpg.rf.0879365f4e7e435dba77c82134cc5623.jpg` ile validation `pic-88-_jpg.rf.1cb5c1768861244cf01d2c5691bb3e08.jpg` yan yana görsel kontrolde aynı sahnenin yatay çevrilmiş hali gibi görünüyor. Bu **ciddi bir split sızıntısı riski**; kaynak dosya adı kimlikleri farklı olduğundan parent taraması tek başına bunu bulamıyor. dHash uzaklığı 3, pHash uzaklığı 2. Bu bulgu insan anotasyon onayı değildir. Her iki kaynak ailesindeki toplam 4 görüntü leakage-quarantine.json içinde listelendi; çözülmeden bağımsız validation örneği sayılmamalı.

Karşılaştırma: [train/validation şüpheli çift](../datasets/staging/farzad-m21a-20261016/gallery-v2/cross-split-candidate.jpg).

Son inceleme manifesti **pending-review-manifest-v2.json**; aile düzeyindeki ek işaretleri içerir. İlk manifest, ilk galeri ve kayıtlar değiştirilmeden saklandı. review-similarity-groups.json bağlantı gruplarını gösterir. candidate kopyaları onaysız staging alanında kalır; karantina listeleri bunları eğitim için serbest bırakmaz.

Galerinin 1. örneğinde (pic-149) maske görüntünün çoğunu kaplıyor; 18. örnekte (pic-288) geniş yol bölgesinin nesne sınırını temsil edip etmediği şüpheli. İkisi de kullanıcı tarafından özellikle kontrol edilmeli. Kalan örneklerin semantik doğruluğu bu gözlemle onaylanmış sayılmadı. JSON'da final-verification.json görsel gözlem notları bulunuyor.

## Doğrulama sonuçları

- **43 Python testi geçti**: mevcut 15 M1 testi + 28 yeni import güvenliği/geometri/gruplama testi. Yeni testlerin ilk çalışmasında scripts import yolu eksikti; yalnızca yeni test dosyasına mevcut M1 testindeki yerel scripts yolu eklendi, sonra ilgili testler yeniden başarılı çalıştı.
- Komut: `.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider --basetemp .runtime/farzad-m21a-tests-20261016-v3`.
- Test günlüğü: reports/m21a-farzad-tests-20261016.log. Sonuç 43 passed in 0.56s.
- Gerçek galeri JavaScript'iyle simüle DOM üzerinde 5 davranış kontrolü geçti: başlangıçta pending_review, inceleyen adı zorunluluğu, JSON export'un onay vermemesi, düzeltme notu ve tarayıcı kayıt geri yüklemesi. Komut: `node scripts/test_farzad_gallery.cjs datasets/staging/farzad-m21a-20261016/gallery-v2/index.html`. Bu tam tarayıcı testi değildir.
- HTML'de 20 kart ve 60 görüntü bağlantısı doğrulandı; tüm galeri görüntüleri tekrar decode edildi. Contact sheet görsel olarak incelendi. Galeri JPEG orijinal panelleri yalnızca görüntüleme kopyasıdır; çıkarılmış ve candidate kaynak görüntüler byte-identical korunmuştur.
- 780 kaydın tamamı proposed / pending_review; reviewer yok; insan onaylı 0. Candidate eğitim manifesti yok.
- Korunan 126 M1 dosyasının SHA256 değerleri tekrar eşleşti.

Kullanıcı: galerideki kararları JSON olarak kaydedip bu çalışmanın reviews/ klasörüne koyun. İlk aşamada özellikle 1 ve 18 numaralı maskeleri ve train/validation karşılaştırmasını inceleyin. İnsan kararı gelene kadar veri yayını/eğitim yapılmayacak.

Son konsolide inceleme kuyruğu: `final-review-queue.json` — 17 görüntü. Otomatik/geometrik işaretlere ek olarak görsel kontrolde geniş maske şüphesi bulunan iki kaynak ailesi de bu kuyruğa dahil edildi. Tüm diğer görüntüler de pending_review kalır. Gerçek bir import kaydını M1 publish_reviewed akışına verme kontrolü açık insan onayı hatasıyla engellendi; çıktı klasörü oluşmadı.
