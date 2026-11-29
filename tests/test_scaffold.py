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


def test_windows_launcher_quotes_forwarded_arguments():
    text = Path("Fotografya.bat").read_text()
    assert '"%~1"' in text
    assert "shift" in text
    assert "%APP_ARGS%" in text


def test_bootstrap_keeps_download_and_cache_inside_app_folder():
    sh = Path("bootstrap.sh").read_text()
    assert "${TMPDIR:-/tmp}" not in sh
    assert "/tmp/fotografya" not in sh
    assert 'ARCHIVE="$BOOTSTRAP_TMP/' in sh
    assert "app_data/bootstrap" in sh
    assert "PIP_CACHE_DIR" in sh
    assert "--no-cache-dir" in sh
    assert "trap cleanup EXIT" in sh

    bat = Path("bootstrap.bat").read_text()
    assert "%TEMP%\\fotografya" not in bat
    assert 'set "ARCHIVE=%BOOTSTRAP_TMP%' in bat
    assert "app_data\\bootstrap" in bat
    assert "PIP_CACHE_DIR" in bat
    assert "--no-cache-dir" in bat


def test_bootstrap_cleanup_returns_to_caller():
    text = Path("bootstrap.bat").read_text()
    assert text.count("call :cleanup") == 2

    cleanup_block = text.split("\n:cleanup", 1)[1]
    assert "exit /b" not in cleanup_block
    assert cleanup_block.strip().endswith("goto :eof")

    success_block = text.split("call :cleanup", 1)[1].split(":fail", 1)[0]
    assert "Hazir." in success_block

    failure_block = text.split("call :cleanup", 2)[2]
    assert "HATA:" in failure_block
    assert "pause" in failure_block
