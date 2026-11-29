# Fotografya Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Windows ve Linux'ta Python gerektirmeden çalışan, birebir kopyaları otomatik ayıran ve benzer görselleri grup halinde kullanıcıya onaylatan masaüstü uygulamasını yapmak.

**Architecture:** Saf bir `app/` çekirdeği dosya keşfi, bayt özeti, algısal hash kümeleri, güvenli taşıma ve oturum kaydını yönetir; `app/ui/` Tkinter ekranları bu çekirdeği çağırır. `runtime/` taşınabilir Python'u ve tüm paketleri, `app_data/` oturum ve hareket günlüğünü tutar; başlatıcılar kendi dizinini bulup bu çalışma zamanını kullanır. Plan tek parçadır çünkü arayüz çekirdeğin somut fonksiyon imzalarına bağımlıdır.

**Tech Stack:** Python 3.12 (python-build-standalone), Pillow, imagehash, numpy, pillow-heif, pillow-avif-plugin, Tkinter/ttk, pytest, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-11-29-fotografya-design.md`

## Global Constraints

- Windows ve Linux; başlatıcı dosyaları tam olarak `Fotografya.bat` ve `Fotografya.sh`.
- Kullanıcı sisteminde Python/pip kurulu olmaz; hiçbir şey sistem dizinlerine/registry'ye kurulmaz; her şey `runtime/`, `app_data/` ve `app/` içinde.
- Release: Windows `.zip`, Linux `.tar.gz`; GitHub Actions `windows-latest` + `ubuntu-latest`; indirdikten sonra kurulum komutu yok.
- Çıktı yapısı: `fazlalıklar/<grup_adı>/01_<grup_adı>.<uzantı>`, 01'den başlayan kesintisiz sıra; her grupta bir referans ana klasörde kalır, kalan N-1 kopya taşınır.
- "Sonra karar ver": kümeye dokunulmaz, tarama sonunda kararsızlar raporuna yazılır.
- Hiçbir dosya silinmez; her taşıma `app_data/` altındaki hareket günlüğüne yazılır.
- İlk task `git init` ile başlar; her task kendi commit'iyle biter.
- Geliştirme testleri mevcut herhangi bir pytest ile koşulur; pytest yalnızca geliştirici ortamında gerekir, dağıtılan pakete girmez.

## Review Focus

1. **Aynı baytlar, farklı dosya adı/uzantı:** birebir grupta birleşmeli, referans ana klasörde kalmalı, taşınanlar kendi uzantısıyla `01_…` adları almalı — test: `tests/test_hashing.py::test_same_bytes_different_names_and_extensions_group_together` ve `tests/test_mover.py::test_plan_moves_preserves_each_extra_suffix`.
2. **Decode edilemeyen / tanınmayan görsel formatı (RAW, bozuk dosya):** keşfedilmeli ve birebir eşleşmede çalışmalı, algısal hash `None` dönmeli, çökme olmamalı, Tam Tara raporunda belirtilmeli — test: `tests/test_discovery.py::test_unknown_signature_with_image_extension_is_kept`, `tests/test_similarity.py::test_undecodable_file_returns_none`, `tests/test_scanner.py::test_undecodable_files_are_reported`.
3. **Görsel uzantılı ama görsel olmayan dosya (`.jpg` adlı PDF):** keşfe alınmamalı — test: `tests/test_discovery.py::test_magic_signature_excludes_non_image`.
4. **Yarım kalmış oturumdan devam:** küme içi seçimler ve onaylanan alt gruplar geri yüklenmeli, aynı dosya ikinci kez taşınmamalı — test: `tests/test_session.py::test_roundtrip_preserves_clusters_and_decisions`, `tests/test_scanner.py::test_resume_does_not_move_twice`.
5. **Hedef ad çakışması ve taşınmış klasör:** var olan dosyanın üzerine yazılmamalı; kaynak klasör taşındıysa oturum otomatik devam etmemeli — test: `tests/test_mover.py::test_plan_moves_avoids_existing_destination`, `tests/test_session.py::test_missing_folder_status`.

---

### Task 1: Repo, iskelet ve taşınabilir çalışma zamanı

**Files:**
- Create: `.gitignore`, `README.md`, `bootstrap.sh`, `bootstrap.bat`, `Fotografya.sh`, `Fotografya.bat`, `app/__init__.py`, `tests/__init__.py`
- Test: `tests/test_scaffold.py`

**Interfaces:**
- Consumes: yok (ilk task).
- Produces: `runtime/` içinde CPython 3.12 (`runtime/bin/python` Linux, `runtime/python.exe` Windows) ve `runtime/site-packages` (Pillow, imagehash, numpy, pillow-heif, pillow-avif-plugin, pytest); `APP_DIR` = başlatıcının kendi dizini; tüm sonraki testler `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest` (Linux) / `runtime\python.exe -m pytest` (Windows) ile koşulur.

- [ ] **Step 1: Write the failing test**

```python
from pathlib import Path

