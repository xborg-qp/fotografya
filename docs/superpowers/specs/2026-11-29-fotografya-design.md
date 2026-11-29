# Fotografya — Tasarım Belgesi

Tarih: 2026-11-29

## Amaç ve neden

Kullanıcının tek bir klasörde çok sayıda fotoğrafı var ve bazı görsellerin birebir kopyaları bulunuyor. Bunları elle ayırmak çok uzun sürüyor. Amaç, teknik bilgisi olmayan birinin indirip açtığı, klasörü seçip tek tıkla kopyaları ayıran, istediği zaman kapatıp kaldığın yerden devam edebildiği küçük bir masaüstü uygulaması yapmak.

## Hedefler

1. **Hızlı Ayır:** sadece birebir aynı dosyaları (bayt düzeyinde) bulur, soru sormadan taşır.
2. **Tam Tara:** önce birebir aynıları aynen Hızlı Ayır gibi halleder; bu dosyalar benzerlik adımına tekrar sokulmaz. Sonra kalan dosyalar arasında birbirine benzeyenleri **kümeler** halinde bulur ve bir kümedeki tüm görselleri **aynı anda** tek ekranda gösterir.
3. **Kullanıcı kararı:** grup ekranında dört seçenek vardır: **Hepsi aynı**, **Seçili görseleri grup olarak onayla** (aynı ekranda birden fazla alt grup oluşturmak için tekrarlanır), **Hepsi farklı** (hiç dokunulmaz), **Sonra karar ver** (grup ertelenir, dosyalara dokunulmaz, tarama sonunda kararsızlar raporunda listelenir). Onaylanan her alt grupta ilk görsel referans olarak kalır, diğerleri fazlalıklara taşınır.
4. **Klasör yapısı:** taşınan dosyalar seçilen fotoğraf klasörünün içindeki `fazlalıklar/` altında, her görsel grubu için ayrı bir klasörde saklanır: `fazlalıklar/<grup_adı>/01_<grup_adı>.<uzantı>`, `02_…` şeklinde. Her grupta bir referans dosya ana klasörde kalır; kalan N-1 kopya taşınır (kullanıcı tarafından onaylandı).
5. **Kesilebilirlik:** tam tarama her an kapatılabilir; oturum kaydından aynı noktadan devam edilir. Aynı dosya iki kez taşınmaz.
6. **Platform:** Windows ve Linux. Her platform için `Fotografya.bat` ve `Fotografya.sh` başlatıcıları. Kullanıcının sisteminde Python/pip kurulu olması gerekmez; hiçbir şey sistem dizinlerine veya registry'ye kurulmaz, her şey uygulamanın kendi klasöründedir.
7. **Dağıtım:** GitHub Releases üzerinden hazır paket (Windows `.zip`, Linux `.tar.gz`); indirip açıp başlatıcıya tıklamak yeterli, ilk açılışta internet gerekmez.
8. **Geniş format desteği:** yaygın ve yaygın olmayan görsel formatlarını desteklemek; birebir eşleştirme bayt düzeyinde olduğu için kütüphanenin çözemediği formatlar bile Hızlı Ayır'da çalışır.

## Hedef dışı

- Dosya silme, kalıcı olarak kaldırma veya bulut servislerine yükleme.
- Video, ses veya belge dosyalarını ayıklamak (görseller dışı dosyalar yok sayılır).
- "Aynı sahne, farklı fotoğraf" gibi anlamsal/AI benzerliği; sadece görsel içerik benzerliği.
- Sistem geneline kurulum, PATH/registry değişikliği, otomatik güncelleyici.
- Referans dosyaları yeniden adlandırmak veya taşımak.

## Anti-hedefler (çalışsa bile başarısız sayılacak durumlar)

- Kullanıcıdan Python kurmasını, terminal komutu yazmasını veya bağımlılık yönetmesini istemek.
- Benzersiz bir fotoğrafı yanlışlıkla `fazlalıklar` içine taşımak.
- Çökme veya yeniden açma sonrası aynı dosyanın iki kez taşınması / oturumun bozulması.
- Linux paketinde `.sh` dosyasının çalıştırma iznini kaybetmesi; Windows'ta yol/boşluk sorunları.

## Kısıtlar

- Proje klasörü başlangıçta boş ve git deposu değil; kullanıcı git'i açılmasını istedi (`git init` uygulama aşamasında, tasarım onayından sonra yapılacak).
- Aynı Python kaynak kodu Windows ve Linux'ta kullanılacak; platform farkları başlatıcı ve paketleme katmanında izole edilecek.
- Tüm çalışma zamanı dosyaları ve oturum kayıtları uygulama klasörünün içinde.

## Yaklaşımlar

