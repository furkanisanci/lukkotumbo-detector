> Sanitized historical report. Statements describe its original milestone, not the current migration. Private originals remain local.

### Environment

13 Ekim 2026: Windows 11 Home 25H2 (26200), Ryzen 7 7735HS 8/16 çekirdek, 15.25 GiB RAM. RTX 4050 Laptop GPU, 6141 MiB VRAM, NVIDIA 566.26. Sürücü CUDA 12.7 desteği; izole PyTorch 2.7.1+cu126 runtime 12.6. Python 3.11.17, torchvision 0.22.1+cu126, Ultralytics 8.4.158. CUDA erişimi ve gerçek matmul testi başarılı. Kurulum öncesi disk 383 GiB boş; sistem Python/CUDA/sürücüleri değiştirilmedi.

### Completed

- Mevcut TypeScript projesi korundu; ayrı proje ağacı, sabit bağımlılıklar, tam sürüm kilidi ve kurulum betiği oluşturuldu.
- VOC kutularından kaynak/sınıf/nesne/sürüş kimliklerini koruyan SAM istem dönüşümü; COCO tek poligon dönüştürücü hazır.
- MobileSAM öneri üretimi ve insan kontrolü için yarı saydam maske/kutu/sınıf görselleştirmesi hazır. İncelenmemiş veriyi yayınlama reddedilir.
- Onaylı kayıtları yeni dataset klasörüne yayınlama, manifest ve YOLO segmentation etiketleri hazır.
- Eşleşme, sınıf, normalize/sonlu koordinat, alan ve kesişen poligon, bozuk görüntü, boş negatif, tam kopya, dHash benzerliği, sürüş grubu ve split sızıntısı kontrolleri hazır.
- 3 epoch ile sınırlı gerçek veri eğitim betiği, değerlendirme, görüntü/video/kamera kaynağı çıkarım ve benchmark altyapısı oluşturuldu.
- 15 otomatik test geçti (son koşu 0.28 s, `reports/tests-verified.log`); Python derleme kontrolü geçti. 45 paket bağımlılık kontrolü uyumlu. Testler yalnızca geçici fixture verisi üretir; bunlarla eğitim yapılmadı.

### Dataset Status

Yol veri setleri indirilmedi; onaylı gerçek yol verisi yok. [Dataset raporu](dataset_report.md) kaynak/sürüm/lisans/boyut farklarını açıklar. RDD2022: 47.420 görüntü, D40 kutuları, CC BY 4.0, resmi ZIP yaklaşık 12.35 GiB. Yokoso: 1.324 proje görüntüsü, v1 743, kutular. Qassim: 464 özgün görüntü, artırılmış sürümler 898–1.332; segmentation ve dört kaynak sınıf. Roboflow export byte boyutları doğrulanmadı. Yerel anotasyon kalite incelemesi bekliyor.

Yalnızca resmi COCO8-seg (4 train + 4 val, 439.3 KB ZIP) entegrasyon amacıyla indirildi. Bu veri pothole/speed_bump verisi değildir.

### Model Status

YOLO26n-seg ağırlığı yüklendi: 6.719.965 bayt; eğitim mimarisi 3.126.280 parametre, yaklaşık 10.63 GFLOPs/640. MobileSAM resmi ağırlığı CPU üzerinde gerçek COCO görüntüsünde bir maske üretti; 2057 kontur noktası. Yol sınıf doğruluğu veya insan maske onayı iddia edilmez.

Düzeltilmiş resmi COCO8-seg denemesi `experiments/official-coco8-smoke-v2`: 3 epoch, 640, batch 1, seed 42, workers 0, AMP kapalı. Eğitim + doğrulama + sonuç kaydı 14.255 saniye; PyTorch tepe VRAM tahsisi 559.216.640 bayt (533 MiB). Best/last ağırlıkları ayrı ayrı 6.670.685 bayt. Loss geçmişi `run/results.csv`, sınıf raporları/ölçümler `summary.json` içinde.

| Resmi COCO8-seg metriği | Box | Mask |
|---|---:|---:|
| Precision | 0.9376 | 0.8775 |
| Recall | 0.6120 | 0.6000 |
| mAP50 | 0.8732 | 0.8367 |
| mAP50–95 | 0.6592 | 0.5986 |

Bu değerler küçük COCO entegrasyon testidir; LukkoTumbo performansı değildir. Gerçek yol eğitim betiği verisiz çalıştırıldığında manifest hatasıyla eğitimi durdurdu. COCO pretrained çıkarımı yalnızca açık `--generic-demo` seçeneğiyle kullanılır.

Gerçek COCO görüntüsünde maskeler/kutular/skorlar ve süre kaydı oluşturuldu; çıktı görseli incelendi. Üç tekrarlı resmi kareden video oluşturulup görüntü üstü etiketli MP4 ve JSONL çıktı üretildi. Son 640×640 çıkarım çıktısı yeniden decode edildi; MP4 ve JSONL'de üç kare eşleşmesi doğrulandı. COCO ağırlıklarıyla varsayılan yol sınıfı çıkarımı eşleme hatasıyla durdu (`reports/inference-gate.log`). USB/CSI donanımı test edilmedi.