def test_windows_launcher_uses_own_directory():
    text = Path("Fotografya.bat").read_text()
    assert "%~dp0" in text and "runtime" in text and "python.exe" in text

def test_linux_launcher_uses_own_directory():
    text = Path("Fotografya.sh").read_text()
    assert text.startswith("#!/usr/bin/env bash")
    assert 'dirname "$0"' in text and "runtime/bin/python" in text

def test_bootstrap_installs_inside_app_folder():
    for name in ("bootstrap.sh", "bootstrap.bat"):
        assert "--target" in Path(name).read_text()
        assert "site-packages" in Path(name).read_text()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest tests/test_scaffold.py -v` (dosya/runtime yoksa `python3 -m pytest`)
Expected: FAIL — dosyalar bulunamadı.

- [ ] **Step 3: Initialize git and create scaffold**

`git init` in the project root. Create `.gitignore` with `runtime/`, `app_data/`, `.superpowers/`, `__pycache__/`, `.pytest_cache/`. `bootstrap.sh`/`bootstrap.bat`: python-build-standalone CPython 3.12 indirip `runtime/` içine açar, paketleri `--target runtime/site-packages` ile kurar. Başlatıcılar kendi dizinine geçip `PYTHONPATH`'i ayarlar ve `app/main.py` dosyasını çalıştırır; Windows hata durumda `pause` yapar. `README.md`: indirme, `.bat`/`.sh` kullanımı, geliştirme bootstrap komutları.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=runtime/site-packages runtime/bin/python -m pytest tests/test_scaffold.py -v` ve `bash -n Fotografya.sh bootstrap.sh`
Expected: PASS, syntax errors yok.

- [ ] **Step 5: Commit**

```bash
git add .gitignore README.md bootstrap.sh bootstrap.bat Fotografya.sh Fotografya.bat app/__init__.py tests/__init__.py tests/test_scaffold.py
git commit -m "chore: init repo with portable runtime and launchers"
```

### Task 2: Görsel dosya keşfi

**Files:**
- Create: `app/discovery.py`, `tests/test_discovery.py`

**Interfaces:**
- Consumes: `pathlib.Path`.
- Produces: `IMAGE_EXTENSIONS: frozenset[str]`, `is_likely_non_image(path: Path) -> bool`, `discover_images(root: Path) -> list[Path]` (göreli POSIX yola göre sıralı; sembolik bağlantıları takip etmez; okunamayan dizinleri atlar).

- [ ] **Step 1: Write the failing test**

```python
def test_discover_finds_nested_images_and_sorts(tmp_path):
    (tmp_path / "b").mkdir()
    (tmp_path / "a.jpg").write_bytes(b"\xff\xd8\xff\xe0")
    (tmp_path / "b" / "c.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (tmp_path / "note.txt").write_text("x")
    assert discover_images(tmp_path) == [tmp_path / "a.jpg", tmp_path / "b" / "c.png"]

def test_magic_signature_excludes_non_image(tmp_path):
    p = tmp_path / "fake.jpg"
    p.write_bytes(b"%PDF-1.7 not an image")
    assert discover_images(tmp_path) == []

def test_unknown_signature_with_image_extension_is_kept(tmp_path):
    p = tmp_path / "camera.raw"
    p.write_bytes(b"unknown camera bytes\x00\x01")
    assert discover_images(tmp_path) == [p]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_discovery.py -v`
Expected: FAIL — `ModuleNotFoundError: app.discovery`.

- [ ] **Step 3: Implement discovery**

