> Sanitized historical report. Statements describe its original milestone, not the current migration. Private originals remain local.

# LukkoTumbo Annotator V1.1 — Kullanım

Proje kökünde PowerShell ile başlatın:

```powershell
.\tools\annotator-desktop\run.ps1
```

Tüm 11.470 kayıt açılır. Daha hızlı, altı örnekli pilot için:

```powershell
.\tools\annotator-desktop\run.ps1 -Manifest datasets/staging/annotator-m21b-20261017/desktop-pilot-manifest-final.json
```

Pencere başlığı **LukkoTumbo Annotator V1.1 — Offline** olmalıdır. Önceden açık V1 penceresi kendiliğinden güncellenmez; oradaki değişikliklerinizi koruyarak ayrıca kapatın. Launcher yerel .runtime/annotator-v11/bin çıktısını kullanır; eski çalışan uygulamanın DLL'lerini değiştirmez. İlk açılış ekranı doldurur; pencereyi küçültebilirsiniz.

Üstte Open manifest menüsünden proje içi göreli manifest yolunu girin. Basename üst barda, tam yol tooltip'tedir. Sol arama tam kaynak ID'sini de arar; durum filtresiyle birlikte çalışır. Kısaltılmış liste adının tooltip'inde tam identity bulunur. Sağ panel insan kararını, etkin teknik durumu, düzeltme ve split karantinasını ayrı gösterir.

## Kaydetme

- Bir köşeyi değiştirin: **Unsaved changes** görünür.
- **Ctrl+S** veya **Save Draft** yeni atomik JSON revizyonu yazar. Taslak için reviewer gerekmez. Kısayol metin kutusunda ve manifest flyout'unda da çalışır.
- Yalnızca dosya gerçekten yazılıp atomik taşındıktan sonra **Saved · revision N · HH:mm:ss** görünür. Sağ panel revizyonun proje içi yolunu gösterir.
- Değişiklik yoksa **No changes to save** görünür; yeni revizyon oluşturulmaz. Revision 0, henüz yerel bir kayıt bulunmadığı anlamına gelir.
- Hata halinde **Save failed** ve hata türü/açıklaması görünür; dirty durum ve önceki revizyon korunur. Sorunu giderip yeniden kaydedin.
- Yeniden açıldığında son geçerli revizyon yüklenir. Eksik `.pending` dosyaları ve bozuk JSON/geometri revizyonları atlanır; önceki geçerli revizyon kullanılır. Dosyalar otomatik silinmez.
- Yeni poligonun henüz kapatılmamış çizim noktaları ve sürükleme önizlemesi kayıtlı geometri değildir. Enter ile çizimi kapatın veya sürüklemeyi bırakın, ardından Ctrl+S kullanın. SAM çalışırken kayıt/düzenleme bekletilir.

Revizyonlar `annotations/desktop-review/<identity-hash>/v000000NN.json` altında tutulur. Kaynak TXT, ZIP, görüntü ve manifestlerin üzerine yazılmaz. **Draft insan onayı değildir.** Approve için reviewer, geçerli poligonlar ve kaldırılmamış teknik engel bulunmaması gerekir. Bu düğme de yalnızca yerel imzalı revizyon oluşturur; eğitim verisi yayımlamaz.

## Klavye ve düzenleme

| Tuş / eylem | Davranış |
|---|---|
| Sol / sağ ok | Filtrelenmiş listede önceki / sonraki; uçlarda durur |
| F | Görüntüyü oranı korunarak canvas'a sığdırır |
| Ctrl+S | Save Draft |
| Ctrl+Z / Ctrl+Y | Geometri ve yerel durum için undo / redo; metin girişinde normal metin geçmişi |
| N | Yeni poligon |
| Enter / ilk köşe | Geçerli yeni poligonu kapatır |
| Escape | Aktif çizimi iptal eder |
| Delete | Seçili instance'ı kaldırır; kaynak görüntüyü silmez |
| 1 / 2 | 0:pothole / 1:speed_bump seçer veya seçili instance'a uygular |
| O | Maske overlay aç/kapat |
| Sağ / orta sürükleme | Pan |
| Scroll | İmleç çevresinde zoom |
| Köşe sürükleme | Seçili poligon köşesini taşır |
| Shift+tıklama / Alt+köşe | Köşe ekler / siler; geçersiz geometri reddedilir |

Ok ve düzenleme kısayolları TextBox, ComboBox ve aktif giriş kontrollerinin normal davranışını bozmaz. Çizim, köşe sürükleme veya pan sırasında gezinme yapılmaz. Kaydedilmemiş düzenleme varsa görüntü değiştirme/kapatma **Save Draft / Cancel** diyaloğu açar. Cancel görüntüyü ve düzenlemeyi tutar; Save Draft yalnızca başarılı kayıt sonrasında ilerler.

Select, Polygon, SAM ve History araç grupları canvas üzerindedir. View / more menüsü overlay, bbox, maske opacity ve seçili instance silmeyi içerir. Opacity ve görünüm değişiklikleri gerçek anotasyon geometrisini değiştirmez. Büyütme/pan sonrası veya pencere boyutu değişince F ile tekrar sığdırın. Sağ panel kaydırılabilir.

MobileSAM mevcut yerel Python köprüsünü kullanır; öneriler insan incelemesi bekler. Bu sürüm SAM geometri algoritmasını değiştirmez. pic-149 rejected/hold; pic-288 human reviewed + needs_correction; pic-142/pic-88 leakage quarantine kuralları korunur. Hiçbir maske test sonucu veya arayüz güncellemesiyle otomatik onaylanmaz.

## Manuel kabul

1. pic-288'i açın, bir köşeyi bilinçli düzeltin. Reviewer boşken Ctrl+S: Saved mesajını, artan revizyonu ve dosya yolunu kontrol edin. Yeniden Ctrl+S yeni revizyon üretmemeli.
2. Uygulamayı kapatıp yeniden açın; aynı ID'yi seçin ve köşenin korunduğunu doğrulayın. Human reviewed ve needs_correction durumu taslak kaydıyla değişmemeli.
3. Reviewer/arama alanında okları, canvas'ta okları ve F'yi deneyin. Dirty iken Cancel ve Save Draft seçeneklerini ayrı ayrı deneyin.
4. Köşe ekleme/taşıma/silme, Ctrl+Z/Y, overlay/opacity ve küçük pencere görünümünü kontrol edin. pic-149 ve karantinalı kayıtların Approve açıklamalarını inceleyin.

Bu manuel adımlar özellikle gerçek fareyle geometri düzenleme ve süreç kapatıp açma kabulünü tamamlar. Gerçek pic-288 kaydetme/yeni workspace yükleme, kontrollü kayıt hataları ve modal gezinme otomatik izole testlerde ayrıca sınandı. Ayrıntılar ANNOTATOR_V1_1_TESTS.md içindedir.

Yerel C# testleri `-Tests`, gerçek Avalonia routed-event testleri `-UiTests`, isteğe bağlı yerel MobileSAM köprü testi `-SamBridgeTest` ile çalıştırılır. Ortamı yeniden kurmayın. Kodun legacy yeniden dağıtım hakları hâlâ doğrulanmadığından tools klasörü Git dışında kalır. Eğitim, veri yayını veya commit/push bu iş akışının parçası değildir.