1. **Python'u derleyip gömme (PyInstaller / Nuitka):** her OS için ayrı derlenmiş çıktı, tam çevrimdışı çalışır. Dezavantaj: derleme hedef sistemde yapılmalı, her sürüm için iki ayrı derleme, büyük çıktı, Linux glibc uyumluluk riski.
2. **Taşınabilir Python + uygulama içi paketler (seçilen):** `python-build-standalone` yorumlayıcısı ve tüm kütüphaneler `runtime/` içine konur; GitHub Actions Windows/Linux paketlerini üretir. Tek kaynak kodu iki platformda çalışır, sürümler sabittir, kullanıcı hiçbir şey kurmaz. Dezavantaj: release paketleri büyük, derleme CI'da yapılır, Linux `.tar.gz` ile dağıtılır (zip çalıştırma iznini kaybeder).
3. **Python'suz kabuk (Tauri/Rust veya Electron/JS):** küçük ve modern arayüz; ancak HEIC/AVIF gibi format desteği Python ekosistemi kadar geniş değil, yeni dil/araç zinciri ve akışın yeniden yazılması gerekir.

**Seçim: 2.** Kullanıcının "hiç teknik iş yok + her şey uygulama klasöründe + Windows/Linux + tek tık" şartlarına en temiz uyan yol bu. Arayüz için Python'un standart **Tkinter/ttk** kütüphanesi seçildi (ek bağımlılık yok, iki OS'te hazır, yan yana görsel karşılaştırma için yeterli).

## Kararlaştırılan tasarım

### Ekranlar ve akış

1. **Başlangıç:** klasör yolu + Gözat, `Hızlı Ayır`, `Tam Tara`, `Kaldığın yerden devam et` (oturum varsa aktif).
2. **Hızlı Ayır sonucu:** taranan dosya / grup / taşınan dosya sayıları ve oluşan `fazlalıklar` yapısının kısa özeti.
3. **Tam Tara — grup incelemesi:** birbirine benzeyen 6 (veya daha az / daha fazla) görselin küçük önizlemeleri aynı ekranda ızgara halinde; tıklayarak seçim, "Hepsi aynı", "Seçili olanları grup olarak onayla", "Hepsi farklı", "Sonra karar ver" düğmeleri; ilerleme (`3 / 8 grup`) ve "ilerleme kaydedildi, çıkıp devam edebilirsin" bilgisi. Kullanıcı bir ekranda birden fazla alt grup onaylayabilir; kalan görseller dokunulmadan bırakılabilir. Tarama bitince özet + kararsızlar listesi. (Ekran taslağı kullanıcı tarafından onaylandı.)

### Tespit ve taşıma algoritması

- **Dosya keşfi:** seçilen klasörü alt dizinlerle birlikte gez; bilinen görsel uzantılarını (JPEG, PNG, WebP, GIF, TIFF, BMP, HEIC/HEIF, AVIF, RAW vb.) kabul et. Magic byte kontrolü yalnızca açıkça görsel olmayan dosyaları (ör. `.jpg` adlı bir PDF) dışlamak ve decode yolunu belirlemek için kullanılır; uzantısı görsel olan ama imzası tanınmayan dosyalar Hızlı Ayır'daki bayt özeti havuzunda kalır, Tam Tara'da algısal hash hesaplanamadığı için raporda belirtilir. Her dosyanın boyutunu kaydet.
- **Birebir aynılar:** aynı boyuttaki dosyaların SHA-256 özetini hesapla; aynı özet = kesin kopya grubu. Grup içinde dosyalar yol sırasına göre sıralanır; ilk dosya **referans** olarak ana klasörde kalır, kalanlar `01_<ad>`, `02_<ad>` … adlarıyla ilgili `fazlalıklar/<grup_adı>/` klasörüne taşınır. Uzantı korunur. Grup adı referans dosyasının temizlenmiş dosya adıdır; aynı isim çakışırsa `-2` gibi bir son ek eklenir.
- **Benzerler (yalnızca Tam Tara):** birebir geçişte çözülmüş tüm dosyalar (referanslar dahil) aday havuzundan çıkarılır. Referans her zaman ana klasörde kalmış bir dosyadır; `fazlalıklar` içine taşınmış bir dosya asla referans olmaz. Kalan dosyalar için algısal hash (pHash/dHash) hesaplanır; eşik altında benzer olan dosyalar birleştirilerek **kümeler** oluşturulur (A–B ve B–C benzer ise üçü aynı kümede gösterilir). Her küme grup inceleme ekranında birlikte gösterilir; kullanıcı kümenin tamamını onaylayabilir, içinden seçtiği alt grupları ayrı ayrı onaylayabilir, tamamını reddedebilir veya erteleyebilir. Onaylanan her alt grup için ilk dosya referans olarak ana klasörde kalır, diğerleri `fazlalıklar/<grup_adı>/01_<ad>…` olarak taşınır ve havuzdan çıkar; bir dosya en fazla bir onaylı gruba bağlanır. "Hepsi farklı" ve "Sonra karar ver" durumunda hiçbir dosya taşınmaz; ertelenen küme tarama sonunda kararsızlar raporuna yazılır.
- **Güvenlik:** hiçbir dosya silinmez, sadece `shutil.move` ile taşınır. Hedef zaten varsa üzerine yazılmaz, çakışma son ek ile çözülür. Her taşıma `app_data/` altındaki hareket günlüğüne yazılır ki aynı dosya tekrar taşınmasın ve gerekiyorsa geri alınabilsin.
- **Çözemediği formatlar:** bayt özeti her dosyada çalışır; algısal hash için görselin decode edilmesi gerekir. Decode edilemeyen dosyalar Hızlı Ayır'da normal çalışır, Tam Tara'da benzerlik adımına alınmaz ve raporda belirtilir.