`IMAGE_EXTENSIONS`: jpg/jpeg/png/gif/webp/bmp/tiff/tif/heic/heif/avif/raw/cr2/nef/arw/dng/ico/ppm/pgm. `is_likely_non_image`: ilk 16 baytta `%PDF`, `PK\x03\x04`, `MZ`, `\x7fELF`, `ID3`, `fLaC`, `OggS` veya `RIFF....WAVE` varsa `True`, aksi halde `False`. `discover_images`: `root.rglob("*")`, dosya + uzantı kontrolü + `is_likely_non_image` filtration.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_discovery.py -v`
Expected: PASS (3 test).

- [ ] **Step 5: Commit**

```bash
git add app/discovery.py tests/test_discovery.py
git commit -m "feat: discover image files by extension with magic exclusions"
```

### Task 3: Bayt özeti ve birebir gruplama

**Files:**
- Create: `app/hashing.py`, `tests/test_hashing.py`

**Interfaces:**
- Consumes: `discover_images` sonucu (`list[Path]`).
- Produces: `file_fingerprint(path: Path) -> tuple[int, str] | None` (boyut + SHA-256 hex; okunamazsa `None`), `group_exact(paths: list[Path]) -> list[list[Path]]` (en az 2 dosyalı gruplar, sıralı).

- [ ] **Step 1: Write the failing test**

```python
def test_same_bytes_different_names_and_extensions_group_together(tmp_path):
    a = tmp_path / "a.jpg"; a.write_bytes(b"same bytes")
    b = tmp_path / "renamed.jpeg"; b.write_bytes(b"same bytes")
    c = tmp_path / "c.jpg"; c.write_bytes(b"other bytes")
    assert group_exact([a, b, c]) == [[a, b]]

def test_unreadable_file_is_skipped(tmp_path, monkeypatch):
    p = tmp_path / "gone.jpg"; p.write_bytes(b"x")
    p.unlink()
    assert file_fingerprint(p) is None
    assert group_exact([p]) == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_hashing.py -v`
Expected: FAIL — modül yok.

- [ ] **Step 3: Implement hashing**

`hashlib.sha256` dosyayı 1 MiB parçalarla okur; `OSError` yakalanır ve `None` döner. `group_exact`: önce boyuta, sonra özete göre `dict` anahtarı `(size, digest)` ile gruplar; tekli grupları atar.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_hashing.py -v`
Expected: PASS (2 test).

- [ ] **Step 5: Commit**

```bash
git add app/hashing.py tests/test_hashing.py
git commit -m "feat: group byte-identical files by size and sha256"
```

### Task 4: Güvenli taşıma ve hareket günlüğü

**Files:**
- Create: `app/mover.py`, `tests/test_mover.py`

**Interfaces:**
- Consumes: `group_exact` grupları.
- Produces: `@dataclass(frozen=True) Move(src: Path, dst: Path)`, `group_name_for(reference: Path) -> str`, `plan_moves(reference: Path, extras: list[Path], root: Path) -> list[Move]`, `class MoveJournal` (`load(path: Path) -> MoveJournal`, `save(path: Path) -> None`, `has_moved(src: Path) -> bool`, `record(src: Path, dst: Path) -> None`, `entries: list[dict]`), `execute_moves(moves: list[Move], journal: MoveJournal, journal_path: Path) -> list[Move]`.

- [ ] **Step 1: Write the failing test**

```python
def test_plan_moves_preserves_each_extra_suffix(tmp_path):
    ref = tmp_path / "a.jpg"; ref.write_bytes(b"x")
    e1 = tmp_path / "b.jpg"; e1.write_bytes(b"x")
    e2 = tmp_path / "c.jpeg"; e2.write_bytes(b"x")
    moves = plan_moves(ref, [e1, e2], tmp_path)
    assert [m.dst.name for m in moves] == ["01_a.jpg", "02_a.jpeg"]
    assert all(m.dst.parent == tmp_path / "fazlalıklar" / "a" for m in moves)

def test_plan_moves_avoids_existing_destination(tmp_path):
    ref = tmp_path / "a.jpg"; ref.write_bytes(b"x")
    extra = tmp_path / "b.jpg"; extra.write_bytes(b"x")
    target_dir = tmp_path / "fazlalıklar" / "a"; target_dir.mkdir(parents=True)
    (target_dir / "01_a.jpg").write_text("yabancı dosya")
    assert plan_moves(ref, [extra], tmp_path)[0].dst.name == "01_a-2.jpg"
    assert (target_dir / "01_a.jpg").read_text() == "yabancı dosya"

def test_execute_moves_skips_journaled_source(tmp_path):
    src = tmp_path / "b.jpg"; src.write_bytes(b"x")
    move = Move(src, tmp_path / "fazlalıklar" / "a" / "01_a.jpg")
    journal = MoveJournal(); journal.record(src, move.dst)
    journal_path = tmp_path / "app_data" / "moves.json"
    assert execute_moves([move], journal, journal_path) == []
    assert src.exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_mover.py -v`
