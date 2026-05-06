import json
from datetime import datetime, timedelta
from database import execute_query, fetch_all, fetch_one

def run_daily_case_generation():
    """
    自動化排程邏輯：
    每日檢查資料庫中「進行中 (is_history=0)」的案件。
    若「下一次申報日期」距離今日 <= 10 天，將現有案件歸檔為歷史，並自動建立下一年度的「待報價」新案進入 Step 1。
    """
    today = datetime.now().date()
    target_date = today + timedelta(days=10)
    target_str = target_date.strftime("%Y-%m-%d")
    
    # 找出「非歷史案」且「下次申報日 <= target_date」的案件
    # 這裡需注意 next_declare_date 可能為空，所以加上 IS NOT NULL 條件
    sql_find_targets = '''
        SELECT id, client_id, declare_year, next_declare_date 
        FROM cases
        WHERE is_history = 0 
          AND next_declare_date IS NOT NULL
          AND next_declare_date <= ?
    '''
    targets = fetch_all(sql_find_targets, (target_str,))
    
    generated_count = 0
    for case in targets:
        client_id = case['client_id']
        old_case_id = case['id']
        next_year = case['declare_year'] + 1  # 預設產生下一個年度的案件
        
        # 防呆機制：確認是否已經有為該客戶產生過今年/明年的新案件 (避免重複建案)
        check_exist_sql = "SELECT id FROM cases WHERE client_id = ? AND is_history = 0 AND declare_year = ?"
        exist = fetch_one(check_exist_sql, (client_id, next_year))
        
        if not exist:
            # 1. 舊案歸檔
            execute_query("UPDATE cases SET is_history = 1, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (old_case_id,))
            
            # 2. 自動生成新年度「待報價」案件 (Step 1)
            # 預設負責人設為 'System_Admin' 或依據邏輯為主管 (這邊可留空由後續指派或設為 '主管角色')
            # 依據規矩，指派給預設負責人進入 Step 1
            default_assignee = "預設主管" 
            
            insert_new_case_sql = '''
                INSERT INTO cases (client_id, declare_year, current_step, current_assignee)
                VALUES (?, ?, 1, ?)
            '''
            execute_query(insert_new_case_sql, (client_id, next_year, default_assignee))
            generated_count += 1
            
    return generated_count


def advance_case_step(case_id: int, next_step: int, next_assignee: str, additional_data: dict = None):
    """
    動態指派機制：
    推動案件往前，強制要求傳入 next_assignee。
    additional_data 將彈性合併進 JSON 欄位 (step_data)。
    """
    if not next_assignee or str(next_assignee).strip() == "":
        raise ValueError("強制防呆：作業完成與儲存前，必須選擇「下一個步驟的負責人員」，未選擇不可進入下一階段。")
    
    # 取出舊的 step_data
    case_record = fetch_one("SELECT step_data FROM cases WHERE id = ?", (case_id,))
    if not case_record:
        raise ValueError(f"找不到案件紀錄 (ID: {case_id})")
        
    try:
        step_data = json.loads(case_record['step_data'] or '{}')
    except json.JSONDecodeError:
        step_data = {}
        
    next_decl_date = None
    if additional_data:
        if 'next_declare_date' in additional_data:
            next_decl_date = additional_data.pop('next_declare_date')
        step_data.update(additional_data)
        
    new_step_data_str = json.dumps(step_data, ensure_ascii=False)
    is_history = 1 if next_step == 0 else 0
    
    update_sql = '''
        UPDATE cases 
        SET current_step = ?, 
            current_assignee = ?, 
            step_data = ?, 
            is_history = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    '''
    execute_query(update_sql, (next_step, next_assignee, new_step_data_str, is_history, case_id))

    if next_decl_date:
        # 回寫 cases 排程必要欄位
        execute_query("UPDATE cases SET next_declare_date = ? WHERE id = ?", (next_decl_date, case_id))
        
        # 依需求規定：同步回寫到「客戶(場所)基礎資料表」 (需確保 DB 有此欄位，在此容錯執行)
        client_id_res = fetch_one("SELECT client_id FROM cases WHERE id = ?", (case_id,))
        if client_id_res:
            try:
                execute_query("ALTER TABLE clients ADD COLUMN next_declare_date DATE")
            except:
                pass # Already exists
            execute_query("UPDATE clients SET next_declare_date = ? WHERE id = ?", (next_decl_date, client_id_res['client_id']))


