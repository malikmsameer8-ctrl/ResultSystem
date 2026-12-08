@echo off
cd /d %~dp0
echo Debug version ban raha hai (error dikhane wala)...
python -m pip install pyinstaller
python -m PyInstaller --onefile --console --clean -y --name ResultProcessorDebug --icon icon.ico --add-data "icon.ico;." desktop_app.py
echo.
echo Ab yeh chalayein:  dist\ResultProcessorDebug.exe
echo Agar error aaye to us black window ka screenshot bhej dein.
pause
