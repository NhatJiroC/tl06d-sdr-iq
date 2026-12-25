@echo off
setlocal
title Cong cu I/Q TL06-D
rem Bam dup vao tep nay de mo ung dung. Lan dau se tu cai thu vien vao thu muc .venv.
cd /d "%~dp0"

set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto kiemtra

rem Tim Python tren may
set "PY=py -3"
%PY% -c "import sys" >nul 2>nul
if not errorlevel 1 goto kiemtra
set "PY=python"
%PY% -c "import sys" >nul 2>nul
if not errorlevel 1 goto kiemtra
echo Chua tim thay Python tren may.
echo Tai Python 3.10 tro len tai https://www.python.org/downloads/
echo Khi cai nho tich o "Add python.exe to PATH", xong bam lai tep nay.
goto dung

:kiemtra
%PY% -c "import sys, tkinter, numpy, scipy, PIL, matplotlib as m; sys.exit(tuple(map(int, m.__version__.split('.')[:2])) < (3, 7))" >nul 2>nul
if not errorlevel 1 goto chay

%PY% -c "import tkinter" >nul 2>nul
if errorlevel 1 goto thieutk
echo Lan dau chay: dang cai thu vien, can mang, mat vai phut...
if exist ".venv\Scripts\python.exe" goto caidat
%PY% -m venv .venv
if errorlevel 1 goto loicai
:caidat
set "PY=.venv\Scripts\python.exe"
%PY% -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto loicai

:chay
echo Dang mo ung dung. Giu cua so nay trong luc dung.
%PY% giao_dien.py
if errorlevel 1 goto loichay
exit /b 0

:thieutk
echo Ban Python nay thieu tkinter. Cai lai Python tu python.org va giu muc "tcl/tk and IDLE".
goto dung
:loicai
echo.
echo Cai thu vien khong thanh cong. Kiem tra mang roi bam lai.
echo Neu van loi, xoa thu muc .venv canh tep nay roi thu lai.
goto dung
:loichay
echo.
echo Ung dung dung vi loi o tren. Chup lai man hinh nay de sua.
:dung
echo.
pause
exit /b 1
