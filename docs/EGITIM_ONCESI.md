# Eğitim öncesi teslim · Grup 16

**19 Aralık 2026 · CMSE 473 · LukkoTumbo Detector**

| İhtiyaç | Başlangıç noktası |
|---|---|
| Diğer bilgisayarda güncel etiketleyiciyi açmak | [Annotator 1.5.3 kurulumu ve Ctrl+S v2](ANNOTATOR_1_5_3.md) |
| Yapılan veri hazırlığını incelemek | [D1 ve D3.1 araçları](../scripts/pretraining/Araclar/) ve aşağıdaki akış |
| Onaylı veriyle eğitim ortamı hazırlamak | Özel `LukkoTumbo_D3_RTX4050.zip` içindeki `00_BURADAN_BASLA.md` |
| Proje ilerlemesini görmek | [Aşama kaydı](FINAL_DEMO_PLAN.md) |

## Kararlar ve sonuçlar

1. **Birleştirme.** Orijinal beş teslim ZIP'i korundu. JPG, TXT ve
   metadata kayıtları kimlik ve SHA-256 ile eşleştirildi. Eksik çukur
   arşivinin yerine tamamlanan sürüm kullanıldı. Aynı görüntüde çelişen
   etiketler için 73 kaynak seçimi korundu.
2. **Kaynak seçimi.** 50 örneklik inceleme sonrasında `labels.zip`
   kaynağının tamamı dışarıda bırakıldı. Diğer kaynaklarda dikdörtgen
   maskeler korundu. Şekle göre eleme yapan v4 denemesi geçersizdir.
3. **Sahne ayrımı.** Hedef %70 / %15 / %15. Tartışılan 49 görüntü
   korundu. Bilinen ilişkili kareler ve ayna adayları aynı bölümde kaldı.
   Negatifler eğitimde bir gündüz, doğrulamada bir gece serisinde yoğun.
   Doğrulamanın %43,1'i negatif. Bu dağılım genelleme için bir sınırlama.
4. **Kalite.** 67 öncelikli kayıt ve 10 takip kararı işlendi. 16 dışarıda,
   18 beklemede. 917 eski işaretin 840'ı yeniden çizim, 77'si silme ve
   kalan nesne teyidi geçmişine bağlıydı. Son altı düzeltme yalnızca altı
   test etiketini değiştirdi. Özgün kayıtlar korundu.
5. **Kabul.** Ayrı kalite kararı bulunan 71 pozitif ile diğer 2.546
   pozitifin son maskeleri için ekip, insan incelemesini ve kabulü
   teyit etti. 564 negatifin açık kaynak teyidi doğrulandı. Tek bölümler
   arası dHash adayı farklı iki sahne olarak doğrulandı. Yalnızca bu
   dosya çifti için uzaklık 4 kararı geçerli. Genel eşik değiştirilmedi.
6. **Teslim.** Yeni özel sürüm `v7-g16-20261219`. Koordinatlar sekiz
   ondalık biçiminde yazıldı. 4.498 maske geometri denetimini geçti.
   Kayıtlı grup çakışması ve birebir RGB kopyası bulunmadı. Kaynağı
   bilinmeyen kayıtların tamamında sahne bağımsızlığı kanıtlanamaz.

| Bölüm | Görüntü | Grup | Negatif | Çukur maskesi | Kasis maskesi |
|---|---:|---:|---:|---:|---:|
| Eğitim | 2.227 | 475 | 295 | 1.591 | 1.533 |
| Doğrulama | 478 | 101 | 206 | 408 | 164 |
| Bağımsız test | 476 | 160 | 63 | 463 | 339 |
| Toplam | 3.181 | 736 | 564 | 2.462 | 2.036 |

Aktarılan 2.705 eğitim ve doğrulama çiftinin tam sürümle eşleşmesi
kontrol edildi. 476 test çifti kaynak bilgisayarda. Model ve eşik
seçiminde test kullanılmayacak. Bu dal model eğitimi veya başarı
ölçümü bildirmiyor.

## Araçların kapsamı

Bu klasör, belirli veri sürümlerinde kullanılan hazırlık betiklerini
ve inceleme sayfalarını üreten şablonları saklar. **Normal Annotator
kullanımı ve ASUS kurulumu için bunları çalıştırmak gerekmez.** Özel
girdiler, kayıtlar ve insan kararları olmadan tam akış tekrarlanamaz.

| Aşama | Başlıca dosyalar |
|---|---|
| ZIP doğrulama, birleştirme | [birlestir.py](../scripts/pretraining/Araclar/birlestir.py), [dogrula.py](../scripts/pretraining/Araclar/dogrula.py) |
| Çakışmalar ve kaynak seçimi | [kararlari_uygula.py](../scripts/pretraining/Araclar/kararlari_uygula.py), [ornek50.py](../scripts/pretraining/Araclar/ornek50.py), [v5_aday.py](../scripts/pretraining/Araclar/v5_aday.py) |
| Sahne ve bölüm incelemesi | [negatif_sahne.py](../scripts/pretraining/Araclar/negatif_sahne.py), [pozitif_tara.py](../scripts/pretraining/Araclar/pozitif_tara.py), [sahne_senaryosu.py](../scripts/pretraining/Araclar/sahne_senaryosu.py) |
| Kalite ve kayıt geçmişi | [kalite_tara.py](../scripts/pretraining/Araclar/kalite_tara.py), [veri_v6.py](../scripts/pretraining/Araclar/veri_v6.py), [isaret_917.py](../scripts/pretraining/Araclar/isaret_917.py) |
| Son düzeltmeler ve özel sürüm | [son6.py](../scripts/pretraining/Araclar/son6.py), [veri_v7.py](../scripts/pretraining/Araclar/veri_v7.py), [d3_1_denetim.py](../scripts/pretraining/Araclar/d3_1_denetim.py), [d3_surumu.py](../scripts/pretraining/Araclar/d3_surumu.py) |
| Son doğrulama | [d3_tam_kontrol.py](../scripts/pretraining/Araclar/d3_tam_kontrol.py), [d3_dogrula.py](../scripts/pretraining/Araclar/d3_dogrula.py) |

Özel yeniden üretim için kaynak kopyalarını ve kararları Git dışında
tut. Betiklerin beklediği çalışma kökü, `Araclar`, `Girdi_Kopyalari`,
`Veri_v2` ile sonraki sürüm klasörlerinin aynı düzeyde bulunduğu özel
çalışma alanıdır. İnceleme sayfaları ve girdi yolları sürüme özgüdür.
Bazı betikler doğrudan çalıştırıldığında dosya üretir. Toplu olarak
içe aktarma. Özgünlerin üzerinde çalıştırma. Python 3.11, Pillow,
NumPy ve OpenCV kullanıldı. Doğrulama ifadeleri için Python optimizasyonu
kapalı kalmalı.

Bu paylaşımda kişisel Annotator yolu yerine `Annotator_Data` adlı yerel
kopya beklenir. Kabulü yeniden üretmek için özel `team_review.json`
kaydı ve sabit SHA-256 eşleşmesi gereklidir. Betikler yeni veri için
onay oluşturmaz. ZIP hazırlama ve eğitim çalıştırma ayrı makineye
özgü adımlardır. Ham teslimler, deneme çıktıları, kişisel yollar, test
görüntüleri ve ekip kararlarının içeriği bu dalda paylaşılmaz.
