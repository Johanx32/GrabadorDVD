@echo off
title Sistema de Pistoleo CD (Portable)
set "BASE=%~dp0"
cd /d "%BASE%"

echo =========================================
echo   Sistema de Pistoleo CD - Portable
echo =========================================

set "PYTHONPATH=%BASE%"
"%BASE%python\python.exe" -m app

pause
