# architecture.md

## 1. 系統架構總覽 (System Architecture Overview)
本系統為「公安申報流程管理系統」，採用輕量化、單機與容器雙支援的架構設計。前端與後端邏輯整合於 Streamlit 框架，資料持久化層採用本地端 SQLite 資料庫。

## 2. 技術堆疊 (Tech Stack)
*   **開發語言與框架**：Python (Streamlit)
*   **資料庫系統**：SQLite
    *   需支援單機運作。
    *   具備數據自動回寫機制，確保關聯表之間的資料完整性與關聯性。

## 3. 開發平台建議與先決條件 (Development Platform & Prerequisites)
本專案採用 Linux 作為主要開發環境，並將最終產物打包以支援 Windows 單機與 NAS 容器部署。

*   **當前開發機台環境 (Agent 需嚴格遵守與參考)**：
    *   **OS**: Ubuntu 24.04.4 LTS (專案目錄: `~/Workspace/personal/psm-lite`)
    *   **Python 環境**: Python 3.11.15。開發時必須基於 `.venv` 虛擬環境隔離套件，依賴清單需維護於 `requirements.txt`。
    *   **容器化環境**: Docker version 29.4.2 (已配置為免 sudo 的 Rootless 模式) 與 Docker Compose version v5.1.3。相關腳本一律使用 `docker compose` 語法，且**絕對不可**加入 `sudo` 前綴。
    *   **資料庫**: 本機已安裝 SQLite 3.45.1 CLI 工具，可用於資料庫 Schema 驗證與除錯。

## 4. 部署架構 (Deployment Architecture)
系統需同時支援以下兩種部署模式：
*   **Windows 單機環境**：透過一鍵啟動腳本 (`start_system.vbs`) 啟動應用程式。開發完成後，需在純 Windows 實體機或虛擬機上測試此腳本的執行順暢度。
*   **NAS 容器化環境**：提供 Dockerfile 與 docker-compose 配置，支援在 NAS 上以 Docker 容器化方式部署。

## 5. 核心模組 (Core Modules)
*   **流程引擎模組 (Flow Engine)**：處理從「報價」、「現勘」到「結案」的狀態轉換，並強制執行邏輯跳轉。支援雙向狀態跳轉與動態預設值綁定 (Two-way default binding) 的機制，確保退回與前進時表單資料不流失。
*   **指派路由模組 (Assignment Router)**：實作動態指派機制，處理步驟完成後的負責人流轉。
*   **自動化排程模組 (Automation Scheduler)**：每日定時掃描 SQLite 資料庫，觸發距離「下一次申報日期」 $\le 10$ 天的自動建案機制。
