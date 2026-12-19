# RTX 4050 bilgisayarındaki Codex için ilk oturum

> **Güncel paket** — `LukkoTumbo_D3_RTX4050.zip` içindeki
> `00_BURADAN_BASLA.md` ve `AGENTS.md` dosyalarını kullan. Kurulum
> ve denetim için gereken dosyalar yeni paketin içinde. Ayrı Git klonu
> veya Annotator gerekmiyor. Aşağıdaki talimatlar yalnızca eski ADAY
> sürümünün tarihsel kaydıdır.

## Yeni sohbete yapıştırılacak mesaj

> LukkoTumbo Detector projesinde D3.1’den devam ediyoruz. Önce bu paketteki
> 00_BURADAN_BASLA.md, docs/RTX4050_DEVIR.md, docs/RTX4050_AJAN.md ve
> docs/D3_EGITIM_PLANI.md belgelerini oku. İlk görev yalnızca özel paketin
> bütünlüğünü, mevcut bağımsız develop/final-demo çalışma kopyasını ve
> ASUS’taki GPU ortamını kontrol etmek. Mevcut proje ortamı varsa CUDA
> matris testini yap. Hazır olanları, eksikleri ve bir sonraki tek adımı
> Türkçe bildir. Kurulum, Git değişikliği, indirme, veri yükleme, eğitim
> veya test değerlendirmesi başlatma. main’e, eski M1’e ve özgünlere dokunma.

## 1 · Önce paketi kontrol et

Bu klasör bir devir paketidir. Git çalışma kopyası ayrı tutulur.
ZIP’le gelen `.sha256` dosyasındaki değeri transfer sonrası karşılaştır.
ZIP dosyası ve özet dosyası aynı klasördeyken PowerShell’de şu kontrol
kullanılabilir. Değer uyuşmazsa arşivi açma.

```powershell
$zip = 'CMSE473_RTX4050_ADAY.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw).Trim() -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) {
    throw 'ZIP SHA-256 uyusmuyor'
}
```

Arşivi yeni, boş, kısa yollu bir özel klasöre aç. Açılmış klasörde
`KONTROL.ps1` metnini incele. Yalnızca paketi okuyan bu betiği o
klasörden `& .\KONTROL.ps1` ile çalıştır. Betik engellenirse güvenlik
politikasını değiştirme. Aynı kontrolleri PowerShell’in okuma komutlarıyla
yap. 2.227 train, 478 val, toplam 2.705 JPG/TXT çifti, 501 negatif,
3.696 maske, 576 grup ve sıfır test dosyası beklenir. Bu aşamadaki
başarı eğitim onayı anlamına gelmez.

## 2 · Çalışma kopyasını tanı

