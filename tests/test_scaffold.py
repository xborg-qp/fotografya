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
