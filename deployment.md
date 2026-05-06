# 公安申報流程管理系統 (PSM-Lite) 部署說明文檔

本系統支援兩種部署環境：Windows 單機部署與 NAS/Linux 容器化部署。

## 1. Windows 單機部署 (適用於一般辦公室電腦)

### 先決條件
1. Windows 環境需安裝 Python 3.11 官方版本。
2. 在安裝 Python 時，請確保勾選 `Add python.exe to PATH`。

### 部署與啟動步驟
1. 將整個專案資料夾解壓縮到本機 (例如 `D:\psm-lite`)。
2. 雙擊執行目錄下的 `start_system.vbs`。
3. 腳本會自動安裝 `requirements.txt` 中的套件，並啟動 Streamlit 伺服器。
4. 系統啟動後，預設瀏覽器會自動開啟網頁 `http://localhost:8501`。

---

## 2. NAS 或 Linux 容器化部署 (Docker)

本系統支援 Rootless Docker 環境，不需使用 `sudo` 也能安全執行。

### 先決條件
1. 作業系統：支援 Docker (29.4.2+) 與 Docker Compose (v5.1.3+) 的環境。
2. 專案目錄下需存在一個空的 `psm-lite.db` 檔案以供掛載(如果不存在，請先建立空檔案 `touch psm-lite.db`)。

### 部署步驟
1. 將原始碼上傳至伺服器或 NAS 工作目錄。
2. 開啟終端機或 SSH 進入該目錄。
3. 執行以下指令進行建置與啟動：
   ```bash
   # 請注意：依照架構限制，此環境與腳本一律不使用 sudo
   docker compose up -d --build
   ```
4. 容器啟動後，請開啟瀏覽器連線至伺服器 IP:8501，例如 `http://192.168.1.100:8501`。
5. 若要查看日誌：
   ```bash
   docker compose logs -f
   ```

### 備份策略
請定期備份專案目錄下的 `psm-lite.db` 檔案，該檔案為 SQLite 單一資料庫檔案，包含了所有的案件與財務數據。