Kaynak depo [furkanisanci/lukkotumbo-detector](https://github.com/furkanisanci/lukkotumbo-detector).
Proje komutlarını yalnızca bağımsız Detector kökünde çalıştır. Önce
`AGENTS.md`, `ISOLATED_USAGE.md`, `.isolation/portable/README.md` ve
`docs/FINAL_DEMO_PLAN.md` dosyalarını oku. ZIP’teki 19 Aralık oturum
notları uzak daldan daha yeni olabilir. Farkları raporla. Dosya ezme.

```powershell
git status --short --branch
git rev-parse HEAD
git branch --show-current
git ls-files -- models/yolo26n-seg.pt
Test-Path -LiteralPath .\.venv\Scripts\python.exe
nvidia-smi --query-gpu=name,driver_version,memory.total,memory.free --format=csv
Get-PSDrive -PSProvider FileSystem | Select-Object Name,Free
```

Beklenen dal `develop/final-demo`. Intel makinedeki referans commit
`b6b5fa63590f476278128fa14308a845cf7a60cc`. Başka sürüm, kirli çalışma
alanı veya yanlış depo varsa farkı açıkla. Otomatik pull, reset, checkout,
commit, push ya da birleştirme yapma. Bağımsız kopya yoksa yine GPU ve
paket kontrollerini tamamla. **Aşağıdaki kurulum yalnızca kullanıcı yeni
kopyaya ve indirmeye izin verdikten sonra** uygulanır.

- Yeni, boş hedefe `git clone --branch develop/final-demo --single-branch https://github.com/furkanisanci/lukkotumbo-detector.git`
  ile bağımsız kopya alınabilir. Klasör zaten varsa üzerine klonlama.
  Annotator alt modülünün kurulması eğitim için gerekli değil.
- Yeni kopya kökünde `.venv` yoksa kurulum betiğini incele.
  `& .\.isolation\portable\create_environment.ps1` yerel Python ve kilitli
  bağımlılıkları indirir. Mevcut ortamın üzerine çalıştırma. Eski M1
  projesinin sanal ortamını, ağırlıklarını, ayarlarını veya önbelleğini
  kullanma. Sistem sürücüsünü, CUDA Toolkit’i ve genel Python’u değiştirme.

## 3 · Hazır ortamda eğitimsiz kontrol

Bağımsız kökte önceden kurulu ve doğru projeye ait ortam varsa şu
kontrolleri yap. Yeni kurulum yapılmışsa aynı kontrolleri tekrarla.
Başarısız bir adımda sonraki bağımlı adıma geçme.

```powershell
$ErrorActionPreference = 'Stop'
$pt = Get-Item -LiteralPath .\models\yolo26n-seg.pt
$digest = (Get-FileHash -LiteralPath $pt.FullName -Algorithm SHA256).Hash
if ($pt.Length -ne 6719965 -or $digest -ne '361fbfabab285c3237700b6bb91d7ecfa602cd945fffda8dbe1242829b71e73f') {
    throw 'Baslangic agirligi beklenen dosyayla eslesmiyor'
}
$py = '.\.venv\Scripts\python.exe'
& $py -B .\.isolation\portable\check_lock.py
if ($LASTEXITCODE -ne 0) { throw 'Paket kilidi uyusmuyor' }
@'
from pathlib import Path
import sys
import sitecustomize
root = Path.cwd().resolve()
if not Path(sitecustomize.__file__).resolve().is_relative_to(root / ".venv"):
    raise SystemExit("Local guard missing")
import torch
from importlib.metadata import version
print(sys.version, torch.__version__, torch.version.cuda, version("ultralytics"))
if not torch.cuda.is_available():
    raise SystemExit("CUDA unavailable")
print(torch.cuda.get_device_name(0), torch.cuda.mem_get_info(0))
x = torch.ones((64,64), device="cuda:0")
value = (x @ x)[0,0].item()
torch.cuda.synchronize()
if value != 64:
    raise SystemExit("GPU result mismatch")
print("CUDA matmul OK")
'@ | & $py -B -
if ($LASTEXITCODE -ne 0) { throw 'CUDA kontrolu basarisiz' }
```

Hedef Windows 11, RTX 4050 Laptop, yaklaşık 6 GB ayrılmış VRAM.
Kilitli sürümler Python 3.11.17, PyTorch 2.7.1+cu126, torchvision
0.22.1+cu126 ve Ultralytics 8.4.158. Eski M1 kaydı yalnızca geçmiş
kanıttır. Bugünkü sürücüyü ve boş belleği ölç. CPU’ya sessiz geçiş yapma.
Bu komutlar eğitim yapmaz ve modele görüntü vermez.

## 4 · İlk oturumu burada bitir

Kısa bir durum raporu ver. Paket bütünlüğü ve sayımlar, dal ve commit,
çalışma alanındaki değişiklikler, GPU ve boş VRAM, disk, bağımlılık kilidi,
CUDA testi ve başlangıç ağırlığı özetini ayrı satırlarda belirt.
Yapılamayan doğrulamalara “kontrol edilmedi” yaz. Kullanıcıdan istenen
bir sonraki tek kararı açıkla. Test verisini isteme.

## 5 · Sonraki oturumlar için sınırlar

- Bu aday paket kaynak JPG/TXT çiftlerinden oluşur. `training_approval=False`.
  CSV’yi onaylı manifeste dönüştürme. Kaynak ekipteki D3.1 inceleme
  kanıtları ve tam sürüm doğrulaması bekleniyor. `scripts/validate_dataset.py`
  üç bölümü de ister. İki bölümlü pakette çalıştırarak onay üretme.
- Tam sürüm doğrulandıktan sonra yalnızca onaylı train/val dosyalarını
  ve dosya özetlerini yeni, Git dışı `datasets/processed/` dizinine
  al. Kaynak bilgisayarın YAML yolunu ve eski çalıştırma kayıtlarını
  kullanma. Geçen tam rapor özetini ve onaylı alt küme özetlerini kontrol et.
- Mevcut `scripts/train.py` M1’e özeldir. D3 için ayrı giriş noktası
  hazırlanacak. Her koşu yeni dizinde başlar. İlk pilotta test yolu yok.
  `scripts/evaluate.py` tam sürüm ister ve varsayılan olarak testi seçer.
  İki bölümlü ASUS kopyası için yeni D3 kodunda doğrulamayı açıkça
  `split="val"` ile sınırla. [Planı](D3_EGITIM_PLANI.md) izle.
- Sadece kullanıcı çalıştırma izni verince pilot başlat. Ağırlık, veri
  veya sonuç yayımlama. Pilot sonrasında 2. ve 3. epoch sürelerini, tepe
  GPU belleğini, uyarıları, sınıf sayımlarını ve önerilen süreyi raporla.
