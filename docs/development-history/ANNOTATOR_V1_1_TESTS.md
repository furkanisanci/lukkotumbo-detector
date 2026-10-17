> Sanitized historical report. Statements describe its original milestone, not the current migration. Private originals remain local.

# Annotator V1.1 — Doğrulama

Tarih: 2026-10-17. Son kod .NET 10 / Avalonia 12 ile **0 hata, 0 uyarı** derlendi. Toplam **128 otomatik kontrol** başarılı: 74 Python + 25 C# core + 28 Avalonia routed-event/focus + 1 gerçek MobileSAM köprü kontrolü.

| Grup | Sonuç | Kanıt / kapsam |
|---|---:|---|
| Mevcut Python pytest | 74 geçti | `python -B -m pytest -q -p no:cacheprovider` ve yeni, benzersiz `.runtime/pytest-v11-*` basetemp; 3 beklenen duplicate-ZIP fixture uyarısı |
| C# Core.Tests | 25 geçti | `reports/annotator-v11-core-aa8c1d66971b4f62bb67759f5ac63079.log` |
| Gerçek Avalonia pencere/focus/routing | 28 geçti | `.runtime/annotator-jobs/v11-ui-tests-e9e53af9039f4585ad5505b3c95a537f.log` |
| C# → Python → MobileSAM | 1 geçti | `reports/annotator-v11-bridge-4916995871be41a3a3552d5b0cce1ca2.log`; gerçek Image00206 kaydı, 210 köşe, pending_review |

## Kayıt ve veri güvenliği

Core testleri poligon round-trip, sınıf/bozuk geometri reddi, zoom/pan ters dönüşümü, traversal/kaynak yazma reddi, sürümlü atomik kayıt, önceki doğru sürümün korunması, reviewer approval gate, onay/taslak ayrımı ve metadata round-trip'i kapsar. Yeni kontroller baseline'a undo ile dönüşte clean, redo dirty, no-op clean, undo sonrası kalıcı revision/reviewer/timestamp korunumu, bozuk son JSON veya geometri revizyonundan önceki doğru sürüme dönüş ve `.pending` dosyasının yok sayılmasıdır.

Gerçek tam manifestten pic-149/pic-288 poligonları okunur. Ham Farzad kararları 19 reviewed / 1 rejected / 760 pending; pic-149 aile hold'u, pic-288 correction hold'u ve pic-142/pic-88 karantinası ayrıca sınanır. Provenance/lisans/sınıf alt tipi metadata kaybolmaz. Test kalıcılığı ayrı köklerde ve kopya kayıtlarla çalışır; gerçek kullanıcı annotation deposuna test revizyonu veya eğitim onayı yazılmaz.

## Avalonia test ayrıntıları

Testler uygulamanın gerçek masaüstü pencere/focus ağacında çalışır; KeyDown olayları program tarafından routed-event olarak enjekte edilir. Bunlar işletim sistemi SendInput testi değildir.

- Gerçek pic-288 kaynak poligonu izole fixture'a kopyalandı, topolojiyi koruyan deterministik düzenleme yapıldı ve reviewer boş TextBox odaklı Ctrl+S ile revision 1 yazıldı. Yeni workspace aynı poligonu tekrar yükledi; source TXT byte karşılaştırması değişmedi.
- Temiz Ctrl+S yeni revizyon oluşturmadı; görünür revizyon yolu var. Ayrı manifest flyout kökünde de Ctrl+S dispatcher'a ulaştı.
- Geçersiz class kaynaklı kayıt hatası ve gerçek atomik File.Move I/O hatası ayrı ayrı sınandı. İkinci hata, yalnızca test kökünde hedef revizyon yolunda dizin oluşturularak üretildi; sistem izinleri değiştirilmedi. Her iki durumda dirty korundu; önceki pic-288 revizyonu tekrar yüklenebildi.
- TextBox ve ComboBox odağında oklar görüntüyü değiştirmedi. Canvas'ta sol/sağ, ilk/son sınırı, arama ile filtrelenmiş sıra ve review filtresi doğrulandı. Yeni görüntüde instance seçimi sıfırlandı.
- Poligon çiziminde gezinme engellendi. Dirty gezinme gerçek modal açtı; Cancel görüntü/düzenlemeyi tuttu; Save Draft başarılı yazdıktan sonra ilerledi.
- Undo/redo dirty, editor zoom koordinatları ve F kontrol edildi. 1450×950 ve 1050×720 pencere boyutlarında render üretildi; küçük pencerede kullanılabilir canvas kontrol edildi. Resize sonrası F ile fit uygulandı.

Son izole çıktı klasörü:
`.runtime/annotator-jobs/v11-tests-e9e53af9039f4585ad5505b3c95a537f/`

Görseller: `ui-wide.png`, `ui-minimum.png`. Görseller programın kendi Avalonia RenderTargetBitmap çıktılarıdır; yerel pencere ekran görüntüsü olarak sunulmaz. Önceki deneme/loglar korunmuştur; bu rapordaki son başarılı log esas alınmalıdır.

## Gerçek Windows giriş kontrolü

computer-use becerisi bu oturumda çalıştı. V1.1 pilot penceresi erişilebilirlik ağacı ve ekran görüntüsüyle gözlendi. Gerçek klavye/mouse girdisiyle:

1. Reviewer alanına odaklanıp Ctrl+S gönderildi; ana status **No changes to save**, revision 0 kaldı.
2. Aynı alanda Right görüntüyü değiştirmedi (1 / 6).
3. Geometri dışındaki canvas alanına odaklanıp Right gönderildi; pic-288, human reviewed + needs_correction, 2 / 6 görüntülendi.
4. F fit görüntüsü gözlendi; Left ile pic-149'a 1 / 6 dönüş doğrulandı.

Canlı kontrolde poligon değiştirilmedi veya onay verilmedi. Gerçek fareyle köşe düzenlemesi ve uygulama sürecini kapatıp yeniden açarak kullanıcı kabulü henüz otomatik native test kapsamında değildir. Buna karşılık gerçek kaynak geometri kalıcılığı ve yeni workspace reload'u yukarıdaki izole testlerde geçti. Kullanıcı adımları ANNOTATOR_V1_1_USER_GUIDE.md içindedir. Derleme başarısı tek başına canlı etkileşim kanıtı olarak kullanılmadı.

Son build ayrıca tam manifestle açıldı: canlı ekran görüntüsünde `desktop-manifest-final.json`, `1 / 11470`, source poligonlar, revision 0 ve reviewer gerektiren disabled approval görüldü. Yeni V1.1 pencere yanıt verir durumda açık bırakıldı. Üretim `annotations/desktop-review` revizyon sayısı görev sonunda da 0; tüm kayıt testleri izole köklerdedir.

## Yeniden çalıştırma

```powershell
.\tools\annotator-desktop\run.ps1 -Tests
.\tools\annotator-desktop\run.ps1 -UiTests
.\tools\annotator-desktop\run.ps1 -SamBridgeTest
```

UiTests küçük pilotla başlar ve tam manifestten dört gerçek Farzad kaydını ayrı test köküne kopyalar. Köprü testi mevcut yerel ortamı kullanır; geometri algoritması bu görevde değiştirilmedi. Hiçbir test üretim annotation'larını veya kaynak etiketlerini otomatik onaylamaz.