### Oturum ve devam edebilme

- Oturum dosyası `app_data/oturumlar/<klasör-özeti>.json` altında tutulur: kaynak klasör, mod, tarama aşaması, özet önbelleği (hash'ler), aday kümeleri ve grup içi seçim/kararlar, taşınan dosya günlüğü, şema sürümü. Devam edildiğinde kullanıcı kaldığı kümeyi, o kümede yaptığı seçimleri ve onaylanmış alt grupları aynı şekilde görür.
- Yazımlar geçici dosya + atomik rename ile yapılır; uygulama herhangi bir noktada kapatılsa bile kayıt bozulmaz.
- "Kaldığın yerden devam et" yalnızca kayıtlı oturum varsa görünür/aktiftir. Yeniden tarama, taşınmış dosyaları tekrar işlemez (günlük kontrolü).
- **Oturum yönetimi:** oturumlar kaynak klasör başına bir dosyadır (`<klasör-özeti>.json`); birden fazla oturum varsa "Kaldığın yerden devam et" açılan listeden seçim yapılır (varsayılan: en son kullanılan). Hızlı Ayır oturum oluşturmaz, sadece hareket günlüğüne yazar. Bitmemiş bir Tam Tara oturumu olan klasörde yeni Tam Tara başlatılırsa mevcut oturum sessizce üzerine yazılmaz; kullanıcıya "Kaldığın yerden devam et / Baştan tara" seçimi sunulur. Kaynak klasörün yolu değişmişse oturum otomatik devam etmez; listede "klasör bulunamadı" olarak görünür ve kullanıcıdan yeni konum seçmesi istenir.

### Paketleme ve dosya düzeni

```
Fotografya/
├─ Fotografya.bat          # Windows başlatıcı: %~dp0 ile kendi dizinini bulur, runtime\python.exe app\main.py
├─ Fotografya.sh           # Linux başlatıcı: script dizinine geçer, runtime/bin/python app/main.py (exec)
├─ app/                    # Python kaynak kodu ve Tkinter arayüzü
├─ runtime/                # python-build-standalone + Pillow, imagehash, numpy, pillow-heif vb.
└─ app_data/               # oturumlar, hareket günlüğü, raporlar
```

- Release paketleri: Windows `.zip`, Linux `.tar.gz`. İçindeki `runtime/` hazır kurulu gelir; indirdikten sonra hiçbir kurulum komutu çalıştırılmaz.
- Geliştirme için `bootstrap.bat` / `bootstrap.sh`, aynı `runtime/` klasörünü yerel olarak hazırlar; kullanıcıya gösterilmez.
- GitHub Actions, `windows-latest` ve `ubuntu-latest` üzerinde matris derlemesi yapıp paketleri Release varlığı olarak yükler.
- `.gitignore`: `runtime/`, `app_data/`, `.superpowers/`, `__pycache__/`, derleme çıktıları. Kaynak, başlatıcılar, CI iş akışı ve belgeler repo'ya commit edilir.
- Windows başlatıcı hata durumunda pencereyi açık tutar; Linux başlatıcı çalıştırma izniyle paketlenir.

## Builder'a bırakılanlar

- Kütüphane sürümleri, pHash eşiğinin somut değeri ve kullanıcıya ayar olarak sunulup sunulmayacağı.
- Tkinter ekranlarının exact yerleşimi, ilerleme çubuğu ve önizleme boyutları.
- Grup adı çakışmalarının ve aynı adlı hedef dosyaların kesin çözüm kuralı; hareket günlüğünün biçimi ve geri alma arayüzü olup olmayacağı.
- Test yaklaşımı (örnek görsel seti üretimi, birim/entegrasyon testleri), CI iş akışının ayrıntıları ve performans ayarları (ör. özet önbelleği, büyük klasörlerde ilerleme bildirimi).
- Oturum şema sürümü değişirse eski kayıtların nasıl taşınacağı.
