import sqlite3
import json
import os
from datetime import datetime
from contextlib import contextmanager

if not os.path.exists("data"):
    os.makedirs("data")

DB_PATH = "data/psm-lite.db"

@contextmanager
def get_db_connection():
    """提供資料庫連線的 Context Manager，支援 Streamlit 單機多線程操作預設。"""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.commit()
        conn.close()

def init_db():
    """初始化資料庫與建表邏輯"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # 客戶(場所)基本資料表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_name TEXT NOT NULL,
                company_title TEXT,
                tax_id TEXT,
                contact_person TEXT,
                phone TEXT,
                mobile TEXT,
                address TEXT,
                folder_id TEXT,
                class_code TEXT
            )
        ''')

        # 案件資料表 (包含歷史與當前狀態)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER NOT NULL,
                declare_year INTEGER NOT NULL,
                declare_quarters TEXT, -- 儲存如 "Q1,Q2"
                
                -- 財務相關
                quote_amount REAL,
                tax_type TEXT,
                total_price REAL,
                deposit_status TEXT,
                deposit_amount REAL,
                deposit_invoice TEXT,
                deposit_note TEXT,
                
                -- 狀態與流程相關
                inspector TEXT,
                current_assignee TEXT,
                current_step INTEGER DEFAULT 1,
                next_declare_date DATE,
                declare_result TEXT,
                declare_date DATE,
                delivery_method TEXT,
                
                -- 流程歷史數據 (JSON格式彈性擴充各步驟表單資料)
                step_data TEXT DEFAULT '{}',
                
                -- 是否為歷史案件(1=歷史, 0=進行中)
                is_history INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                
                FOREIGN KEY (client_id) REFERENCES clients (id)
            )
        ''')
        
        # 圖紙借還紀錄表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS drawing_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER NOT NULL,
                drawing_name TEXT NOT NULL,
                borrow_date DATE,
                borrow_assignee TEXT,
                scan_date DATE,
                scan_path TEXT,
                scan_assignee TEXT,
                return_date DATE,
                return_client_sign TEXT,
                return_assignee TEXT,
                status TEXT, -- '客戶持有', '我方借取中', '已掃描待還'
                FOREIGN KEY (client_id) REFERENCES clients (id)
            )
        ''')

# 基礎 CRUD 封裝
def execute_query(query, params=()):
    """執行 INSERT, UPDATE, DELETE (自動 commit)"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        return cursor.lastrowid

def fetch_all(query, params=()):
    """取得多筆資料"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]

def fetch_one(query, params=()):
    """取得單筆資料"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        row = cursor.fetchone()
        return dict(row) if row else None

# 初始化執行
if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
