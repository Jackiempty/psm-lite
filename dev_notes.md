# 開發日誌 (Development Notes)

## 2026-05-07
1. **新增「回上一步」與資料保留機制**:
   針對 UAT 階段的容錯需求，在 `app.py` 中導入了「雙向跳轉機制」。實作上利用了既有的 `step_data` 模型，在所有 Streamlit widget (例如 `st.text_input`, `st.radio`, `st.date_input`) 渲染時，強制帶入 `value=step_data.get(...)` 或 `index=...` 作為預設值。透過這種方式，不論使用者是前進或透過新加的「⏪ 回上一步」按鈕退回，所見到的表單永遠是已記錄的最新狀態。跳轉回溯邏輯以靜態判斷分支路徑處理 (例如 step 11 會依據 step9_result 的內容決定退回到 10 還是 9)，退回時的預設負責人為當前回溯操作者。

## 2026-05-06
1. **SQLite JSON 欄位使用策略**:
   考量到規格書中存在高達 25 個步驟的複雜流程，為了避免建立超過 100 個欄位的龐大 Schema，決定在 `cases` 資料表採用 `step_data TEXT DEFAULT '{}'` 的 JSON 儲存策略。這讓 Streamlit 在每個步驟渲染表單時，可以單純讀寫 JSON 中的 key-value，大幅增加欄位擴充彈性，並且避免硬幹 SQL Schema 造成的維護困難。
2. **動態指派與防呆機制**:
   將核心邏輯實作在 `core.py` 裡的 `advance_case_step`，透過強制檢查 `next_assignee`，以及前端 Streamlit 使用者未選擇時阻擋 `st.error` 送出，實現規格書中要求的「強制動態指派」。
3. **部署環境設定**:
   Windows 直接使用 `.vbs` 靜默執行 batch command；NAS 與 Linux 環境配置 `docker-compose.yml`，且遵守 `architecture.md` 規定完全無 sudo 設定，並將本機的 SQLite DB `psm-lite.db` 使用 Volume 外掛綁定，以確保重開容器不會洗掉客戶資料。