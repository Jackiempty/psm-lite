import sqlite3
from datetime import datetime, timedelta
from database import init_db, get_db_connection

def seed():
    # 確保資料庫與資料表已初始化
    init_db()
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # 清空既有資料以防重複測試
        cursor.execute("DELETE FROM cases")
        cursor.execute("DELETE FROM clients")
        
        # 1. 建立 3 筆「場所/客戶基本資料」 (註: 系統帳號目前於 app.py 中寫死為 USERS 陣列)
        clients = [
            ("測試大樓A", "A大樓管委會", "11111111", "王主委", "02-12345678", "0911111111", "台北市信義區", "F-01", "A-1"),
            ("極速工廠B", "B科技公司", "22222222", "陳廠長", "03-87654321", "0922222222", "桃園市龜山區", "F-02", "C-1"),
            ("歡樂商場C", "C百貨事業", "33333333", "林經理", "04-22223333", "0933333333", "台中市西屯區", "F-03", "B-1")
        ]
        
        cursor.executemany('''
            INSERT INTO clients (client_name, company_title, tax_id, contact_person, phone, mobile, address, folder_id, class_code)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', clients)
        
        # 取得剛新增的客戶 IDs
        cursor.execute("SELECT id FROM clients ORDER BY id")
        client_ids = [row['id'] for row in cursor.fetchall()]
        
        # 2. 建立案件，以及建立這 3 個階段的「測試帳號」假資料指派
        today = datetime.now().date()
        target_date_trigger = today + timedelta(days=5) # 距今 5 天，會觸發排程
        target_date_safe = today + timedelta(days=30)   # 距今 30 天，正常案件
        
        cases = [
            # Client A: 即將到期，觸發自動建案。指派給 主管
            (client_ids[0], 112, 21, "主管", target_date_trigger.strftime("%Y-%m-%d"), 0),
            
            # Client B: 正常處理中案件。指派給 行政人員A
            (client_ids[1], 113, 3, "行政人員A", target_date_safe.strftime("%Y-%m-%d"), 0),
            
            # Client C: 正常處理中案件。指派給 技師
            (client_ids[2], 113, 14, "技師", target_date_safe.strftime("%Y-%m-%d"), 0)
        ]
        
        cursor.executemany('''
            INSERT INTO cases (client_id, declare_year, current_step, current_assignee, next_declare_date, is_history)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', cases)

if __name__ == "__main__":
    seed()
    print("✅ 測試資料已成功寫入 SQLite 資料庫！")
