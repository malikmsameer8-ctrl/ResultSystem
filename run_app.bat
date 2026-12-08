@echo off
cd /d %~dp0
echo Libraries install ho rahi hain (pehli baar thora waqt lagega)...
python -m pip install -r requirements.txt
echo.
echo Software shuru ho raha hai. Browser khud khul jayega.
python -m streamlit run app.py
pause
