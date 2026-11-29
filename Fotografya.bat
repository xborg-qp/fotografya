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

rem Her argumani tek tek tirnakla. "%*" tum argumanlari tek bir arguman
rem gibi birlestirecegi icin bosluklu yollarda bozulur.
set "APP_ARGS="
:collect_args
if "%~1"=="" goto :run_app
set "APP_ARGS=%APP_ARGS% "%~1""
shift
goto :collect_args

:run_app
set "PYTHONPATH=%APP_DIR%runtime\site-packages"
"%APP_DIR%runtime\python.exe" "%APP_DIR%app\main.py" %APP_ARGS%
if errorlevel 1 (
    echo.
    echo Fotografya beklenmedik sekilde kapandi.
    pause
)

endlocal
