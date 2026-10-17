> Sanitized historical report. Statements describe its original milestone, not the current migration. Private originals remain local.

# M2 STATUS — M2-1B

17 Ekim 2026. Güncel durum; önceki dosyanın kopyası `.isolation/m21b-document-backups/M2_STATUS.md` altında korundu.

| Aşama | Ölçülen sonuç |
|---|---|
| A / legacy audit | CRC ve static inceleme tamam; otomatik sync, HTTP ve destructive history riskleri doğrulandı |
| B / dataset audit | 8.628 + 2.062 kasis görüntüsü; gerçek iki kaynak sınıfı → hedef speed_bump; 2.577 boş label onaylı negatif değil |
| C / desktop | .NET 10/Avalonia 12 build başarılı, 0 hata/uyarı; gerçek pencere ve program içi örnek yükleme/render doğrulandı |
| D / SAM | 4 gerçek geçerli polygon önerisi (2 marked, 2 unmarked); geometrik olarak reddedilen 42 job korunuyor; 0 onay |
| E / automated | 74 Python + 20 C# testi; source polygon round-trip, sınıf/geometry/path, atomik kayıt ve review gate geçti |
| E / user acceptance | Canlı OS fare/klavye otomasyonu native pipe hatası nedeniyle yapılamadı; kullanıcı kabul testi bekleniyor |

M3_READY = FALSE. İnsan onaylı eğitim maskesi 0. Gerçek YOLO eğitimi yok. Nihai iki sınıflı dataset yayınlanmadı.

Güncel Farzad insan durumları: 19 reviewed, 1 rejected, 760 pending. pic-149 ailesi reject/hold, pic-288 needs_correction (human reviewed korunur), pic-142/88 karantina. Tam manifest toplam 11.470 kayıt, güncel girdi `datasets/staging/annotator-m21b-20261017/desktop-manifest-final.json`.

Kasis denetiminde 62,352 perceptual aday çift (16,605 cross-split, 3,104 cross-source) var; gerçek kopya sayısı olarak sunulmaz. Quarantine sayıları: {"farzad/pothole_segmentation_yolov8/v1": 7, "final-detections/sb_cw_usbv1/v3": 6945, "speedbumps/speed-bumps-detection-61eef/v7": 1736}. Bağımsız sürüş grupları hâlâ insan/metadata çalışması gerektiriyor.

Remote sync/upload/delete kodları yeni runtime'a dahil değil; aktif eski API adresi yok. History immutable local JSON sürümleriyle korunuyor. .NET ve Python path sınırları ayrı; Python audit hook'un C# I/O'yu kapsadığı varsayılmadı. SAM job'ları sadece .runtime/annotator-jobs altında; weights ve image yolları yerel.

NuGet restore yalnızca proje içi cache ile yapıldı; .NET SDK kurulmadı. İlk .NET CLI çağrısı kullanıcı kapsamlı HTTPS development certificate üretimi bildirdi; trust verilmedi, sonrasında DOTNET_GENERATE_ASPNET_CERTIFICATE=false kullanıldı. İlk uzun restore işi yalnızca bu görev süreci eşleştirilerek durdurulup cache ile tekrarlandı; ikinci restore başarılı. Sertifika silme veya global izin değiştirme yapılmadı. Çalışan Python/CUDA ve kurulu guard korunuyor; model/ZIP hashleri eşleşti.

Legacy ZIP'te LICENSE yok; yeniden dağıtım hakkı varsayılmadı. references ve tools/annotator-desktop Git dışında tutuldu. Kaynak/Git değişiklikleri commit/push edilmedi, geçmiş korunuyor. Meteora/eski M1 üzerinde işlem yapılmadı.

Başlatma: `.\tools\annotator-desktop\run.ps1`.
Pilot: `.\tools\annotator-desktop\run.ps1 -Manifest datasets/staging/annotator-m21b-20261017/desktop-pilot-manifest-final.json`.

Raporlar: LEGACY_ANNOTATOR_AUDIT.md, M2_SPEED_BUMP_AUDIT.md, M2_FARZAD_REVIEW_RESULT.md, M2_SAM_PILOT.md, ANNOTATOR_V1_GUIDE.md. Sonraki adım insan maskesi düzeltme/inceleme, split/source leakage çözümü ve UI kabul testi; M3 eğitimi değil.

Final test toplamı: **74 Python + 20 C# core + 1 gerçek C#–Python–MobileSAM bridge = 95 test/check** başarılı. Dört örnekli UI smoke ayrıca tam 11.470 kayıtlık manifesti yükledi. ZIP güvenliğine NUL-truncated giriş reddi eklendi ve regresyon testi geçti. Pytest'teki 3 uyarı yalnızca bilinçli bozuk/tekrar ZIP fixture'larından gelir. Son Python günlüğü m21b-python-tests-final-v2.log, core günlüğü m21b-core-tests-final-v2.log.
