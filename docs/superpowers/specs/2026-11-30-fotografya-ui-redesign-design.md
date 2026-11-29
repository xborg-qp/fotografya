# Fotografya arayüz yeniden tasarımı

Tarih: 2026-11-30

## Niyet ve neden

Kullanıcı mevcut arayüzü “çok kötü” olarak nitelendirdi ve iki somut sorun bildirdi:

1. Tam Tara’da ~34 benzer görsel gösterildiğinde ızgara pencereyi taşırıyor, en alttaki dört karar düğmesi görünmüyor.
2. Tarama/onay sırasında kullanıcıya yeterli geri bildirim verilmiyor; meşgul durum, ilerleme ve satır içi onay mesajları yok.

İstenen sonuç: aynı taşınabilir masaüstü uygulaması, daha iyi görünen, kalabalık gruplarda kullanılabilir ve durumunu kullanıcıya anlatan bir arayüzle devam etmeli. En önemli kalem tasarım iyileştirmesi; skill kütüphanesi kurulumu bu tasarımın uygulanmasına yardımcı olacak.

## Hedefler

- Grup inceleme ekranı 34+ görselde de çalışır: görseller kaydırılabilir alanın içinde, dört karar düğmesi her zaman görünür.
- Uygulama, Tk/ttk’nın varsayılan “gri kutu” görünümünden çıkar; tutarlı bir renk, tipografi ve boşluk sistemi olur.
- Uzun işlerde meşgul durumu ve ilerleme çubuğu görünür; işlem sonucu satır içi mesajlarla bildirilir. Hatalar pencerede gösterilmeye devam eder.
- Mevcut davranış, callback imzaları, Türkçe düğme metinleri ve testler korunur.
- Tasarım yönergeleri için projeye özel bir skill kütüphanesi kurulur; uygulama çalışma zamanına yeni bağımlılık girmez.

## Hedef dışı

- Yeni UI toolkit’i (CustomTkinter, PyQt, web/ Electron) veya yerel web arayüzü.
- Windows `.exe` sarmalayıcı, `.deb` paketi, Başlat menüsü kurulumu.
- Tarama/hash/eşleştirme/mover/session mantığında değişiklik.
- Dosya başına yüzde ilerleme; mevcut scanner API’si bunu raporlamıyor.
- Release paketinin içerik/artifakt listesini değiştirmek.

## Anti-hedefler

- Mevcut testleri kıracak yapısal değişiklik: başlangıç ekranındaki üç eylem düğmesi döndürülen frame’in doğrudan çocuğu olmalı; grup ekranındaki düğme metinleri birebir aynı kalmalı; `_fotografya_path` özniteliği korunmalı.
- Karar anahtarlarını, journal biçimini veya `fazlalıklar` yapısını değiştirmek.
- Skill dosyalarını release paketine sokmak.

## Kısıtlar

- Python 3.12 taşınabilir runtime; Tkinter/ttk ve Pillow zaten var. Yeni pip paketi yok.
- Release whitelist’i `app/`, `runtime/`, başlatıcı ve `README.md`; `.opencode/` pakete girmez.
- Tk çağrıları yalnızca ana thread’de; worker thread kuyruk üzerinden sonuç döndürür.
- Başlangıç ekranı testi `frame.winfo_children()` içinde üç düğmeyi arar; grup testi widget ağacında düğmeleri metinle bulur ve `ilerleme kaydedildi`, `3 / 8 grup` metinlerini bekler.

## Yaklaşımlar

1. **Mevcut Tk/ttk arayüzünü yeniden tasarla — seçildi.** `clam` temasını temel alıp özel renk/font stilleri uygula; kaydırılabilir grup ızgarası, kalıcı alt aksiyon çubuğu, kalıcı durum çubuğu ve satır içi bildirimler ekle. Yeni bağımlılık yok, release aynı kalır, risk en düşük.
2. **Tema kütüphanesi ekle.** `customtkinter` veya benzeri bir paket taşınabilir runtime’a eklenir; görünüm daha modern olur ama paket büyür, Windows/Linux doğrulaması ve bootstrap değişikliği gerekir.
3. **Yerel web arayüzü.** Tarayıcıda modern UI; mevcut masaüstü dağıtım modeli ve “klasörü aç, başlat” akışıyla çelişir.

