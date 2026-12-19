"""Keep v2 choices separate from new v3 quality notes."""
from pathlib import Path
src=Path('Veri_v2/INCELE.html').read_text('utf-8')
for a,b in [
 ('D1 · Etiket inceleme','D1 · Veri v3 · 73 karar uygulandı'),
 ('Kararları aç','V3 notlarını aç'),('Kararları indir','V3 notlarını indir'),
 ("conflict:'Etiket çelişkisi'","chosen:'Seçim uygulandı'"),
 ("['conflict','Çelişen çizimler']","['chosen','Uygulanan seçimler']"),
 (",['merged','Birleştirilenler'],['review','Ayrılanlar']",""),
 ("f==='mixed'?'pos'","['mixed','chosen'].includes(f)?'pos'"),
 ("' seçim';","' yeni not';"),
 ("03_Kayitlar/inceleme.csv","03_Kayitlar/uygulanan_kararlar.csv"),('inceleme listesi','uygulanan kararlar'),
 ("'D1-review-1'","'D1-v3-notes-1'"),("'D1-kararlar-'","'D1-v3-notlar-'"),
 ('<strong>Kararlar yalnızca bu sekmede tutulur.</strong>', '<strong>Önceki 73 karar veri dosyalarına uygulandı.</strong> Bu sayfada yalnızca yeni inceleme notları tutulur.'),
 ("'Seçim güncellendi. Kapatmadan önce kararları indirin.'","'Yeni not güncellendi. Kapatmadan önce notları indirin.'"),
 ('karar dosyasını','not dosyasını'),('Bu karar dosyası','Bu not dosyası'),('Kararlar açıldı.','Notlar açıldı.'),
 ("'Düzeltme işareti'","'Kaynakta düzeltme işareti'"),
 ("'Düzeltme işaretli'","'Kaynakta düzeltme işaretli'"),
 ("'Seçimi kaldır'","'Yeni notu kaldır'")]:
    if a not in src:raise ValueError(a)
    src=src.replace(a,b)
with Path('Veri_v3/INCELE.html').open('x',encoding='utf-8') as f:f.write(src)