Expected: FAIL — modül yok.

- [ ] **Step 3: Implement mover**

`group_name_for`: `re.sub(r"[^A-Za-z0-9_-]+", "_", reference.stem)` veya boşsa `image`. `plan_moves`: `i` 1'den başlar, ad `f"{i:02d}_{group_name}{extra.suffix}"`; hedef varsa son eki `-2`, `-3` ile arttır. `execute_moves`: journal'da varsa veya kaynak yoksa atla, hedef dizini oluştur, `shutil.move`, sonra `journal.record` ve `journal.save` (atomik yazım: `.tmp` + `replace`).

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_mover.py -v`
Expected: PASS (3 test).

- [ ] **Step 5: Commit**

```bash
git add app/mover.py tests/test_mover.py
git commit -m "feat: safe duplicate moves with collision handling and journal"
```

### Task 5: Algısal hash ve benzerlik kümeleri

**Files:**
- Create: `app/similarity.py`, `tests/test_similarity.py`

**Interfaces:**
- Consumes: decode edilebilir görsel yolları.
- Produces: `DEFAULT_THRESHOLD: int = 10`, `perceptual_hash(path: Path) -> int | None` (64-bit dHash), `cluster_similar(items: list[tuple[Path, int | None]], threshold: int = DEFAULT_THRESHOLD) -> list[list[Path]]` (geçişli kümeler; en az 2 üye; üyeler yol sırasına göre sıralı, kümeler ilk üyeye göre sıralı).

- [ ] **Step 1: Write the failing test**

```python
def _pattern(tmp_path, name, mode, quality=95):
    from PIL import Image
    img = Image.new("L", (32, 32))
    for x in range(32):
        for y in range(32):
            axis = x if mode == "v" else y
            img.putpixel((x, y), 255 if axis % 8 < 4 else 0)
    p = tmp_path / name
    img.save(p, quality=quality)
    return p

def test_near_identical_images_cluster(tmp_path):
    a = _pattern(tmp_path, "a.jpg", "v", 95)
    b = _pattern(tmp_path, "b.jpg", "v", 70)
    ha, hb = perceptual_hash(a), perceptual_hash(b)
    assert ha is not None and hb is not None
    assert cluster_similar([(a, ha), (b, hb)]) == [[a, b]]

def test_different_images_separate(tmp_path):
    a = _pattern(tmp_path, "a.jpg", "v")
    b = _pattern(tmp_path, "b.jpg", "h")
    assert cluster_similar([(a, perceptual_hash(a)), (b, perceptual_hash(b))]) == []

def test_transitive_cluster(tmp_path):
    a = _pattern(tmp_path, "a.jpg", "v", 95)
    b = _pattern(tmp_path, "b.jpg", "v", 80)
    c = _pattern(tmp_path, "c.jpg", "v", 60)
    items = [(p, perceptual_hash(p)) for p in (a, b, c)]
    assert cluster_similar(items) == [[a, b, c]]

def test_undecodable_file_returns_none(tmp_path):
    p = tmp_path / "broken.jpg"; p.write_bytes(b"not an image")
    assert perceptual_hash(p) is None
    assert cluster_similar([(p, None)]) == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_similarity.py -v`
Expected: FAIL — modül yok.

- [ ] **Step 3: Implement similarity**

`Image.open(...).convert("L").resize((9, 8))`, komşu piksel farklarından 64-bit dHash; herhangi `Exception` → `None`. `cluster_similar`: union-find, `bit_count(x ^ y) <= threshold` çiftlerini birleştirir; `None` hash'leri atlar.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_similarity.py -v`
Expected: PASS (4 test).

- [ ] **Step 5: Commit**

