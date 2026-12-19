# LukkoTumbo Detector · ASUS’a devir özeti

> **19 Aralık son güncelleme** — Bu sayfadaki eski ADAY paketinin yerini
> `LukkoTumbo_D3_RTX4050.zip` aldı. Grup 16 tüm maskeleri ve iki gece
> karesinin farklı sahneler olduğunu teyit etti. Yeni özel kopyadaki
> `00_BURADAN_BASLA.md`, `AGENTS.md` ve `docs/DEVIR.md` günceldir.
> Aşağıdaki ilk devir notları karar geçmişi olarak korunmuştur.

**19 Aralık 2026 · CMSE 473 · Grup 16 · Fall 2026–2027**

Eğitim henüz başlamadı. ASUS’ta ilk iş paket bütünlüğünü, doğru Git dalını
ve CUDA’yı kontrol etmek. [Ajan yönlendirmesi](RTX4050_AJAN.md) ilk oturumun
adımlarını, [eğitim planı](D3_EGITIM_PLANI.md) sonraki aşamaları anlatıyor.

## Proje ve iş bölümü

Amaç, görüntülerde çukur ve kasisleri iki ayrı sınıfta **örnek segmentasyonu**
ile bulmak. Sunumda kullanıcı bir yol görüntüsü açacak, maske ile güven
puanını görecek. Çalışırsa kısa video ve olay kaydı da gösterilecek.
Referanslar Figma tasarımı ve CMSE473 Group16 LukkoTumbo Final Report v0.4.
Projeyi mevcut [Detector deposunda](https://github.com/furkanisanci/lukkotumbo-detector)
sürdürüyoruz. Yeni depo açılmayacak. `main` korunuyor.

| Karar | Durum |
|---|---|
| D0 | `develop/final-demo` dalı oluşturuldu. Kaynak bilgisayardaki HEAD `b6b5fa63590f476278128fa14308a845cf7a60cc`. |
| D1 | Özel `Veri_v7` kopyasıyla veri hazırlığı kapandı. Orijinaller korunuyor. |
| D2 | Intel makinede görüntü ve MP4 önizlemesi, ayarlar, başlat/durdur ve hata mesajları. Mevcut dalda çalışan bir arayüz henüz doğrulanmadı. |
| D3.1 | Bağımsız bütünlük ve kaynak kontrolü yapıldı. Eğitim onayı, tam sürüm doğrulaması ve ASUS ortam kontrolü açık. |
| D3.2–4 | Önce izinli pilot, sonra süreye göre ana koşu, doğrulamada seçim ve bir kez test. |
| D4–6 | Uygulamaya bağlama, test, prova, video ve teslim. İki kişi geliştirme yapabilecek şekilde planlandı. |

**Yerel değişiklikler önemli.** Yeni plan ve devir belgeleri henüz
commit edilmedi. GitHub’daki dal tek başına bu oturumun son durumunu
içermeyebilir. ZIP’teki belgeleri başvuru kopyası olarak kullan.
[Genel proje kaydındaki](FINAL_DEMO_PLAN.md) eski adayları ve önceki
Colab önerisini geçmiş olarak oku. Daha yeni ekip çalışmasını ezme.

## D1’de nasıl karar verdik?

1. Beş Annotator çıktısını özgün ZIP’lere dokunmadan özel bir alanda
   birleştirdik. Eksik ilk çukur paketi yerine tamamlanan sürüm kullanıldı.
   Çakışan etiketlerde 73 seçim korundu. Annotator’ın depodaki V1.5.1
   sabitlemesi ve yerel V1.5.3 kayıt düzeltmesi farklı. Eğitime hazırlık
   için eski Annotator ile tekrar dışa aktarma yapma.
2. Kullanıcı incelemesinden sonra C kaynağının tamamı (`labels.zip`)
   dışarıda kaldı. A, B, D ve E’nin seçili etiketleri kullanıldı.
   Dikdörtgen şekli tek başına eleme gerekçesi değil. Son sürümde 423
   karede 452 dikdörtgen var. Eski şekil filtresini geri getirme.
3. Bölümler yaklaşık %70/%15/%15. 49 tartışmalı kare korundu. Bilinen
   sahne grupları bölünmedi. Aynalanmış ve şüpheli eşleri ayrı bölümlere
   dağıtma. Negatiflerde ışık koşulları dengesiz. Eğitimdeki 295 negatif
   tek gündüz serisinden, doğrulamadaki 206 negatif tek gece serisinden.
4. 67 öncelikli kalite kararı ve 10 takip kararı işlendi. 16 numaralı
   kayıt dışarıda, 18 beklemede. 917 eski işaretin 840’ı yeniden çizim,
   77’si silme ve kalan nesneleri teyit geçmişiyle bağlantılı. Bunlar
   otomatik eleme nedeni sayılmadı. Son altı düzeltme yalnızca altı test
   etiketini değiştirdi. Bölünmüş görünür parçalar ayrı örnek sayılabilir.
5. Bağımsız denetimde 736 grup bölümler arasında ayrık. RGB kopyası yok.
   564 negatifin kaynak teyidi ve 71 pozitifin özel kalite kararı eşleşti.
   2.546 pozitif için ayrıca kabul kanıtı eşleştirilmeli. Hazır çizimleri
   baştan yapma. Önce ekip kayıtlarını incele. Hiçbir kayda otomatik
   eğitim onayı verilmedi.

| Bölüm | Kare | Grup | Negatif | Çukur maskesi | Kasis maskesi |
|---|---:|---:|---:|---:|---:|
| train | 2.227 | 475 | 295 | 1.591 | 1.533 |
| val | 478 | 101 | 206 | 408 | 164 |
| test | 476 | 160 | 63 | 463 | 339 |
| Toplam | 3.181 | 736 | 564 | 2.462 | 2.036 |

Sınıf sırası `0 pothole`, `1 speed_bump`. Özgün envanter SHA-256 değeri
`1bb2bbe26c5bd45de0994ce0a98a79bfe3765bd55f2aa2a152d1618ed52c6db6`.
Özel paket yalnızca 2.705 train/val çifti içeriyor. 476 test görüntüsü
ve etiketleri, tam inceleme taslağı, orijinaller ve kişisel yollar
kaynak bilgisayarda. Paketteki CSV bir kontrol listesi. Onaylı
`manifest.json` veya çalıştırılabilir eğitim ortamı yok.

## İki bilgisayar arasında çalışma

**Intel** özgün kayıtlar ve tam sürüm doğrulamasından sorumlu. D2
paralel ilerleyebilir. **ASUS** Ryzen 7 7735HS, RTX 4050 Laptop ve 16 GB
RAM ile eğitim için ilk tercih. Bu cihazda eski bir M1 kopyası varsa
koru. M1 denemesi genel COCO8-seg verisiydi. Projeye ait doğrulanmış
yol ağırlığı henüz yok. Eski deneyleri sürdürme.

Pilot ve ana koşu farklı dizinlerde olacak. Eğitim tamamlanınca seçilen
ağırlığın SHA-256 değerini, sınıf sırasını, yapılandırmayı, veri sürümünü,
doğrulama sonuçlarını ve çalışma eşiğini kaydet. Test bu kararlar
sabitlendikten sonra açılacak. Ölçülen donanımı, gecikmeyi ve FPS’yi
kaydet. Yerel eğitim gerçekleşirse rapor v0.4’teki Colab çizimi ile
uygulama ortamı arasındaki farkı rapora ve sunuma işle.

## Sunum hedefi

19 Aralık’ta önce bağımsız bir çukur, bir kasis ve bir temiz yol fotoğrafı
denensin. Zaman kalırsa MP4 işleme ve olay kaydı gösterilsin. Video yavaşsa
çevrimdışı işlenmiş kaydı bu şekilde tanıt. Yol modeli hazır değilse
çalışan Annotator, doğrulama ve önizleme gösterilebilir. Gerçek etiketi
model çıktısı gibi sunma. 15 FPS ve 150 ms henüz ölçülmemiş hedefler.

20 Aralık’ta prova ve 15 dakikalık kayıt, 21 Aralık’ta son teslim hedefi
var. Üç kişi için kişi başına 3–4 dakika konuşma ve yaklaşık 3 dakika
ortak demo planlandı. Kullanım, algoritma, gerçek kütüphaneler, testler
ve uygulanan proje yönetimi araçlarının kanıtları yer almalı. Teslimi
ekip lideri yapar. Geliştirme planı dersin katılım kuralını değiştirmez.
