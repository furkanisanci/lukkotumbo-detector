> Sanitized historical report. Statements describe its original milestone, not the current migration. Private originals remain local.

# M2 PRECHECK

Tarih: 13 Ekim 2026, Europe/Istanbul.

READY_FOR_M2 = TRUE

## Runtime guard düzeltmesi

Aktif kök ${PROJECT_ROOT}. Pytest logging.py varsayılan log hedefi os.devnull; logging.FileHandler(os.devnull) ile hata doğrudan üretildi. Windows Python os.devnull='nul', abspath='\\.\nul', resolve='\\.\NUL\' döndürüyor. Önceki genel yazma kontrolü bu aygıt yolunu proje dışı sayıyordu.

.isolation/sitecustomize.py ve kurulu .venv/Lib/site-packages/sitecustomize.py yalnızca open audit olayında tam 'nul' veya '\\.\nul' adlarını (büyük/küçük harf duyarsız) kabul ediyor. Suffix/basename eşleştirmesi yok; keyfî C:\...\NUL, fileNUL, extended dosya yolları istisna değil. Rename/delete gibi mutasyonlara aygıt istisnası uygulanmıyor. Genel proje dışı yazma, Meteora/eski M1 erişimi, korunmuş M1 dosyalarına yazma ve link oluşturma engelleri sürüyor. Ağ kapalı. Önceki guard sürümleri .nul-fix-original adıyla korundu.

## Kontroller

- Gerçek os.devnull ve logging.FileHandler erişimi geçti.
- Proje içi exclusive-create yazma geçti.
- Meteora/proje dışı/traversal hedeflerine ve configs/train.yaml dosyasına yazma PermissionError ile engellendi.
- Keyfî NUL adlı/sonekli yollar için cihaz istisnası reddedildi.
- Python 3.11.17; PyTorch 2.7.1+cu126; Ultralytics 8.4.158 ve OpenCV importları geçti.
- M1: 15/15 test geçti (0.86 saniye).
- 45/45 paket kilit sürümü eşleşti.
- CUDA tensor testi geçti; RTX 4050 Laptop GPU, matmul toplamı 512.
- YOLO26n-seg model yükleme ve yerel COCO8-seg inference geçti.
- MobileSAM yerel COCO görüntüsünde bir box-prompt maskesi üretti.
- Görüntü çıktısı decode edildi; videoda 3 decode edilmiş kare ve 3 JSONL kaydı eşleşti.
- Eksik gerçek yol manifesti eğitimi başlamadan durdurdu.
- COCO ağırlıkları yol sınıfı modeline eşit sayılmadı; yol inference güvenlik kontrolü geçti.
- Paket uyumluluğu: yerel uv --offline pip check --python .venv/Scripts/python.exe başarılı, 45 paket uyumlu. python -m pip check başarısız: pip modülü bu uv ortamında kurulu değil. Mevcut kurulumun uv pip check aracıyla aynı bağımlılık kontrolü tamamlandı; gereksiz paket kurulmadı.
- Korunmuş 126 yerel M1 dosyası SHA256 kontrolünde değişmedi; bu kapsam iki model ağırlığını da içeriyor.

## Komutlar ve kanıt

.\.venv\Scripts\python.exe -B scripts/verify_isolation_m20.py
.runtime/uv/uv.exe --offline pip check --python .venv/Scripts/python.exe

verify_isolation_m20.py, mevcut verify_isolation.py kontrollerinin yalnızca çıktı adlarını m20-v1-* olarak değiştiren ek kopyasıdır. Orijinal verifier, eski loglar ve deneyler korunmuştur. Mevcut verifier'ın bütün kontrolleri yeniden çalıştırıldı. Kanıt: reports/m20-v1-verification.json, m20-v1-pytest.log, m20-runtime-guard-tests.json; experiments/m20-v1-image, m20-v1-video, m20-v1-sam.

## Proje sınırları ve anlamı

Meteora içinde yazma, Git işlemi veya süreç değişikliği yapılmadı. Meteora'ya yazma girişimi dosya açılmadan engellendi. Önceki 5.567 dosyalık Meteora envanteri bu oturumda yeniden taranmadı; tamamının güncel hash korunması iddia edilmiyor. Python audit hook işletim sistemi sandbox'ı değildir; native/PowerShell/Node I/O bütünüyle kapsanmaz. Tüm komutların workdir'i bağımsız köktür.

READY_FOR_M2 yalnızca yerel runtime/entegrasyon hazırlığını ifade eder. Model gerçek pothole/speed_bump eğitiminden geçmedi. Üretilen maske COCO entegrasyon örneğidir; yol pilotu veya insan onaylı maske değildir. Gerçek eğitim başlatılmadı. M2-1 kaynak erişim/lisans incelemesine geçilebilir; M3 hazır değildir.
