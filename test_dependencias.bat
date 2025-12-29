@echo off
cd /d %~dp0

echo =====================================
echo  Validando entorno portable Python
echo =====================================
echo.

REM Detectar carpeta de python embebido automaticamente
set "PYEXE="
if exist "python\python.exe" set "PYEXE=python\python.exe"
if exist "python-3.11.9-embed-amd64\python.exe" set "PYEXE=python-3.11.9-embed-amd64\python.exe"

if "%PYEXE%"=="" (
    echo ❌ No se encontro python.exe en:
    echo   - .\python\python.exe
    echo   - .\python-3.11.9-embed-amd64\python.exe
    echo.
    pause
    exit /b 1
)

echo ✅ Usando: %PYEXE%
echo.

%PYEXE% -c "import PyQt5, psycopg2, win32com"

IF %ERRORLEVEL% NEQ 0 (
    echo.
    echo ❌ ERROR: Faltan dependencias de Python
    echo Revise PyQt5, psycopg2 o pywin32
    echo.
    pause
    exit /b 1
)

echo.
echo ✅ Dependencias OK
pause