1. yaklaşım seçildi; çünkü kullanıcıyı engelleyen somun sorunların tamamı mevcut Tk yapısı içinde çözülebiliyor ve dağıtım modeli korunuyor.

## Skill kütüphanesi

- Kaynak: `anthropics/skills` — 2026-11-30 itibarıyla **202.317 yıldız**; adaylar arasında en yüksek yıldızlı tasarım skill kütüphanesi. (`obra/superpowers` 329.862 yıldızlı ama genel ajan skill’i; tasarım kütüphanesi değil. `rohitg00/awesome-claude-design` 1.251, `superdesigndev/superdesign-skill` 1.100.)
- Kurulacak skill: `frontend-design` (SKILL.md + LICENSE.txt), yalnızca bu depoda `.opencode/skills/frontend-design/`.
- Kütüphanenin tamamı kopyalanmayacak; ilgisiz `docx`, `pdf`, `xlsx` vb. skill’ler projeye eklenmeyecek.
- Kurulum, tasarım onaylandıktan sonra yapılacak; bu yüzden henüz dosya kopyalanmadı.

## Tasarım kararları (builder bunları değiştirmeden uygular)

### Görsel kimlik — “karanlık oda / kontakt tablosu”

Aydınlık bir ofis uygulaması değil, fotoğrafçının çalıştığı sakin bir karanlık oda. Tek vurgu rengi seçim/ilerleme için kullanılır; onaylanmış dosyalar ayrı bir yumuşak yeşille işaretlenir. Renkler yalnızca anlam taşır; dekorasyon için kullanılmaz.

Tokenlar (TTL: ttk `clam` teması üzerinde):

| Token | Hex | Kullanım |
|---|---|---|
| `bg` | `#171A1F` | pencere zemini |
| `panel` | `#20252C` | kart/alt panel zemini |
| `border` | `#39414C` | ayırıcılar, kenarlıklar |
| `text` | `#ECEFF1` | birincil metin |
| `muted` | `#9AA5B1` | ikincil metin, ipuçları |
| `accent` | `#6FB3A8` | seçim, ilerleme, birincil eylem |
| `success` | `#9BC98A` | onaylanmış alt grup |

Tipografi: tek aile, platforma göre `"Segoe UI"` / `"DejaVu Sans"` / `"Helvetica"`; başlık 16 bold, bölüm 11 bold, gövde 10, küçük 9. Özel font dosyası eklenmez. Tüm metinler sentence case; ALL CAPS etiket yok.

Düzen: üstte uygulama adı ve kısa açıklama, ortada içerik, altta kalıcı durum çubuğu. İçerik sol hizalı; geniş ekranlarda ızgara ortalanmaz, kullanılabilir alanı doldurur.

### Ortak uygulama kabuğu (`app/main.py`)

- `App`, kök pencere içinde bir kalıcı `content` frame ve bir kalıcı durum çubuğu oluşturur. `_clear()` yalnızca `content` çocuklarını temizler; durum çubuğu ekranlar arasında kalır.
- Durum çubuğu: solda durum metni (`Hazır`, `Taranıyor…`, `Kaydediliyor…`, `Tamamlandı`, `Hata`), sağda belirsiz (`indeterminate`) `ttk.Progressbar`.
- `_run()` işi başlatınca durum çubuğuna `Taranıyor…` veya `Kaydediliyor…` yazar ve ilerleme çubuğunu başlatır; işlemi başlatan ekranın ilgili kontrolleri devre dışı kalır: başlangıçtaki üç eylem düğmesi, grup ekranındaki önizlemeler ve dört karar düğmesi. Meşgul mesajı kullanıcı tıklamasını beklemeden görünür; ikinci bir tıklama gelirse kısa satır içi uyarı verilir.
- Grup onayında hata olursa App hata penceresini gösterir ve o kümeyi oturumdan yeniden kurar; böylece iyimser (optimistic) arayüz durumu gerçek kayıtla senkronize olur.
- Pencere minimum boyutu 860×600; başlık `Fotografya`.
- Uygulamanın kendi Toplevel pencereleri (`Kaldığın yerden devam et / Baştan tara` sorusu ve oturum seçici) aynı ttk temasıyla stillendirilir. Dosya seçici ve sistem hata pencereleri OS’e ait olduğu için native kalır; bunlar için tutarlılık iddiası yapılmaz.

