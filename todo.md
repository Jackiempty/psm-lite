# todo.md

## 階段一：環境與基礎設施建置 (Phase 1: Infrastructure)
- [x] 初始化 Python 專案與虛擬環境。
- [x] 撰寫 `requirements.txt` (包含 streamlit, sqlite3 等必要套件)。
- [x] 設計 SQLite 資料庫 Schema (需包含場所基本資料、案件狀態、負責人、財務數據、歷史案件等關聯表)。
- [x] 建立資料庫連線與自動回寫機制 (CRUD 操作封裝)。

## 階段二：核心邏輯與排程開發 (Phase 2: Core Logic & Scheduler)
- [x] 開發「自動化提醒與案件生成機制」：
    - [x] 實作每日檢查「下一次申報日期」的排程程式。
    - [x] 撰寫判斷邏輯：若距離今日 $\le 10$ 天，自動生成新年度「待報價」案件 (Step 1)。
    - [x] 實作舊案資料保留與歷史查閱功能。
- [x] 開發「動態指派機制」核心邏輯：確保各作業步驟完成後，能強制要求選擇下一個步驟的負責人。

## 階段三：前端介面開發 (Phase 3: Streamlit UI)
- [x] 建立 Streamlit 主應用程式架構與導覽列。
- [x] 實作「案件列表」與「進度視覺化」看板 (全員進度可見)。
- [x] 實作「案件詳情與操作」頁面 (包含報價、現勘、結案等表單輸入與財務數據紀錄)。
- [x] 整合前端介面與動態指派邏輯 (強制邏輯跳轉防呆機制)。

## 階段四：部署與交付物準備 (Phase 4: Deployment & Delivery)
- [x] 撰寫 Windows 單機一鍵啟動腳本 (`start_system.vbs`)。
- [x] 撰寫供 NAS 部署使用的 `Dockerfile` 與 `docker-compose.yml`。
- [x] 撰寫「部署說明文檔」。
- [x] 撰寫「系統操作手冊」。
- [x] 準備完整原始碼 (Source Code) 進行最終交付。