> Sanitized historical report. Statements describe its original milestone, not the current migration. Private originals remain local.

# MobileSAM Local Pilot — D aşaması

17 Ekim 2026. Mevcut .venv, models/mobile_sam.pt ve scripts/propose_masks.py tekrar kullanıldı. YOLO eğitimi veya eski dört sınıflı ONNX inference çalıştırılmadı. Harici API/localhost sunucusu yok; C# ProcessStartInfo.ArgumentList ile yerel Python'u ROOT cwd altında, kontrollü job dosyalarıyla çağırıyor. Python guard aktif ve model/data/output yolları açık yerel.

**4 geçerli polygon önerisi: 2 işaretli, 2 işaretsiz; insan onayı 0.**

| Orijinal sınıf | Kaynak görüntü | Köşe | SAM süresi (s) | Düzeltme hold'u |
|---|---|---:|---:|---|
| Speed Bump | Image00206_jpg.rf.2887c53a995c9a7625ed7e10de020a29 | 210 | 0.42 | False |
| speed-bump | speedbreakerrefinedone-17-_jpg.rf.0e0ee0332339c26cd20da5cabf9c9617 | 303 | 0.43 | False |
| Unmarked Bump | 58_jpg.rf.06151f7ad7c5aec995bb69eab49bcdb0 | 22 | 0.25 | True |
| unmarked-speed-bump | image57_jpg.rf.ea5784b52dd41afef0fc34518963480c | 64 | 0.25 | False |

Job dosyaları `.runtime/annotator-jobs/<id>/` içinde request.json, prompts.json, sam-proposal.json, result.json ve overlay.jpg olarak saklanır. Kaynak sınıfı adapter/kullanıcı belirler; SAM sınıf tayin etmez. Bbox her zaman gerçek görüntü boyutuyla doğrulanır. class ID, job ID, response source ve path boundary kontrol edilir. Her result pending_review / is_proposal=true / training_approval=false.

Model konturu oluşan toplam job: 46; geometrik kapıdan geçmediği için result oluşturulmayan job: **42**. İlk pilotta işaretsiz örnek bulunamadığı raporlandı; daha çeşitli kaynak aileleriyle sınırlı ek pilot yapıldı. Başarısız job'lar silinmedi/gizlenmedi. Bu seçilmiş pilot oranları genelleştirilmiş model başarımı değildir.

Ham SAM konturlarındaki tekrarlar/self-touch geometrisi doğrulandı. Yalnızca tekrar kapanış/ardışık köşeleri kaldırmak şekli değiştirmez. Gerekirse en çok 4 piksel approxPolyDP sadeleştirmesi denenir; ilk geçerli sonuç sadece proposed olarak gösterilir ve **correction_required** hold'u eklenir. Orijinal model konturu sam-proposal.json içinde korunur. Hâlâ geçersiz olan kontur reddedilir. Sadeleştirilmiş öneri, sonrasında gerçek geometri düzenlemesi ve açık insan kontrolü olmadan Mark corrected / Approve akışını geçemez.

Geometrik geçerlilik kasisin semantik sınırının doğru olduğu anlamına gelmez. Özellikle işaretsiz kaynakta yol/gölge/çizgi veya yalnızca kasisin küçük parçası segmentlenmiş olabilir; bütün örnekler kullanıcı kontrolü bekler. Pilotun birden çok kaynak bbox'ı olan görüntülerinde önerilmeyen diğer instance'lar hâlâ bbox prompt'u olduğundan eğitim onayı ayrıca engellenir.

İlk pilot sürecindeki PyTorch tepe allocator ölçümü: 328,649,216 bayt. Sonraki process'ler için ortak bir tepe ölçümü alınmadı; sistem toplam VRAM/RAM tepe tüketimi olarak sunulmaz. Görüntüler sırayla işlendi.

Son sonuçlar: `datasets/staging/annotator-m21b-20261017/sam-pilot-results-v2.json`.
Başlatma: `.\tools\annotator-desktop\run.ps1 -Manifest datasets/staging/annotator-m21b-20261017/desktop-pilot-manifest-final.json`.

## Gerçek C# köprü testi

C# SamJobService → proje .venv Python → mevcut propose_masks/MobileSAM → doğrulanmış response akışı gerçek Image00206 örneğinde geçti. 210 köşe ve pending_review geri döndü; annotation yayını/onayı yapılmadı. Bu, dört farklı pilot görüntüsüne ek olarak aynı marked örneğin bir tekrar integration job'ıdır. Güncel toplam model konturlu job 47, geçerli result 5 (4 farklı pilot örneği + 1 köprü tekrarı), reddedilen job 42. Komut: `.\tools\annotator-desktop\run.ps1 -SamBridgeTest`. Günlük: reports/m21b-sam-bridge-test.log.