```bash
git add app/similarity.py tests/test_similarity.py
git commit -m "feat: perceptual hash clustering for similar images"
```

### Task 6: Oturum kaydı

**Files:**
- Create: `app/session.py`, `tests/test_session.py`

**Interfaces:**
- Consumes: `app_data` yolu, kaynak klasör, kümeler ve kararlar.
- Produces: `SCHEMA_VERSION = 1`, `@dataclass Session(folder: str, mode: str, phase: str, clusters: list[list[str]], decisions: dict[str, list[list[str]]], undecodable: list[str] = field(default_factory=list), schema: int = SCHEMA_VERSION, updated_at: str = "")`, `session_path(folder: Path, app_data: Path) -> Path`, `save_session(session: Session, path: Path) -> None`, `load_session(path: Path) -> Session | None`, `list_sessions(app_data: Path) -> list[Session]`, `delete_session(path: Path) -> None`, `session_status(session: Session) -> str` (`"ready"` | `"folder_missing"`).

- [ ] **Step 1: Write the failing test**

```python
def test_roundtrip_preserves_clusters_and_decisions(tmp_path):
    s = Session(folder=str(tmp_path), mode="full", phase="review",
                clusters=[["a.jpg", "b.jpg"]], decisions={"0": [["a.jpg"]]})
    p = session_path(tmp_path, tmp_path / "app_data")
    save_session(s, p)
    assert load_session(p) == s

def test_missing_folder_status(tmp_path):
    s = Session(folder=str(tmp_path / "gone"), mode="full", phase="review", clusters=[], decisions={})
    assert session_status(s) == "folder_missing"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_session.py -v`
Expected: FAIL — modül yok.

- [ ] **Step 3: Implement session**

`session_path`: `sha256(str(folder.resolve()))[:12] + ".json"` altında `app_data/oturumlar`. JSON yazımı `.tmp` dosyası + `replace`. `load_session`: bozuk/eksik dosyada `None`. `list_sessions`: `oturumlar/*.json` içinden `load_session` ile okunanlar. `session_status`: `Path(session.folder).is_dir()` kontrolü.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_session.py -v`
Expected: PASS (2 test).

- [ ] **Step 5: Commit**

```bash
git add app/session.py tests/test_session.py
git commit -m "feat: resumable session persistence"
```

### Task 7: Tarama orkestrasyonu

**Files:**
- Create: `app/scanner.py`, `tests/test_scanner.py`

**Interfaces:**
- Consumes: Task 2–6 fonksiyonları.
- Produces: `@dataclass RunSummary(files_scanned: int, groups: int, moved: int, undecodable: list[str] = field(default_factory=list), deferred: list[str] = field(default_factory=list))`, `@dataclass FullSession(session: Session, root: Path, journal: MoveJournal, journal_path: Path)`, `run_quick(root: Path, app_data: Path) -> RunSummary`, `prepare_full(root: Path, app_data: Path, threshold: int = DEFAULT_THRESHOLD) -> FullSession`, `approve_cluster(full: FullSession, cluster_index: int, subgroups: list[list[Path]]) -> list[Move]`, `defer_cluster(full: FullSession, cluster_index: int) -> None`, `reject_cluster(full: FullSession, cluster_index: int) -> None`, `finish_full(full: FullSession) -> RunSummary`.

- [ ] **Step 1: Write the failing test**

```python
def test_exact_files_excluded_from_similarity_clusters(tmp_path):
    a = tmp_path / "a.jpg"; a.write_bytes(b"same")
    b = tmp_path / "b.jpg"; b.write_bytes(b"same")
    full = prepare_full(tmp_path, tmp_path / "app_data")
    assert all(a not in c and b not in c for c in full.session.clusters)
    assert (tmp_path / "fazlalıklar" / "a" / "01_a.jpg").exists()

