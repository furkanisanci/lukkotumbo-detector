> Sanitized historical report. Statements describe its original milestone, not the current migration. Private originals remain local.

# Farzad Human Review Import

17 Ekim 2026. Kullanıcının verdiği Downloads yolundaki JSON orijinali değiştirilmeden beklenen reviews/ konumuna exclusive-create ile kopyalandı; kaynak/hedef SHA256 eşleşti. Reviewer değeri rapora basılmıyor. Kaynak karar dosyası: `datasets/staging/farzad-m21a-20261016/reviews/farzad-review-1792232336207.json`.

**20 gerçek karar içe aktarıldı: 19 reviewed, 1 rejected. Diğer 760 kayıt pending_review. Approved_for_training = 0.** Human status ile teknik effective status ayrıdır. Kullanıcının notları, reviewer ve export timestamp bilgisi korundu; raw review dosyası üzerinde değişiklik yok.

- pic-149: bir gerçek human rejected kararı. Üç kaynak varyantının tamamı teknik rejected/family hold ve quarantine altında. İki kardeş varyant için insan incelemesi uydurulmadı; human status pending kalır.
- pic-288: human reviewed aynen korundu; effective needs_correction ve correction_required=true. Eğitim onayı yok.
- pic-142 / pic-88: üç train + bir validation kaydı karantinada. pic-88 için reviewed kararı bunu kaldırmaz.
- Kalan 760 görüntü otomatik onaylanmadı. Teknik aile hold'u bir insan incelemesi değildir.

Son doğrulama: `datasets/staging/annotator-m21b-20261017/farzad-review-final-verification.json`.
Güncel tam manifest: `datasets/staging/annotator-m21b-20261017/desktop-manifest-final.json`.
Pilot: `datasets/staging/annotator-m21b-20261017/desktop-pilot-manifest-final.json`.
İlk/interim manifestler sadece işlem izi olarak korunur; -final dosyaları kullanılmalıdır.

C# gerçek Farzad source TXT → polygon → draft JSON → reload kontrolleri noktaları, class ID'leri ve original annotation metnini kayıpsız doğruladı. Test yazımları .runtime altındaki izole test kopyalarında yapıldı; gerçek kullanıcı anotasyonuna otomatik draft veya eğitim onayı verilmedi.
