@echo off
setlocal EnableExtensions

rem Fotografya gelistirme ortami: tasinabilir CPython 3.12 + gerekli paketler.
rem Son kullanicilar bu dosyayi calistirmaz; release paketinde runtime\ hazir gelir.

set "APP_DIR=%~dp0"
cd /d "%APP_DIR%"

rem Indirme, acma ve pip gecici dosyalari uygulama klasorunde kalir.
set "BOOTSTRAP_TMP=%APP_DIR%app_data\bootstrap"
set "EXTRACT_DIR=%BOOTSTRAP_TMP%\extract"
mkdir "%BOOTSTRAP_TMP%\tmp" 2>nul
mkdir "%BOOTSTRAP_TMP%\pip-cache" 2>nul
mkdir "%EXTRACT_DIR%" 2>nul
set "TEMP=%BOOTSTRAP_TMP%\tmp"
set "TMP=%TEMP%"
set "PIP_CACHE_DIR=%BOOTSTRAP_TMP%\pip-cache"

set "PBS_RELEASE=20261124"
set "PBS_VERSION=3.12.16"
set "PBS_TRIPLE=x86_64-pc-windows-msvc"
if /I "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "PBS_TRIPLE=aarch64-pc-windows-msvc"
set "ARCHIVE=%BOOTSTRAP_TMP%\fotografya-python-%PBS_VERSION%.tar.gz"
set "PY_URL=https://github.com/astral-sh/python-build-standalone/releases/download/%PBS_RELEASE%/cpython-%PBS_VERSION%+%PBS_RELEASE%-%PBS_TRIPLE%-install_only.tar.gz"

echo [1/3] Python %PBS_VERSION% indiriliyor...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; Invoke-WebRequest -Uri '%PY_URL%' -OutFile '%ARCHIVE%'"
if errorlevel 1 goto :fail

echo [2/3] runtime\ icine aciliyor...
if exist "%APP_DIR%runtime" rmdir /s /q "%APP_DIR%runtime"
tar -xzf "%ARCHIVE%" -C "%EXTRACT_DIR%"
if errorlevel 1 goto :fail
move /Y "%EXTRACT_DIR%\python" "%APP_DIR%runtime" >nul
if errorlevel 1 goto :fail

echo [3/3] Paketler runtime\site-packages icine kuruluyor...
"%APP_DIR%runtime\python.exe" -m pip install --disable-pip-version-check --no-cache-dir --upgrade --target "%APP_DIR%runtime\site-packages" Pillow imagehash numpy pillow-heif pillow-avif-plugin pytest
if errorlevel 1 goto :fail

call :cleanup
echo.
echo Hazir. Fotografya.bat dosyasini calistirabilirsiniz.
exit /b 0

:fail
call :cleanup
echo.
echo HATA: Gelistirme ortami kurulamadi. Internet baglantinizi kontrol edin.
pause
exit /b 1

:cleanup
if exist "%BOOTSTRAP_TMP%" rmdir /s /q "%BOOTSTRAP_TMP%"
goto :eof
