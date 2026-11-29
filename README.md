# Fotografya

Fotografya, bir klasördeki fotoğrafların birebir kopyalarını bulup `fazlalıklar/` klasörüne taşıyan küçük bir masaüstü uygulamasıdır. Windows ve Linux'ta çalışır.

- Hiçbir dosya silinmez; yalnızca taşınır.
- Sisteminizde python veya pip kurulu olması gerekmez.
- Her şey uygulamanın kendi klasöründe tutulur; sistem geneline kurulum yapılmaz.

## İndirme ve kullanım

1. GitHub Releases sayfasından platformunuza uygun paketi indirin:
   - Windows: `Fotografya-windows.zip`
   - Linux: `Fotografya-linux.tar.gz`
2. Paketi bir klasöre çıkarın. Linux'ta `.tar.gz` kullanın; böylece `.sh` dosyasının çalıştırma izni korunur.
3. Uygulamayı başlatın:
   - Windows'ta `Fotografya.bat` dosyasına çift tıklayın.
   - Linux'ta `Fotografya.sh` dosyasını çalıştırın.

Linux için:

```bash
tar -xzf Fotografya-linux.tar.gz
cd Fotografya
./Fotografya.sh
```

Windows için zip dosyasını sağ tıklayıp "Tümünü ayıkla" ile çıkarın, ardından `Fotografya.bat` dosyasına çift tıklayın.

Ek bir kurulum komutu yoktur: indir, aç ve başlatıcıyı çalıştır yeterlidir. Windows paketi `Fotografya-windows.zip`, Linux paketi `Fotografya-linux.tar.gz` adıyla yayınlanır.

İlk açılışta internet gerekmez. Gerekli python çalışma zamanı ve kütüphaneler paketin içindeki `runtime/` klasöründe hazır gelir. Başlatıcılar kendi dizinlerini bulur (`APP_DIR`), bu yüzden paketi istediğiniz yere çıkarabilirsiniz.

## Klasör düzeni

```
Fotografya/
├─ Fotografya.bat          # Windows başlatıcı
├─ Fotografya.sh           # Linux başlatıcı
├─ app/                    # Uygulama kaynak kodu
├─ runtime/                # Taşınabilir Python ve paketler (release paketinde hazır)
└─ app_data/               # Oturumlar ve hareket günlüğü (çalışırken oluşur)
```

## Geliştirme

Bu adımlar yalnızca geliştiriciler içindir; son kullanıcıların python kurmasına gerek yoktur.

Geliştirme ortamını hazırlamak için:

- Linux: `./bootstrap.sh`
- Windows: `bootstrap.bat`

Bootstrap betikleri python-build-standalone üzerinden taşınabilir CPython 3.12'yi `runtime/` içine indirir ve gerekli paketleri `runtime/site-packages` altına kurar (Pillow, imagehash, numpy, pillow-heif, pillow-avif-plugin, pytest).

Testleri çalıştırmak için:

```bash
PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest -v
```

Windows'ta:

```bat
set PYTHONPATH=runtime\site-packages
runtime\python.exe -m pytest -v
```

Uygulamayı geliştirme sırasında başlatmak için `./Fotografya.sh` (Linux) veya `Fotografya.bat` (Windows) kullanılabilir.
