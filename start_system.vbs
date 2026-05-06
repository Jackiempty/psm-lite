Set WshShell = CreateObject("WScript.Shell")
WshShell.Run "cmd /c ""pip install -r requirements.txt && streamlit run app.py""", 1, False
