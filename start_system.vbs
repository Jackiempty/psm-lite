Set WshShell = CreateObject("WScript.Shell")
' 以隱藏視窗(0)模式背景執行 streamlit
WshShell.Run "cmd /c "".venv\Scripts\streamlit run app.py""", 0, False

' 暫停 3 秒等待服務啟動
WScript.Sleep 3000

' 啟動預設瀏覽器連線
WshShell.Run "http://localhost:8501"