def test_resume_does_not_move_twice(tmp_path):
    from PIL import Image
    for name, quality in (("a.jpg", 95), ("b.jpg", 70)):
        img = Image.new("L", (32, 32))
        for x in range(32):
            for y in range(32):
                img.putpixel((x, y), 255 if x % 8 < 4 else 0)
        img.save(tmp_path / name, quality=quality)
    full = prepare_full(tmp_path, tmp_path / "app_data")
    assert full.session.clusters
    approve_cluster(full, 0, [[tmp_path / "a.jpg", tmp_path / "b.jpg"]])
    first = sorted(str(p) for p in (tmp_path / "fazlalıklar").rglob("*.jpg"))
    again = load_session(session_path(tmp_path, tmp_path / "app_data"))
    full2 = FullSession(again, tmp_path, MoveJournal.load(full.journal_path), full.journal_path)
    approve_cluster(full2, 0, [[tmp_path / "a.jpg", tmp_path / "b.jpg"]])
    assert sorted(str(p) for p in (tmp_path / "fazlalıklar").rglob("*.jpg")) == first

def test_undecodable_files_are_reported(tmp_path):
    p = tmp_path / "camera.raw"; p.write_bytes(b"unknown bytes")
    full = prepare_full(tmp_path, tmp_path / "app_data")
    assert "camera.raw" in finish_full(full).undecodable
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_scanner.py -v`
Expected: FAIL — modül yok.

- [ ] **Step 3: Implement scanner**

`run_quick`: keşfet, grupla, her grup için `plan_moves` + `execute_moves`, `RunSummary` döndür. `prepare_full`: önce `run_quick` mantığını uygula, kalan dosyalar için `perceptual_hash` + `cluster_similar`, `Session` kaydet. `approve_cluster`: her alt grup için ilk dosyayı referans sayıp `plan_moves`/`execute_moves`, oturumu güncelle ve kaydet; onaylanan kümeler oturumda kalıp `decisions` ile işaretlenir, aynı indekse tekrar onay verilebilir (journal güvenliği). `defer_cluster`/`reject_cluster`: kararı oturuma yaz. `finish_full`: taşınan sayı, grup sayısı ve ertelenen kümeleri `RunSummary` içinde döndür (kararsız dosyaları `undecodable` alanına koymak yerine ayrı bir alana eklemek için `RunSummary.deferred: list[str]` alanını da tanımla).

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_scanner.py -v`
Expected: PASS (3 test).

- [ ] **Step 5: Commit**

```bash
git add app/scanner.py tests/test_scanner.py
git commit -m "feat: scan orchestration with quick and resumable full modes"
```

### Task 8: Grup seçimi saf mantığı

**Files:**
- Create: `app/ui/__init__.py`, `app/ui/selection.py`, `tests/test_selection.py`

**Interfaces:**
- Consumes: bir kümedeki `list[Path]` ve kullanıcı seçimi.
- Produces: `normalize_selection(cluster: list[Path], selected: list[Path], approved: list[list[Path]]) -> tuple[list[list[Path]], list[Path]]` — yeni onaylanan alt grubu `approved` listesine ekler (küme sırası korunur, tekrarlar atılır), kalan dosyaları döndürür; `all_approved(cluster, approved) -> bool`.

- [ ] **Step 1: Write the failing test**

```python
def test_normalize_selection_preserves_cluster_order():
    a, b, c = map(Path, ("a.jpg", "b.jpg", "c.jpg"))
    approved, remaining = normalize_selection([a, b, c], [c, a], [])
    assert approved == [[a, c]]
    assert remaining == [b]

def test_all_approved():
    a, b = map(Path, ("a.jpg", "b.jpg"))
    assert all_approved([a, b], [[b, a]])
    assert not all_approved([a, b], [[a]])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_selection.py -v`
Expected: FAIL — modül yok.

- [ ] **Step 3: Implement selection**

Seçimi küme sırasına göre filtrele, `approved` içindeki yollara göre görseli tekrar onaylamayı engelle, kalanları `cluster` sırasıyla döndür.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_selection.py -v`
Expected: PASS (2 test).

- [ ] **Step 5: Commit**

```bash
git add app/ui/__init__.py app/ui/selection.py tests/test_selection.py
git commit -m "feat: pure subgroup selection logic"
```

### Task 9: Tkinter arayüzü

**Files:**
- Create: `app/main.py`, `app/ui/start_view.py`, `app/ui/result_view.py`, `app/ui/group_view.py`, `app/ui/thumbnails.py`, `tests/test_ui.py`

**Interfaces:**
- Consumes: `run_quick`, `prepare_full`, `approve_cluster`, `defer_cluster`, `reject_cluster`, `finish_full`, `list_sessions`, `load_session`, `normalize_selection`.
- Produces: `launch() -> None` (`app/main.py`); `create_start_view(root, callbacks) -> ttk.Frame`, `create_result_view(root, summary) -> ttk.Frame`, `create_group_view(root, cluster, callbacks) -> ttk.Frame`; geri çağrılar `on_quick(folder)`, `on_full(folder)`, `on_resume(session)`, `on_approve(selected)`, `on_defer()`, `on_reject()`.

- [ ] **Step 1: Write the failing test**

```python
def test_ui_modules_import_without_display():
    import app.main, app.ui.start_view, app.ui.group_view, app.ui.result_view
    assert callable(app.main.launch)

