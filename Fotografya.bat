@echo off
setlocal EnableExtensions

rem Kendi klasorune gec; runtime ve app bu klasorden bulunur.
set "APP_DIR=%~dp0"
cd /d "%APP_DIR%"

if not exist "%APP_DIR%runtime\python.exe" (
    echo HATA: runtime bulunamadi. Gelistirici iseniz once bootstrap.bat calistirin.
    pause
    exit /b 1
)

set "PYTHONPATH=%APP_DIR%runtime\site-packages"
"%APP_DIR%runtime\python.exe" "%APP_DIR%app\main.py" %*
if errorlevel 1 (
    echo.
    echo Fotografya beklenmedik sekilde kapandi.
    pause
)

endlocal
