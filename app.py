import streamlit as st
import pandas as pd
import json
from datetime import datetime

# 初始化 DB 與自訂模組
from database import init_db, fetch_all, fetch_one, execute_query
from core import advance_case_step, run_daily_case_generation

# 設定頁面配置
st.set_page_config(page_title="公安申報流程管理系統", layout="wide")

# 模擬登入系統 (實務上應由登入模組提供)
if 'current_user' not in st.session_state:
    st.session_state['current_user'] = 'Jackie (系統管理員)'

# 使用者列表 (供動態指派使用)
USERS = ["主管", "行政人員A", "行政人員B", "工程師", "技師"]

def init_app():
    """初始化系統狀態與資料庫"""
    init_db()
    # 執行每日排程任務
    if 'daily_run_done' not in st.session_state:
        counts = run_daily_case_generation()
        if counts > 0:
            st.toast(f"自動排程執行完畢，生成 {counts} 筆新案件", icon="✅")
        st.session_state['daily_run_done'] = True

def page_dashboard():
    """全員儀表板與進度看板"""
    st.title("📊 全員儀表板 (進度視覺化)")
    
    cases = fetch_all("""
        SELECT c.id, cl.client_name, c.current_step, c.current_assignee, c.updated_at
        FROM cases c
        JOIN clients cl ON c.client_id = cl.id
        WHERE c.is_history = 0
        ORDER BY c.current_step ASC
    """)
    
    if not cases:
        st.info("目前系統內無進行中的案件。")
        return
        
    df = pd.DataFrame(cases)
    st.subheader("待辦案件總覽")
    
    # 簡單的看板視覺化
    cols = st.columns(min(len(df['current_step'].unique()) + 1, 4))
    for idx, step in enumerate(sorted(df['current_step'].unique())):
        col = cols[idx % len(cols)]
        with col:
            st.markdown(f"### Step {step}")
            step_cases = df[df['current_step'] == step]
            for _, row in step_cases.iterrows():
                with st.container(border=True):
                    st.write(f"**案件編號**: {row['id']}")
                    st.write(f"**場所**: {row['client_name']}")
                    st.write(f"👨‍💻 **負責人**: {row['current_assignee']}")

def page_case_management():
    """案件詳情與操作頁面"""
    st.title("📋 案件處理中心")
    
    # 左側列出所有進行中案件
    cases = fetch_all("""
        SELECT c.id, cl.client_name, c.current_step, c.current_assignee
        FROM cases c
        JOIN clients cl ON c.client_id = cl.id
        WHERE c.is_history = 0
    """)
    
    if not cases:
        st.warning("請先至「客戶管理」建立客戶並新增案件。")
        return
        
    case_options = {f"[{c['id']}] {c['client_name']} (Step {c['current_step']})": c for c in cases}
    selected_case_name = st.selectbox("選擇要處理的案件", list(case_options.keys()))
    selected_case = case_options[selected_case_name]
    
    st.divider()
    
    case_detail = fetch_one("SELECT * FROM cases WHERE id = ?", (selected_case['id'],))
    client_detail = fetch_one("SELECT * FROM clients WHERE id = ?", (selected_case['client_id'],))
    step_data = json.loads(case_detail['step_data'] or "{}")
    
    st.subheader(f"目前階段：Step {selected_case['current_step']}")
    st.write(f"**當前負責人**：{selected_case['current_assignee']}")
    
    # ==== 核心動態指派與防呆表單展示 (以前三個步驟作為代表，其餘步驟邏輯相似) ====
    with st.form("case_step_form"):
        new_step_data = {}
        next_step = selected_case['current_step'] + 1
        
        if selected_case['current_step'] == 1:
            st.markdown("**Step 1: 篩選待報價 (主管負責)**")
            quote_type = st.radio("報價方式", ["照舊報", "輸入預計報價金額"])
            if quote_type == "輸入預計報價金額":
                quote_amt = st.number_input("預計報價金額", min_value=0)
                new_step_data['step1_quote_amt'] = quote_amt
            new_step_data['step1_quote_type'] = quote_type
                
        elif selected_case['current_step'] == 2:
            st.markdown("**Step 2: 通知業主**")
            notify_status = st.text_input("聯繫狀況紀錄", step_data.get('step2_notify_status', ''))
            new_step_data['step2_notify_status'] = notify_status
            
        elif selected_case['current_step'] == 3:
            st.markdown("**Step 3: 報價**")
            tax_type = st.selectbox("稅別", ["未稅", "含稅", "免稅"])
            base_amt = st.number_input("未稅金額", min_value=0, value=step_data.get('step1_quote_amt', 0))
            if tax_type == "含稅":
                total = base_amt * 1.05
            else:
                total = base_amt
            st.write(f"計算總價: {total}")
            
            new_step_data['tax_type'] = tax_type
            new_step_data['base_amt'] = base_amt
            new_step_data['total_price'] = total
            
        else:
            st.info(f"Step {selected_case['current_step']} 操作介面建置中（框架演示）...")
        
        st.divider()
        st.markdown("### 🔀 流程跳轉與指派 (強制規定)")
        
        # 強制邏輯：必須選擇下一關負責人
        next_assignee = st.selectbox("指派下一階段負責人 (必填)", [""] + USERS, index=0)
        
        submitted = st.form_submit_button("儲存並推進至下一階")
        if submitted:
            if not next_assignee:
                st.error("【防呆機制阻擋】必須選擇「下一個步驟的負責人員」才能送出！")
            else:
                try:
                    advance_case_step(selected_case['id'], next_step, next_assignee, new_step_data)
                    st.success("階段推進成功！")
                    st.rerun()
                except Exception as e:
                    st.error(f"推進失敗: {str(e)}")


def page_client_management():
    """客戶管理 (為測試案件流程，提供基礎新增)"""
    st.title("🏢 客戶與場所管理")
    
    with st.expander("新增測試客戶與初始案件"):
        with st.form("add_client_form"):
            name = st.text_input("場所名稱")
            year = st.number_input("申報年度", value=113)
            if st.form_submit_button("建立客戶並自動產生 Step 1 案件"):
                client_id = execute_query("INSERT INTO clients (client_name) VALUES (?)", (name,))
                execute_query("INSERT INTO cases (client_id, declare_year, current_step, current_assignee) VALUES (?, ?, 1, ?)", 
                              (client_id, year, "主管"))
                st.success("建立成功！")
                st.rerun()

def main():
    init_app()
    
    st.sidebar.title("公安申報流程系統")
    st.sidebar.write(f"登入身分: {st.session_state['current_user']}")
    st.sidebar.divider()
    
    menu = st.sidebar.radio("導覽", ["全員儀表板", "案件處理中心", "客戶與場所管理"])
    
    if menu == "全員儀表板":
        page_dashboard()
    elif menu == "案件處理中心":
        page_case_management()
    elif menu == "客戶與場所管理":
        page_client_management()

if __name__ == "__main__":
    main()
