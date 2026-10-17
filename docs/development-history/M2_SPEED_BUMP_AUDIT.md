> Sanitized historical report. Statements describe its original milestone, not the current migration. Private originals remain local.

# M2 Speed Bump Audit — B aşaması

Tarih: 17 Ekim 2026. Metadata ve içerik ile tespit edildi; dosya adlarına güvenilmedi. Kaynak ZIP'ler değiştirilmedi. Yeni indirme yapılmadı.

| Kaynak | Görüntü | Train / val / test | Detection satırı | Boş etiket | Eksik / bozuk / hatalı satır |
|---|---:|---|---:|---:|---|
| sb_cw_usbv1 v3 | 8628 | 6849 / 1585 / 194 | 6621 | 2577 | 0 / 0 / 0 |
| speed-bumps-detection-61eef v7 | 2062 | 1700 / 180 / 182 | 2066 | 0 | 0 / 0 / 0 |

**Toplam 10.690 kasis görüntüsü decode edildi**, 8.687 kaynak bbox satırı okundu. Farzad'ın 780 mevcut kaydıyla desktop manifest toplamı 11.470. Farzad görüntülerinin tamamı bu aşamada yeniden decode edilmiş gibi sunulmuyor; M2-1A doğrulaması ve orijinal staging kullanıldı.

SB v3 gerçek YAML: nc=2, 0=Speed Bump (4.278 nesne), 1=Unmarked Bump (2.343 nesne). İkisi de hedef 1:speed_bump. Crosswalk bu gerçek export'ta yok; önceki üç-sınıf beklentisi uygulanmadı. Adapter Crosswalk gelirse hedef dışı bırakır, görüntüyü otomatik negatif saymaz.
C v7: nc=2, 0=speed-bump (1.305 nesne), 1=unmarked-speed-bump (761 nesne). İkisi de hedef 1:speed_bump. Kaynak class ve annotation metni korunuyor. Hedef 0:pothole sadece Farzad'dan; yeni model sınıfı üretilmedi.

SB'deki 2.577 boş etiketli görüntü insan onaylı negatif değildir; no_target_annotation_not_confirmed_negative karantinasında tutulur. Bu görüntülerden otomatik negatif eğitim kaydı oluşturulmadı. İki kaynakta yetim etiket sayıları: [0, 0].

## ZIP güvenliği / lisans

Her iki kaynakta data.yaml üç kez ve byte-identical olarak bulunuyor. Yalnızca aynı tam ad ve aynı içerikli bu metadata tekrarları için kontrollü iki tekrar atlandı; farklı içerik, image/label tekrarı veya case-collision reddedilir. ZIP CRC tüm girdilerde geçti. Absolute/UNC/drive/traversal/ADS/device/reparse/link ve boyut/oran kontrolleri çıkarma öncesinde uygulandı. 20.000 giriş / 2 GiB güvenlik bütçesi vardır. Dosyalar yalnızca yeni kök-altı dizinlere exclusive-create ile çıkarıldı; kaynağa overwrite yapılmadı.

- `SB_CW_USBv1.v3i.yolo26.zip`: 394,860,059 bayt; SHA256 `6f716114686b96a14b2d947475a97ba7f4a4aa88f5b9add705532e057d5b7123`; metadata lisansı CC BY 4.0; https://universe.roboflow.com/final-detections/sb_cw_usbv1/dataset/3
- `Speed bumps detection.v7i.yolo26.zip`: 92,871,423 bayt; SHA256 `a755043ebae8300013a3cc5572b2cc4064a485279d3be315af620aaf073e9b8f`; metadata lisansı CC BY 4.0; https://universe.roboflow.com/speedbumps/speed-bumps-detection-61eef/dataset/7

Orijinal çıkarılmış dosyaların tamamı archive-inventory SHA256 kayıtlarıyla işlem sonunda karşılaştırıldı. ZIP ve iki model ağırlığı ayrıca yeniden hash doğrulamasından geçti. Açılmış dizinler `datasets/raw/annotator-m21b-20261017-*-extracted/` altındadır. Her kaynak YAML'ındaki ../train vb. yollar çalıştırma girdisi yapılmadı; gerçek yerel dizinler kullanıldı. Adapter hem split/images hem images/split düzenini test ediyor.

## Tekrar / split sızıntısı

Decode edilmiş tam piksel tekrar grubu: 0; buna göre aynı ham görüntü baytlarının tekrarı da saptanmadı. Tüm decode edilen görüntüler için ayrıca dosya SHA256 saklandı. Aynı inferred source-parent grubunda birden çok görüntü bulunan grup: 3129. Parent bilgisi .rf. öncesinden türetilmiştir; sürüş kimliği kanıtı değildir.

Normal ve yatay çevrilmiş dHash≤4 veya pHash≤6 ile **62,352 aday çift**; split'ler arası 16,605, kaynaklar arası 3,104. Bunlar kesin kopya sayısı değildir. BK-tree Hamming araması kullanıldı; bütün görüntüler RAM'de tutulmadı. Crop/video/rotasyon ilişkileri veya kaynak bias'ı için sıfır sızıntı garantisi verilmez. Eşleşen riskler ve aynı parent varyantları karantinaya genişletildi. Quarantine sayıları: {"farzad/pothole_segmentation_yolov8/v1": 7, "final-detections/sb_cw_usbv1/v3": 6945, "speedbumps/speed-bumps-detection-61eef/v7": 1736}.

Otoritatif desktop girdisi: `datasets/staging/annotator-m21b-20261017/desktop-manifest-final.json`. İlk/interim manifestler korunur fakat güncel insan review ve politika bilgileri için -final sürümü kullanılmalıdır. Detection kutuları poligon diye kaydedilmedi; SAM prompt'u olarak ayrı alanlarda tutulur. Hiçbir veri eğitim için yayınlanmadı.
