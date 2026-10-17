> Sanitized historical report. Statements describe its original milestone, not the current migration. Private originals remain local.

# Annotator V1.1 — UI ve kayıt durumu

Tarih: 2026-10-17. Mevcut C#/.NET 10/Avalonia 12 uygulaması güncellendi; yeni uygulama veya UI bağımlılığı eklenmedi.

## Düzeltilen nedenler

1. Eski KeyDown işleyicisi TextBox odağında Ctrl+S'yi değerlendirmeden dönüyordu. Tunnel routing ve handled-events-too ile ortak dispatcher kullanıldı; Ctrl+S giriş kontrolü filtresinden önce işlenir. Flyout ayrı visual root olduğu için manifest ve gelişmiş görünüm köklerine de aynı dispatcher bağlandı.
2. RevisionStore taslaklar için de reviewer istiyordu. Reviewer artık yalnızca approval için zorunlu; ham insan kararı/reviewer/timestamp provenance'ı korunur.
3. Temiz kayıtta da revizyon üretiliyordu; şimdi no-op geri bildirimi var. Başarı yalnızca flush ve atomik yeni dosyaya move sonrasında gösterilir. Kayıt hatası dirty'yi temizlemez.
4. Undo/redo daima dirty yapıyordu ve eski snapshot revizyon numarasını geri getirebiliyordu. Kaydedilmiş içerik baseline'ı ile dirty hesaplanır; geçmişte gezinirken son kalıcı revizyon metadata'sı tutulur.
5. En yeni dosya bozuksa reload duruyordu. İsim, kaynak identity, sürüm ve geometri doğrulamasını geçen son revizyon yüklenir; eksik pending dosyaları kayda dönüşmez. Önceki dosyalar değiştirilmez/silinmez.

## Son davranış

Saved · revision N · HH:mm:ss, Unsaved changes, No changes to save ve Save failed durumları görünür. Teknik hata ana status'tadır; revizyon yolu sağ paneldedir. Dirty gezinme/kapatma Save Draft / Cancel diyaloğu kullanır. Hatalı kayıtta görüntü değiştirilmez. Sol/sağ filtrelenmiş sıra ve sınırları izler; giriş kontrolü odağı ve aktif çizim/sürükleme korunur. F fit, önceki edit kısayolları devam eder.

Koyu lacivert/antrasit yüzeyler ve muted teal Fluent accent; küçük başlık/manifest basename; arama ve durum filtresi; tooltip'te tam kimlik; geniş canvas; Select/Polygon/SAM/History; gelişmiş görünüm flyout'u; sağ inspector ve kaydırılabilir kayıt alanı; alt index/revision/kısayol bilgisi eklendi. Seçili instance olmayan ilgili komutlar pasif. Approve engeli açıklanır. İnsan durumu, etkin durum, correction ve split quarantine ayrı gösterilir. Seçili maske/köşeler daha belirgin, diğer maskeler düşük opacity; opacity ve overlay kullanıcı denetimindedir. Görsel değişiklikler geometriyi dönüştürmez.

## Sınırlar ve koruma

- Sınıflar 0:pothole, 1:speed_bump; yapılandırma korunur.
- pic-149 rejected/hold; pic-288 reviewed + needs_correction; pic-142/pic-88 karantinası çekirdek testlerinde korundu.
- Gerçek kayıt denemeleri izole test kökünde gerçek kaynak poligon kopyalarıyla yapıldı. Kullanıcı draft klasörüne test revizyonu yazılmadı; onay verilmedi.
- Kaynak ZIP/görsel/TXT/manifest, Python/CUDA ortamı ve MobileSAM geometri algoritması değiştirilmedi. Köprü testi bir yerel pending_review job üretti.
- Meteora ve tarihi M1 kullanılmadı/değiştirilmedi. Eğitim, yayın, commit/push veya uzak senkronizasyon yok.
- Önceki kaynak ve rehber yedeği: `.runtime/annotator-v11-backup-b876a7be714f4a75a5296bed6f876d41/`.
- Legacy lisans durumu çözülmedi; tools/annotator-desktop Git ignore sınırı korunuyor.

Derleme/test kanıtları ANNOTATOR_V1_1_TESTS.md, başlatma ve kabul adımları ANNOTATOR_V1_1_USER_GUIDE.md içindedir. Windows üzerinde gerçek klavye ile sınırlı smoke kontrolü ve ayrı program içi routed-event testleri yapıldı; bunlar kapsamları belirtilerek raporlandı. Kullanıcının gerçek fareyle düzenleme ve yeniden başlatma kabulü bekleniyor.

Teslimde son V1.1 build tam `desktop-manifest-final.json` ile açıldı. Canlı pencere ekranında `1 / 11470`, üç kaynak poligon, pending_review, reviewer approval gate ve temiz revision 0 görüldü; pencere yanıt veriyor. Eski V1 penceresi kullanıcı düzenlemelerini korumak için sonlandırılmadı. Yeni pencere ekranı doldurarak açık bırakıldı.
