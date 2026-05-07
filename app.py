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
        WHERE c.is_history = 0 AND c.current_step > 0
    """)
    
    if not cases:
        st.warning("目前無待處理案件。")
        return
        
    case_options = {f"[{c['id']}] {c['client_name']} (Step {c['current_step']})": c for c in cases}
    selected_case_name = st.selectbox("選擇要處理的案件", list(case_options.keys()))
    selected_case = case_options[selected_case_name]
    
    st.divider()
    
    case_detail = fetch_one("SELECT * FROM cases WHERE id = ?", (selected_case['id'],))
    client_detail = fetch_one("SELECT * FROM clients WHERE id = ?", (case_detail['client_id'],))
    step_data = json.loads(case_detail['step_data'] or "{}")
    
    st.subheader(f"目前階段：Step {selected_case['current_step']}")
    st.write(f"**當前負責人**：{selected_case['current_assignee']}")
    
    # ==== 核心動態指派與防呆表單展示 ====
    new_step_data = {}
    current_step = selected_case['current_step']
    next_step = current_step + 1  # 預設推進一步，下面特定步驟覆寫
    
    with st.container(border=True):
        if current_step == 1:
            st.markdown("**Step 1: 篩選待報價 (主管負責)**")
            quote_type = st.radio("報價方式", ["照舊報", "輸入預計報價金額"], index=0 if step_data.get('step1_quote_type') == "照舊報" else 1)
            if quote_type == "輸入預計報價金額":
                quote_amt = st.number_input("預計報價金額", min_value=0, value=int(step_data.get('step1_quote_amt', 0)))
                new_step_data['step1_quote_amt'] = quote_amt
            new_step_data['step1_quote_type'] = quote_type
                
        elif current_step == 2:
            st.markdown("**Step 2: 通知業主**")
            notify_status = st.text_input("聯繫狀況紀錄", step_data.get('step2_notify_status', ''))
            new_step_data['step2_notify_status'] = notify_status
            
        elif current_step == 3:
            st.markdown("**Step 3: 報價**")
            tax_options = ["未稅", "含稅", "免稅"]
            tax_type = st.selectbox("稅別", tax_options, index=tax_options.index(step_data.get('tax_type', '未稅')))
            base_amt = st.number_input("未稅金額", min_value=0, value=int(step_data.get('step1_quote_amt', 0)))
            total = base_amt * 1.05 if tax_type == "含稅" else base_amt
            st.write(f"計算總價: {total}")
            
            new_step_data['tax_type'] = tax_type
            new_step_data['base_amt'] = base_amt
            new_step_data['total_price'] = total

        elif current_step == 4:
            st.markdown("**Step 4: 業主回覆狀況**")
            reply_opts = ["確認施作", "已找別人", "未回覆"]
            default_index = reply_opts.index(step_data.get('step4_reply')) if step_data.get('step4_reply') in reply_opts else 0
            owner_reply = st.radio("回覆狀況", reply_opts, index=default_index)
            new_step_data['step4_reply'] = owner_reply
            if owner_reply == "確認施作":
                next_step = 5
            elif owner_reply == "已找別人":
                next_step = -1 # 移出清單至已找別間
            else:
                next_step = 4 # 保持待辦
                
        elif current_step == 5:
            st.markdown("**Step 5: 訂金請款**")
            deposit_opt = ["免收訂金", "訂金待收", "訂金已收"]
            dep_status = st.radio("訂金狀態", deposit_opt, index=deposit_opt.index(step_data.get('deposit_status', '免收訂金')))
            new_step_data['deposit_status'] = dep_status
            if dep_status == "訂金已收":
                new_step_data['deposit_amount'] = st.number_input("已收金額", value=int(step_data.get('deposit_amount', 0)))
                new_step_data['deposit_invoice'] = st.text_input("發票號碼", value=step_data.get('deposit_invoice', ''))
                new_step_data['deposit_note'] = st.text_input("備註", value=step_data.get('deposit_note', ''))
            next_step = 7 # 流程定義：5 -> 7
            
        elif current_step == 7:
            st.markdown("**Step 7: 安排安檢**")
            d7 = pd.to_datetime(step_data.get("step7_insp_date", datetime.today().strftime("%Y-%m-%d"))).date()
            insp_date = st.date_input("預計安檢日期", value=d7)
            new_step_data['step7_insp_date'] = insp_date.strftime("%Y-%m-%d")
            next_step = 8 # 流程：7 -> 8
            
        elif current_step == 8:
            st.markdown("**Step 8: 已通知業主安檢時間**")
            notify_chk = st.checkbox("已發送通知", value=step_data.get('step8_notified', False))
            new_step_data['step8_notified'] = notify_chk
            next_step = 6 # 流程：8 -> 6
            
        elif current_step == 6:
            st.markdown("**Step 6: 取碼與發包**")
            reg_code = st.text_input("檢查登記碼", value=step_data.get('step6_reg_code', ''))
            new_step_data['step6_reg_code'] = reg_code
            d_opt_list = ["圖面待發包", "圖面免發包"]
            dispatch_opt = st.radio("發包狀態", d_opt_list, index=d_opt_list.index(step_data.get('step6_dispatch')) if step_data.get('step6_dispatch') in d_opt_list else 0)
            new_step_data['step6_dispatch'] = dispatch_opt
            next_step = 9 # 流程：6 -> 9
            
        elif current_step == 9:
            st.markdown("**Step 9: 現場安檢結果**")
            r9_list = ["合格", "不合格"]
            insp_res = st.radio("安檢結果", r9_list, index=r9_list.index(step_data.get('step9_result')) if step_data.get('step9_result') in r9_list else 0)
            new_step_data['step9_result'] = insp_res
            next_step = 11 if insp_res == "合格" else 10
            
        elif current_step == 10:
            st.markdown("**Step 10: 缺失確認**")
            defect_chk = st.checkbox("已製作缺失表", value=step_data.get('step10_defect_made', False))
            new_step_data['step10_defect_made'] = defect_chk
            next_step = 11
            
        elif current_step == 11:
            st.markdown("**Step 11: 照片編碼**")
            comp_chk = st.checkbox("照片已完成編碼作業", value=step_data.get('step11_photo_done', False))
            new_step_data['step11_photo_done'] = comp_chk
            d11 = pd.to_datetime(step_data.get("step11_date", datetime.today().strftime("%Y-%m-%d"))).date()
            new_step_data['step11_date'] = st.date_input("完成日期", value=d11).strftime("%Y-%m-%d")
            
        elif current_step == 12:
            st.markdown("**Step 12: 修改申報圖面 (14 項複核清單)**")
            
            col1, col2 = st.columns(2)
            if col1.button("✅ 全選 (Select All)"):
                for i in range(1, 15):
                    st.session_state[f"s12_chk_{selected_case['id']}_{i}"] = True
            if col2.button("🚫 取消全選 (Deselect All)"):
                for i in range(1, 15):
                    st.session_state[f"s12_chk_{selected_case['id']}_{i}"] = False
                    
            st.markdown("---")
            # 渲染 14 個 Checkbox
            for i in range(1, 15):
                k = f"s12_chk_{selected_case['id']}_{i}"
                if k not in st.session_state:
                    st.session_state[k] = step_data.get(k, False)
                
                # Checkbox 元件將依照 session_state 顯示狀態
                val = st.checkbox(f"圖面複核項目 {i}", key=k)
                new_step_data[k] = val
                
            next_step = 13
            
        elif current_step == 13:
            st.markdown("**Step 13: 整理案件資料**")
            doc_chk = st.checkbox("資料已彙整完成", value=step_data.get('step13_doc_done', False))
            new_step_data['step13_doc_done'] = doc_chk
            new_step_data['step13_assignee'] = selected_case['current_assignee']
            next_step = 14
            
        elif current_step == 14:
            st.markdown("**Step 14: 簽證決策**")
            decision_opts = ["給技師確認", "照舊簽合格申報", "照舊簽有缺失", "異常討論", "案件不申報"]
            decision = st.radio("決策分支", decision_opts, index=decision_opts.index(step_data.get('step14_decision', '給技師確認')))
            new_step_data['step14_decision'] = decision
            
            if decision == "給技師確認":
                st.markdown("---")
                st.markdown("👨‍🔧 **技師填寫區 (送件前確認)**")
                d14 = pd.to_datetime(step_data.get("step14_tech_date", datetime.today().strftime("%Y-%m-%d"))).date()
                out_date = st.date_input("簽證日期", value=d14)
                r14_list = ["合格", "提改善件", "先送合格"]
                out_res = st.selectbox("簽證結果", r14_list, index=r14_list.index(step_data.get('step14_tech_res')) if step_data.get('step14_tech_res') in r14_list else 0)
                new_step_data['step14_tech_date'] = out_date.strftime("%Y-%m-%d")
                new_step_data['step14_tech_res'] = out_res
                
                prev_13_assignee = step_data.get('step13_assignee', '')
                st.info(f"💡 儲存後將自動退回給 Step 13 原執行人：{prev_13_assignee}")
                next_step = 13
                
            elif decision == "照舊簽合格申報":
                next_step = 17
            elif decision == "照舊簽有缺失":
                next_step = 15
            elif decision == "異常討論":
                next_step = 14
                st.info("請在下方指派給主管以進行異常討論")
            elif decision == "案件不申報":
                next_step = 22

        elif current_step == 15:
            st.markdown("**Step 15: 通知業主缺失**")
            d15 = pd.to_datetime(step_data.get("step15_date", datetime.today().strftime("%Y-%m-%d"))).date()
            t = st.date_input("通知日期", value=d15)
            m15_list = ["電話", "Email", "Line", "紙本"]
            m = st.selectbox("通知方式", m15_list, index=m15_list.index(step_data.get('step15_method')) if step_data.get('step15_method') in m15_list else 0)
            new_step_data['step15_date'] = t.strftime("%Y-%m-%d")
            new_step_data['step15_method'] = m
            next_step = 16

        elif current_step == 16:
            st.markdown("**Step 16: 業主回覆追蹤**")
            n = st.text_input("業主姓名/暱稱", value=step_data.get('step16_name', ''))
            d16 = pd.to_datetime(step_data.get("step16_date", datetime.today().strftime("%Y-%m-%d"))).date()
            d = st.date_input("回覆日期", value=d16)
            new_step_data['step16_name'] = n
            new_step_data['step16_date'] = d.strftime("%Y-%m-%d")
            
            status_opt = ["待覆", "申報缺失件", "已完成改善"]
            s = st.selectbox("處理狀態", status_opt, index=status_opt.index(step_data.get('step16_status')) if step_data.get('step16_status') in status_opt else 0)
            new_step_data['step16_status'] = s
            
            if s in ["申報缺失件", "已完成改善"]:
                next_step = 17
            else:
                next_step = 16

        elif current_step == 17:
            st.markdown("**Step 17: 最後資料檢查 (20 項複核清單)**")
            
            col1, col2 = st.columns(2)
            if col1.button("✅ 全選 (Select All)"):
                for i in range(1, 21):
                    st.session_state[f"s17_chk_{selected_case['id']}_{i}"] = True
            if col2.button("🚫 取消全選 (Deselect All)"):
                for i in range(1, 21):
                    st.session_state[f"s17_chk_{selected_case['id']}_{i}"] = False
                    
            st.markdown("---")
            for i in range(1, 21):
                k = f"s17_chk_{selected_case['id']}_{i}"
                if k not in st.session_state:
                    st.session_state[k] = step_data.get(k, False)
                val = st.checkbox(f"最終複核項目 {i}", key=k)
                new_step_data[k] = val
                
            next_step = 18

        elif current_step == 18:
            st.markdown("**Step 18: 送件狀態**")
            s18_list = ["合格申報", "缺失件申報"]
            s = st.radio("狀態選擇", s18_list, index=s18_list.index(step_data.get('step18_status')) if step_data.get('step18_status') in s18_list else 0)
            new_step_data['step18_status'] = s
            next_step = 19

        elif current_step == 19:
            st.markdown("**Step 19: 審核狀態**")
            s19_list = ["已送件待審", "被退件", "核准", "已核准需補件"]
            s = st.selectbox("官方審核狀態", s19_list, index=s19_list.index(step_data.get('step19_status')) if step_data.get('step19_status') in s19_list else 0)
            new_step_data['step19_status'] = s
            if s == "被退件":
                next_step = 13
                st.warning("⚠️ 案件被退件，將退回 Step 13")
            elif s in ["核准", "已核准需補件"]:
                next_step = 20
            else:
                next_step = 19

        elif current_step == 20:
            st.markdown("**Step 20: 列印報告**")
            s20_list = ["待列印", "已列印"]
            s = st.radio("列印狀態", s20_list, index=s20_list.index(step_data.get('step20_status')) if step_data.get('step20_status') in s20_list else 0)
            new_step_data['step20_status'] = s
            if s == "已列印":
                next_step = 21
            else:
                next_step = 20

        elif current_step == 21:
            st.markdown("**Step 21: 排程更新 (關鍵聯動排程系統)**")
            d21_1 = pd.to_datetime(step_data.get("next_declare_date", datetime.today().strftime("%Y-%m-%d"))).date()
            ndd = st.date_input("登錄下一次申報日 (將連動自動建案排程)", value=d21_1)
            new_step_data['next_declare_date'] = ndd.strftime("%Y-%m-%d")
            
            if step_data.get('step19_status') == "已核准需補件":
                d21_2 = pd.to_datetime(step_data.get("step21_improve_date", datetime.today().strftime("%Y-%m-%d"))).date()
                im_d = st.date_input("改善件申報日", value=d21_2)
                new_step_data['step21_improve_date'] = im_d.strftime("%Y-%m-%d")
            
            next_step = 22

        elif current_step == 22:
            st.markdown("**Step 22: 待請款**")
            quote = float(step_data.get('total_price', 0))
            deposit = float(step_data.get('deposit_amount', 0))
            st.info(f"💰 總報價: **{quote}**  |  已收訂金: **{deposit}**  |  **待收尾款**: {quote - deposit}")
            
            a22_list = ["前往請款登錄", "呆帳結案"]
            action = st.radio("後續行動", a22_list, index=a22_list.index(step_data.get('step22_action')) if step_data.get('step22_action') in a22_list else 0)
            new_step_data['step22_action'] = action
            if action == "呆帳結案":
                next_step = 25
            else:
                next_step = 23

        elif current_step == 23:
            st.markdown("**Step 23: 請款資料登錄**")
            calc_diff = float(step_data.get('total_price', 0)) - float(step_data.get('deposit_amount', 0))
            val = st.number_input("實收尾款金額", value=float(step_data.get('step23_final_amt', calc_diff)))
            inv = st.text_input("開立發票號碼", value=step_data.get('step23_invoice', ''))
            memo = st.text_area("備註", value=step_data.get('step23_memo', ''))
            new_step_data['step23_final_amt'] = val
            new_step_data['step23_invoice'] = inv
            new_step_data['step23_memo'] = memo
            next_step = 24

        elif current_step == 24:
            st.markdown("**Step 24: 寄送報告**")
            m24_list = ["郵寄", "親送"]
            m = st.radio("寄送方式", m24_list, index=m24_list.index(step_data.get('step24_method')) if step_data.get('step24_method') in m24_list else 0)
            new_step_data['step24_method'] = m
            if m == "郵寄":
                new_step_data['step24_tracking'] = st.text_input("紀錄單號", value=step_data.get('step24_tracking', ''))
            else:
                new_step_data['step24_photo_chk'] = st.checkbox("已勾選照片歸檔確認", value=step_data.get('step24_photo_chk', False))
            next_step = 25

        elif current_step == 25:
            st.markdown("**Step 25: 對帳與結案 (主管負責)**")
            d25 = pd.to_datetime(step_data.get("step25_in_date", datetime.today().strftime("%Y-%m-%d"))).date()
            in_d = st.date_input("入帳日期", value=d25)
            total_in = st.number_input("實收總額", value=float(step_data.get('total_price', 0)))
            new_step_data['step25_in_date'] = in_d.strftime("%Y-%m-%d")
            new_step_data['step25_total_in'] = total_in
            
            st.warning("⚠️ 完成本階段後，本案件將轉為歷史結案，不再出現於一般待辦清單中。")
            next_step = 0 # 0 表示結案
            
        else:
            st.info(f"Step {selected_case['current_step']} 操作介面建置中（框架演示）...")
    
    st.divider()
    st.markdown("### 🔀 流程跳轉與指派 (強制規定)")
    
    # 針對強制帶入邏輯
    default_assignee_idx = 0
    if current_step == 14 and new_step_data.get('step14_decision') == "給技師確認":
        prev_13 = step_data.get('step13_assignee', '')
        if prev_13 in USERS:
            default_assignee_idx = USERS.index(prev_13) + 1  # +1 因為選單包含了空字串
            
    next_assignee = st.selectbox("指派下一階段負責人 (必填)", [""] + USERS, index=default_assignee_idx)
    
    
    col_submit, col_back = st.columns([1, 4])
    with col_submit:
        submitted = st.button("儲存/下一步", type="primary")
    with col_back:
        backed = False
        if current_step > 1:
            backed = st.button("⏪ 回上一步")

    if submitted:
        # 結案時，如果不指派負責人，這裡自動塞入系統處理，或者強迫還是選一個
        if next_step == 0:
            next_assignee = "無 (已結案)"
            
        if not next_assignee:
            st.error("【防呆機制阻擋】必須選擇「下一個步驟的負責人員」才能送出！")
        else:
            try:
                advance_case_step(selected_case['id'], next_step, next_assignee, new_step_data)
                st.success("階段推進成功！")
                st.rerun()
            except Exception as e:
                st.error(f"推進失敗: {str(e)}")
                
    if backed:
        prev_step = None
        if current_step == 2: prev_step = 1
        elif current_step == 3: prev_step = 2
        elif current_step == 4: prev_step = 3
        elif current_step == 5: prev_step = 4
        elif current_step == 7: prev_step = 5
        elif current_step == 8: prev_step = 7
        elif current_step == 6: prev_step = 8
        elif current_step == 9: prev_step = 6
        elif current_step == 10: prev_step = 9
        elif current_step == 11: prev_step = 10 if step_data.get('step9_result') == "不合格" else 9
        elif current_step == 12: prev_step = 11
        elif current_step == 13: prev_step = 12
        elif current_step == 14: prev_step = 13
        elif current_step == 15: prev_step = 14
        elif current_step == 16: prev_step = 15
        elif current_step == 17: prev_step = 16 if step_data.get('step14_decision', '') == "照舊簽有缺失" else 14
        elif current_step == 18: prev_step = 17
        elif current_step == 19: prev_step = 18
        elif current_step == 20: prev_step = 19
        elif current_step == 21: prev_step = 20
        elif current_step == 22: prev_step = 14 if step_data.get('step14_decision', '') == "案件不申報" else 21
        elif current_step == 23: prev_step = 22
        elif current_step == 24: prev_step = 23
        elif current_step == 25: prev_step = 24
        
        target_assignee = next_assignee if next_assignee else st.session_state['current_user']
        try:
            advance_case_step(selected_case['id'], prev_step, target_assignee, new_step_data)
            st.success("已退回前一步驟！")
            st.rerun()
        except Exception as e:
            st.error(f"退回失敗: {str(e)}")


def page_client_management():
    """客戶與場所管理 (包含歷史案件檢視)"""
    st.title("🏢 客戶與場所管理")
    
    clients = fetch_all("SELECT * FROM clients")
    
    st.subheader("檢視客戶資料與歷史紀錄")
    if clients:
        client_options = {f"[{c['id']}] {c['client_name']}": c for c in clients}
        sel_client_name = st.selectbox("選擇客戶", list(client_options.keys()))
        sel_client = client_options[sel_client_name]
        
        col1, col2 = st.columns(2)
        col1.write(f"**統一編號**: {sel_client['tax_id']}")
        col1.write(f"**聯絡人**: {sel_client['contact_person']}")
        col2.write(f"**電話**: {sel_client['phone']}")
        col2.write(f"**地址**: {sel_client['address']}")
        
        st.markdown("#### 📜 歷史案件紀錄")
        h_cases = fetch_all("SELECT * FROM cases WHERE client_id = ? AND is_history = 1 ORDER BY declare_year DESC", (sel_client['id'],))
        if h_cases:
            history_data = []
            for hc in h_cases:
                sd = json.loads(hc['step_data'] or '{}')
                history_data.append({
                    "申報年度": hc['declare_year'],
                    "報價金額": sd.get('total_price', 0),
                    "檢查人": hc['inspector'] or "",
                    "申報結果": sd.get('step9_result', ''),
                    "申報日期": sd.get('step11_date', ''),
                    "結案方式": sd.get('step24_method', '')
                })
            st.dataframe(pd.DataFrame(history_data), width='stretch')
        else:
            st.info("該客戶尚無歷史結案紀錄。")
    else:
        st.info("目前無任何客戶資料。")
    
    st.divider()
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

def page_drawing_management():
    """圖紙借還管理系統"""
    st.title("📐 圖紙借還管理系統")
    st.write(f"**當前操作者**: {st.session_state['current_user']}")
    
    clients = fetch_all("SELECT id, client_name FROM clients")
    if not clients:
        st.warning("查無客戶資料。")
        return
        
    client_dict = {f"[{c['id']}] {c['client_name']}": c['id'] for c in clients}
    
    with st.expander("➕ 新增借圖紀錄", expanded=True):
        sel_c = st.selectbox("選擇場所", list(client_dict.keys()), key="draw_client_sel")
        d_name = st.text_input("圖紙名稱/描述")
        if st.button("確認借出 (狀態: 我方借取中)"):
            if d_name:
                sql = '''
                    INSERT INTO drawing_records (client_id, drawing_name, borrow_date, borrow_assignee, status)
                    VALUES (?, ?, DATE('now'), ?, '我方借取中')
                '''
                execute_query(sql, (client_dict[sel_c], d_name, st.session_state['current_user']))
                st.success("新增借圖成功！")
                st.rerun()
            else:
                st.error("請輸入圖紙名稱。")
                
    st.divider()
    st.subheader("圖紙狀態追蹤")
    
    records = fetch_all("""
        SELECT d.*, c.client_name 
        FROM drawing_records d
        JOIN clients c ON d.client_id = c.id
        ORDER BY d.id DESC
    """)
    
    if records:
        for r in records:
            with st.container(border=True):
                col1, col2, col3 = st.columns([2, 1, 1])
                col1.markdown(f"**{r['client_name']}** - {r['drawing_name']}")
                col1.write(f"狀態: `{r['status']}`")
                col2.write(f"借出日: {r['borrow_date']}")
                
                with col3:
                    if r['status'] == '我方借取中':
                        if st.button("上傳掃描歸檔", key=f"scan_{r['id']}"):
                            sql = '''
                                UPDATE drawing_records 
                                SET status = '已掃描待還', scan_date = DATE('now'), scan_assignee = ? 
                                WHERE id = ?
                            '''
                            execute_query(sql, (st.session_state['current_user'], r['id']))
                            st.rerun()
                    elif r['status'] == '已掃描待還':
                        if st.button("客戶簽收歸還", key=f"ret_{r['id']}"):
                            sql = '''
                                UPDATE drawing_records 
                                SET status = '客戶持有', return_date = DATE('now'), return_assignee = ? 
                                WHERE id = ?
                            '''
                            execute_query(sql, (st.session_state['current_user'], r['id']))
                            st.rerun()
    else:
        st.info("尚無圖紙紀錄。")

def page_manager_dashboard():
    """主管專屬儀表板"""
    st.title("👔 主管專屬儀表板")
    
    st.subheader("📋 圖面待發包清單 (來自 Step 6)")
    dispatch_cases = fetch_all("""
        SELECT c.id, cl.client_name, c.current_assignee 
        FROM cases c JOIN clients cl ON c.client_id = cl.id
        WHERE c.is_history = 0 AND json_extract(c.step_data, '$.step6_dispatch') = '圖面待發包'
    """)
    if dispatch_cases:
        df_dispatch = pd.DataFrame(dispatch_cases)
        st.dataframe(df_dispatch, width='stretch')
    else:
        st.info("目前無待發包圖面案件。")
        
    st.divider()
    st.subheader("⛔ 已找別間案件總表 (來自 Step 4)")
    lost_cases = fetch_all("""
        SELECT c.id, cl.client_name, c.declare_year 
        FROM cases c JOIN clients cl ON c.client_id = cl.id
        WHERE c.current_step = -1 AND c.is_history = 0
    """)
    
    if lost_cases:
        for lc in lost_cases:
            col1, col2 = st.columns([3, 1])
            col1.write(f"案件 ID: {lc['id']} | 場所: {lc['client_name']} | 年度: {lc['declare_year']}")
            if col2.button("重啟案件 (回到 Step 1)", key=f"restart_{lc['id']}"):
                execute_query("UPDATE cases SET current_step = 1 WHERE id = ?", (lc['id'],))
                st.success(f"案件 {lc['id']} 已重啟！")
                st.rerun()
    else:
        st.info("目前無『已找別間』之案件。")

def page_finance_export():
    """財務統計與匯出模組"""
    st.title("💰 財務統計與匯出")
    
    # 抓取所有結案的案件 (is_history = 1 且有產生過 total_price 的)
    closed_cases = fetch_all("""
        SELECT c.id, cl.client_name, cl.class_code, c.step_data, c.declare_year
        FROM cases c JOIN clients cl ON c.client_id = cl.id
        WHERE c.is_history = 1
    """)
    
    if not closed_cases:
        st.info("目前無任何已結案紀錄。")
        return
        
    fin_data = []
    total_rev = 0.0
    total_bad_debt = 0.0
    
    for c in closed_cases:
        sd = json.loads(c['step_data'] or '{}')
        reg_code = sd.get('step6_reg_code', '')
        amt = float(sd.get('total_price', 0.0))
        is_bad_debt = sd.get('step22_action') == '呆帳結案'
        
        fin_data.append({
            "申報年度": c['declare_year'],
            "登記碼": reg_code,
            "場所名稱": c['client_name'],
            "報價金額": amt,
            "是否為呆帳": "呆帳" if is_bad_debt else "正常收帳"
        })
        
        if is_bad_debt:
            total_bad_debt += amt
        else:
            total_rev += amt
            
    col1, col2 = st.columns(2)
    col1.metric("結案總營業額", f"{total_rev:,.0f}")
    col2.metric("呆帳總額", f"{total_bad_debt:,.0f}")
    
    df = pd.DataFrame(fin_data)
    st.dataframe(df, width='stretch')
    
    import io
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='財務報表')
    
    st.download_button(
        label="📥 下載 Excel 報表",
        data=buffer.getvalue(),
        file_name="finance_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

def main():
    init_app()
    
    st.sidebar.title("公安申報流程系統")
    st.sidebar.write(f"登入身分: {st.session_state['current_user']}")
    st.sidebar.divider()
    
    menu = st.sidebar.radio("導覽", [
        "全員儀表板", 
        "案件處理中心", 
        "客戶與場所管理", 
        "圖紙借還管理系統", 
        "主管專屬儀表板", 
        "財務統計與匯出"
    ])
    
    if menu == "全員儀表板":
        page_dashboard()
    elif menu == "案件處理中心":
        page_case_management()
    elif menu == "客戶與場所管理":
        page_client_management()
    elif menu == "圖紙借還管理系統":
        page_drawing_management()
    elif menu == "主管專屬儀表板":
        page_manager_dashboard()
    elif menu == "財務統計與匯出":
        page_finance_export()

if __name__ == "__main__":
    main()