@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="no display")
def test_start_view_has_three_actions():
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    calls = {}
    def make_cb(k):
        def cb(**kw):
            calls.setdefault(k, True)
        return cb
    callbacks = {k: make_cb(k) for k in ("on_quick", "on_full", "on_resume")}
    frame = create_start_view(root, callbacks)
    labels = [w.cget("text") for w in frame.winfo_children()]
    assert any("Hızlı Ayır" in t for t in labels)
    assert any("Tam Tara" in t for t in labels)
    assert any("Kaldığın yerden devam et" in t for t in labels)
    root.destroy()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_ui.py -v`
Expected: FAIL — modüller yok.

- [ ] **Step 3: Implement UI**

`start_view`: klasör girişi + Gözat + üç düğme (`Hızlı Ayır`, `Tam Tara`, `Kaldığın yerden devam et`); bu üç düğme döndürülen frame'in doğrudan children'ı olur. `result_view`: taranan/grup/taşınan sayıları + kararsızlar listesi. `group_view`: küme önizlemeleri ızgara, tıklamayla seçim, `Hepsi aynı`, `Seçili olanları grup olarak onayla`, `Hepsi farklı`, `Sonra karar ver`, ilerleme ve "ilerleme kaydedildi" bilgisi; seçim `normalize_selection` üzerinden geri çağrıya geçer. `thumbnails`: Pillow görselini Tk `PhotoImage`'e çevirir, decode edilemeyenler için placeholder. Uzun işlemler `threading.Thread` + `after` ile ana thread'e döner; hatalar pencerede gösterilir.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_ui.py -v`
Expected: PASS (1 test + 1 skip veya 2 test).

- [ ] **Step 5: Commit**

```bash
git add app/main.py app/ui tests/test_ui.py
git commit -m "feat: Tkinter desktop screens wired to scanner"
```

### Task 10: GitHub Actions release paketleri

**Files:**
- Create: `.github/workflows/release.yml`
- Modify: `README.md`
- Test: `tests/test_release.py`

**Interfaces:**
- Consumes: Task 1 bootstrap ve başlatıcıları.
- Produces: tag bazlı workflow; `windows-latest` → `Fotografya-windows.zip`, `ubuntu-latest` → `Fotografya-linux.tar.gz`; her pakette `app/`, `runtime/`, `Fotografya.bat`/`.sh`, `README.md`; `app_data/` pakete girmez.

- [ ] **Step 1: Write the failing test**

```python
def test_release_workflow_builds_both_platforms():
    text = Path(".github/workflows/release.yml").read_text()
    assert "windows-latest" in text and "ubuntu-latest" in text
    assert "Fotografya-windows.zip" in text and "Fotografya-linux.tar.gz" in text
    assert "bootstrap" in text and "pytest" in text

def test_readme_documents_no_python_requirement():
    text = Path("README.md").read_text().lower()
    assert "python" in text and "kurulum" in text
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_release.py -v`
Expected: FAIL — workflow yok.

- [ ] **Step 3: Implement release workflow**

`on: push: tags: ["v*"]`; matrix `os: [windows-latest, ubuntu-latest]`; her job bootstrap çalıştırır, pytest koşar, Ardından `Compress-Archive`/`tar czf` ile ilgili paketi üretir ve `softprops/action-gh-release` ile yükler. Linux paketinde `.sh` için `chmod +x` uygulanır. README'ye indirme/açma/başlatma adımları eklenir.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_release.py -v`
Expected: PASS (2 test).

- [ ] **Step 5: Commit**

```bash
git add .github/workflows/release.yml README.md tests/test_release.py
git commit -m "ci: build Windows and Linux release archives"
```
