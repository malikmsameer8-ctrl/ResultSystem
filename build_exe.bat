@echo off
cd /d %~dp0
echo Libraries install ho rahi hain...
python -m pip install -r requirements.txt pyinstaller
echo.
echo Naya .exe ban raha hai (3-6 minute lag sakte hain, intezar karein)...
python -m PyInstaller --onefile --windowed --clean -y --name ResultProcessor --icon icon.ico --add-data "icon.ico;." --collect-all pdfminer --collect-all pdfplumber --collect-all pypdfium2 --collect-all docx desktop_app.py
echo.
echo Tayyar! Software yahan hai:  dist\ResultProcessor.exe
pause
