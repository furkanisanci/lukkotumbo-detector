# LukkoTumbo Annotator 1.5.3 · Windows x64

**[Ctrl+S v2 paketini indir](https://raw.githubusercontent.com/furkanisanci/lukkotumbo-detector/refs/heads/handoff/annotator-153-pretraining/releases/annotator/Annotator-1.5.3-KayitDuzeltmesi.zip)** · [GitHub'da ZIP'i gör](../releases/annotator/Annotator-1.5.3-KayitDuzeltmesi.zip) · [Veri hazırlığı](EGITIM_ONCESI.md)

Bu sürüm 15 Aralık 2026 tarihli kayıt düzeltmesini içerir. Windows x64
uygulaması taşınabilir. Elle etiketlemek için Python, CUDA, ayrıca .NET
kurulumu veya eski Annotator gerekmez. ZIP içinde veri kümesi, eğitim
ağırlığı ve kullanıcı oturumu yok. MobileSAM isteğe bağlıdır ve ayrıca
hazırlanmış bir ortam gerektirir.

**Yalnızca model eğitimiyle ilgileniyorsan** bu ZIP'i kurman gerekmez.
Ekibin özel olarak aktardığı `LukkoTumbo_D3_RTX4050.zip` içindeki
`00_BURADAN_BASLA.md` dosyasını izle. Mevcut Veri_v7'yi yeniden dışa
aktarma. İki paket farklı amaçlara hizmet eder.

## 1. Eski çalışmayı koruyarak aç

1. Eski uygulamayı kapat. `app/Data` veya seçili çalışma klasörünü,
   içindeki kayıtları ve `app/.runtime/workspace-settings` ayarlarını
   yedekle. Eski klasörün üzerine yeni sürümü açma.
2. ZIP'in indirilmiş olduğu klasörde aşağıdaki isteğe bağlı PowerShell
   kontrolünü yap. Beklenen SHA-256 bu daldaki pakete aittir.
3. **Tümünü ayıkla** ile yeni ve yazılabilir bir klasöre çıkar. Özellikle
   ilk kullanımda Detector deposunun dışında bir klasör seç. Uygulama
   üst dizinlerde bir Detector çalışma alanı bulursa onu kullanabilir.
4. `app/LukkoTumboAnnotator.exe` dosyasını aç. Bütün `app` klasörünü
   bir arada tut. Windows paketi imzasızdır. İndirdiğin kaynağı ve dosya
   özetini doğrula. Güvenlik korumalarını devre dışı bırakma.
5. Bağımsız kullanımda veriler normalde EXE'nin yanındaki `Data`
   klasörüne yazılır. Önceki işe devam etmek için **Dataset → Workspace /
   MobileSAM setup** ile yedeklenmiş çalışma alanının bir kopyasını seç,
   uygulamayı tekrar aç ve **Resume** kullan. Eski kayıtları ikinci kez
   içe aktarma.

```powershell
$file = 'Annotator-1.5.3-KayitDuzeltmesi.zip'
$expected = '35eac2bd6e07e55a109b85e7b35e511912aa23a1232c5217c0711aec222d3e6b'
if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $expected) {
    throw 'ZIP SHA-256 uyusmuyor. Dosyayi acmadan once kaynagi kontrol edin.'
}
Write-Output 'ZIP OK'
```

## 2. Bir veri kümesini içe aktar

- Klasör için **Import Dataset**, veri ZIP'i için **Dataset → Open ZIP /
  Manifest** kullan. Yukarıdaki uygulama arşivini veri olarak seçme.
- Hazır kutu ve çokgenleri düzenlemek istiyorsan **Use source annotations
  as editable labels** seçeneğini etkinleştir. Yalnızca görüntü seçeneği
  kaynak etiketleri salt okunur bırakabilir.
- Kaynağın sınıf **adlarını** kontrol et. Farklı veri kümelerinde aynı
  kaynak numarası farklı nesneleri temsil edebilir.

| Nesne | Hedef sınıf | YOLO kimliği |
|---|---|---:|
| Çukur | `pothole` | 0 |
| İşaretli veya işaretsiz kasis | `speed_bump` | 1 |

## 3. Çiz, kaydet ve sonucu kontrol et

| Durum | İşlem | Beklenen çıktı |
|---|---|---|
| Mevcut çokgen doğru | Görüntüyü kontrol et ve Ctrl+S veya Save Draft kullan | Çokgen noktaları korunur |
| Düzenlenebilir kaynak kutusu doğru | Ctrl+S | Kutu dört köşeli YOLO segmentasyon çokgeni olarak yazılır. Gerçek nesne sınırını hesaplamak için SAM çalışmaz |
| Kutu veya maske hatalı | Nesneyi seç, N ile çiz, Enter ile kapat, Ctrl+S ile kaydet | Düzeltilen çokgen yazılır. Silinen nesne ilişkisi belirsizse kalan nesneleri kontrol et |
| Çizim veya kaynak etiketi yok | İki hedef sınıfın da bulunmadığını görsel olarak doğruladıktan sonra Ctrl+S | Görüntüyle aynı adlı boş TXT oluşur |
| Etiket dosyası eksik ama nesne var | Önce nesneyi çiz ve sınıfını belirle | Pozitif görüntü yanlışlıkla negatif kaydedilmez |

Kaynak etiketi salt okunur olan bir görüntüyü otomatik olarak negatif
sayma. Sadece sonraki kareye geçmek yeni bir boş TXT veya dikdörtgen
üretmez. Ctrl+S v2 davranışında arşiv içindeki `KAYIT_DUZELTMESI.txt`
esas alınmalıdır. İlk derlemenin İngilizce kılavuzu eski davranışı da
anlatır.

**Dataset → Open Labeled Output Folder** ile gerçek hedef dizini aç.

```text
datasets/working/labeled-output/<dataset-id>/
  images/<id>.jpg
  labels/<id>.txt
  metadata/<id>.json
```

Aynı kimlikli üç dosyayı kontrol et. Pozitif etiketlerde her satır bir
sınıf kimliği ve normalleştirilmiş koordinat çiftleri içerir. Çizimlerin
sürüm geçmişi çalışma alanındaki `annotations/desktop-review/` altında
saklanır.

| Ekran mesajı | Anlamı ve sonraki adım |
|---|---|
| Saved ✓ — Output updated | Çıktı yazıldı. JPG ve TXT eşleşmesini kontrol et. |
| Saved — Output already current | Önceki çıktı doğrulandı. Aynı görüntü için ikinci kopya gerekmez. |
| TXT bekliyor / Output pending | Durum satırındaki nedeni oku. Sınıf eşlemesini, yarım çizimi ve silinen nesneleri kontrol et. Düzelttikten sonra tekrar kaydet. |
| Save failed | Yazma izni ve hedef klasörünü kontrol et. Sorunu giderip Retry Save kullan. |

**İlk açılış testi** için ayrı bir deneme klasöründe bilinen bir çukur,
bir kasis ve bir temiz yol görüntüsü kullan. Sınıf kimliklerini ve boş
TXT'yi doğrula. Uygulamayı kapatıp Resume ile yeniden aç. Aynı görüntüyü
tekrar kaydettiğinde dosya sayısının artmadığını kontrol et.

## 4. Sürüm ve dağıtım kaydı

- Kaynak alt modülü `57d32c8` commitinde, v1.5.1 sürümünde sabit.
  ZIP'teki 1.5.3 yerel değişiklikler içerir. Bu alt modülü tek başına
  derlemek aynı paketi üretmez.
- `build-metadata.json` ilk derlemeyi tanımlar. `release-files.json`
  yayımlanan 223 uygulama dosyasının boyut ve SHA-256 kayıtlarını içerir.
  Düzeltilmiş `app/LukkoTumboAnnotator.dll` dosyasının SHA-256 değeri
  `3b3d2340e9049526effa6e838bacae9e14190436443eb0a2f32b76dd3087f1f0`.
- Yayımlanan kopyada `LukkoTumbo.Core.dll` içindeki kişisel derleme
  dizini, hata ayıklama kaydında yalnızca PDB dosya adı kalacak şekilde
  temizlendi. İlgili dosya özeti yenilendi. Bu nedenle ZIP'in özeti
  yerel orijinalden farklı. Ana EXE ve kayıt düzeltmesi DLL'si aynı.
- 19 Aralık 2026 tarihinde ekip, bu paketin herkese açık Detector dalında
  yayımlanmasına yetkisi olduğunu teyit etti. İlk derleme notları ve
  üçüncü taraf bildirimleri korundu. Bu teyit proje verilerini kapsamaz.

Kullanıcı çalışma klasörünü veya çıktı ZIP'lerini Git'e ekleme.
[Özel ekip teslimi](TEAM_ANNOTATION_GUIDE.md) için ayrı çalışma alanını
ve dosya özetlerini koru.