### Başlangıç ekranı (`app/ui/start_view.py`)

- Aynı üç eylem düğmesi ve aynı callback imzaları korunur.
- Düğmeler `frame`’in doğrudan çocuğu olmaya devam eder; görsel kartlar etiketlerle oluşturulur, düğmeler nested frame’e taşınmaz.
- `Hızlı Ayır` ve `Tam Tara` yan yana, her birinin altında ne yaptığını anlatan birer satır; `Kaldığın yerden devam et` altta, kayıtlı oturum varsa aktif.

### Sonuç ekranı (`app/ui/result_view.py`)

- Taranan/grup/taşınan sayıları üç ayrı, okunaklı kutuda gösterilir.
- `fazlalıklar` özeti korunur; kararsızlar ve okunamayanlar listeleri uzunsa kaydırılabilir bir alanda gösterilir, `wraplength` ile sınırlı etikete mahkûm değildir.
- “Hiçbir dosya silinmedi” mesajı görünür kalır; ana ekrana dön düğmesi korunur.

### Grup inceleme ekranı (`app/ui/group_view.py`)

- `header` (grip/progress) ve `counter` sabit üstte; `actions` sabit altta; ikisi arasında kaydırılabilir canvas alanı.
- Canvas + iç frame + dikey scrollbar; iç frame’in `<Configure>` olayında `scrollregion` güncellenir. Linux `<Button-4>/<Button-5>` ve Windows `<MouseWheel>` bağları canvas ve çocuklarına uygulanır.
- Thumbnail boyutu 140→128 px, düğme genişliği 16; 4 sütun korunur. 34 görsel ~9 satır olur ve kaydırılabilir.
- Dört düğmenin metni birebir korunur: `Hepsi aynı`, `Seçili olanları grup olarak onayla`, `Hepsi farklı`, `Sonra karar ver`. Düğmeler kaydırma alanının dışında olduğu için her zaman görünür.
- Seçili durum `accent`, onaylanmış durum `success` + `✓`, seçim `●`; durum yalnızca renkle değil gliflerle de anlaşılır.
- Onay tıklandığında counter `N görsel inceleniyor — M alt grup onaylandı • kaydediliyor…` yazar; gerçek `kaydedildi` mesajı durum çubuğuna worker tamamlandığında yazılır. Tam onaylanan kümede ekran zaten sonraki kümeye geçtiği için grup içinde “kaydedildi” yazısı beklenmez. `ilerleme kaydedildi, çıkıp devam edebilirsin` notu korunur.

### Bildirimler

- Bilgi mesajları (ör. “Seçim yok”, “İşlem sürüyor”) modal pencere yerine mümkün olduğunda durum çubuğuna/satır içi etikete yazılır.
- Hatalar `messagebox.showerror` ile gösterilmeye devam eder; ayrıca durum çubuğu `Hata` yazar.
- Uzun iş boyunca belirsiz ilerleme çubuğu ve açık durum metni olur; iş bitince `Tamamlandı` kısa süre görünür.
- Kullanıcı eyleminin sonucu aynı dilde tekrar edilir: “onaylandı”, “kaydedildi”, “ taşındı” gibi.

## Uygulama notları

- Yeni `app/ui/theme.py`: `apply_theme(root)` clam temasını uygular, fontları ve renkleri tanımlar; platform font fallback’i içerir.
- Kaydırılabilir alan yardımcısı `app/ui/widgets.py` olabilir; ancak grup/sonuç ekranlarında küçük birer yardımcı da yeterlidir. Karar builder’a bırakılmıştır.
- Mevcut callback imzaları ve `normalize_selection` kullanımı değişmez.
- Testler: headless import testleri korunur; `DISPLAY` varsa Tk testleri çalışır. Yeni testler: 34 örnek thumbnail ile grup ekranının scrollregion’ının viewport’u aştığını ve dört aksiyon düğmesinin hâlâ widget ağacında olduğunu doğrular; başlangıç düğmelerinin doğrudan çocuk olduğu testi korunur.

## Builder’a bırakılanlar

- Kaydırılabilir frame yardımcısının yeri ve mousewheel binding’inin tam uygulama detayı.
- Token hex değerlerinin küçük görsel ayarları, boşluk/padding değerleri.
- Durum mesajlarının kesin metinleri (Türkçe ve tutarlı olmak kaydıyla).