640×640, 30 tekrar, warm-up hariç tek gerçek COCO görüntüsü benchmark:

| Masaüstü ölçümü | CPU | RTX 4050 |
|---|---:|---:|
| Pipeline ortalaması | 57.60 ms | 17.71 ms |
| Pipeline P95 | 61.06 ms | 19.98 ms |
| Model inference ortalaması | 52.78 ms | 14.68 ms |
| Görselleştirme ortalaması | 6.65 ms | 1.95 ms |
| FPS, görselleştirme hariç | 17.36 | 56.48 |
| FPS, görselleştirme dahil | 15.56 | 50.87 |
| Süreç örneklenmiş tepe RSS | 717.508.608 bayt | 1.367.699.456 bayt |
| PyTorch tepe tahsis VRAM | — | 112.646.144 bayt |

Ölçümler `benchmark-square-cpu.json` ve `benchmark-square-gpu.json` içinde; model yükleme, decode, ön/son işleme ayrı kaydedildi. RAM 10 ms örneklemedir; gerçek sistem toplam tepe tüketimi değildir. Video decode/encode bu FPS'e dahil değildir. İlk `benchmark-cpu/gpu.json` ölçümleri varsayılan rectangular padding kullanır, sabit kare sonuçları yukarıdadır. Pi/Orange Pi ölçümü yoktur; export üretilmedi.

### Problems

- İlk sandbox CIM/ağ sorguları erişim hatası verdi; izinli komutlarla tamamlandı. İlk pytest temp konumu sandbox dışında kaldı; proje içi yeni temp diziniyle testler geçti.
- İlk smoke eğitim 3 epoch tamamladı fakat NumPy scalar JSON serialization hatası verdi; kısmi eski `summary.json` geçerli rapor değildir. JSON artık dosya açılmadan serialize edilir; NumPy scalar/array regresyon testi mevcut.
- İlk denemede Ultralytics sabitlenen import varsayılanı nedeniyle küçük COCO verisini `${LOCAL_PATH_REDACTED}` altında indirdi. Yeni proje içine kopyası alındı; dışarıdaki dosyalar silinmedi. AMP kontrolü ek detection ağırlığı indirdi; bu oturumun ürettiği dosya `models/amp-check-yolo26n.pt` içine taşındı. Son betikler explicit dataset yolları ve AMP kapalı ayarla bu yan etkileri önler.
- Windows Türkçe encoding nedeniyle bir tekrar eğitim başlamadan durdu; YAML okumalarına UTF-8 eklendi ve yeniden deneme başarılı.
- Yol verisi/lisans sürüm arşivi/insan etiket kalitesi/sürüş grupları bekliyor. SAM 2.1 Tiny ve CSI test edilmedi. SAM 3.1 kurulmadı.
- Çok parçalı/delikli maskeler, COCO RLE için kontrollü dönüşüm ileride gerekli. SAM konturu kalite kontrolü insana bağlı. Büyük veri dHash taraması O(N²); ölçeklenmesi gerekebilir.
- setup.ps1'in sıfırdan ikinci temiz kurulum koşusu yapılmadı; aynı kurulum komutları bu ortamda başarılı ve tüm paketler kilitlendi.

### Next Steps

1. Onaylanan küçük gerçek yol örneklerini indirip kaynak lisans/byte/hash kayıtlarını manifestte sakla.
2. Araç kamerası örneklerine öncelik ver; kaynak/sürüş gruplarını artırmadan önce ayır; iki hedefin eksik etiketlerini kontrol et.
3. Qassim orijinal poligonlarını incele; RDD/Yokoso kutularında MobileSAM önerilerini insanla düzelt. Negatifleri açıkça onayla.
4. Onaylı kayıtları ayrı sürüme yayınla, doğrulamayı geçir; gerçek YOLO26n-seg 3 epoch smoke eğitimi ve test değerlendirmesi yap.
5. Sonraki aşamada kullanıcı onayıyla 80–100 epoch/erken durdurma; gerçek cihazda ONNX/NCNN kalite ve performans karşılaştırması.

### User Decisions Required

- RDD2022 yaklaşık 12.35 GiB ZIP indirme onayı. Açılmış boyut ölçülmeden tam işlem bütçesi kesinleşmez.
- Roboflow sürümü/formatı ve export boyutu doğrulandıktan sonra veri indirme onayı.
- `Unmarked Bump` sınıfının `speed_bump` ile birleşmesi için gerçek örneklerin semantik incelemesi.
- Tam 80–100 epoch eğitim için daha sonra ayrı onay. Donanım satın alma kararı bu aşamada gerekmiyor.

M1 altyapısı ve resmi entegrasyon testi tamamlandı; gerçek iki sınıflı yol modeli henüz eğitilmedi. Git commit/push/merge/rebase yapılmadı.
