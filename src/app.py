import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import graphviz
from database import Database
from logic import LCAModel
import jaconv

# Page Config
st.set_page_config(page_title="SIMAPROの真似事 - IDEA LCA Tool", layout="wide")

# Initialize Database and Model
if 'db' not in st.session_state:
    st.session_state.db = Database()
if 'model' not in st.session_state:
    st.session_state.model = LCAModel(st.session_state.db)

# Session State for Project
if 'bom' not in st.session_state:
    st.session_state.bom = [] # List of {'name': str, 'quantity': float, 'unit': str, 'gwp100': float, 'stage': str}

if 'project_name' not in st.session_state:
    st.session_state.project_name = "新規プロジェクト"

# Sidebar
st.sidebar.title("🛠️ SIMAPROの真似事")
st.session_state.project_name = st.sidebar.text_input("プロジェクト名", st.session_state.project_name)

# Tabs
tab1, tab2, tab3, tab4 = st.tabs(["📋 Inventory (BOM)", "🕸️ Network", "📊 Results", "⚙️ Database"])

# --- Tab 1: Inventory ---
with tab1:
    st.header(f"📦 Inventory: {st.session_state.project_name}")
    
    # Search and Add
    col1, col2, col3 = st.columns([3, 1, 1])
    with col1:
        search_query = st.text_input("IDEAデータベース検索", placeholder="例: ステンレス, 電力...")
    
    if search_query:
        results = st.session_state.db.search(search_query)
        if not results.empty:
            with st.form("add_item_form", clear_on_submit=False):
                selection = st.selectbox("検索結果から選択", results['name'].tolist())
                factor_info = st.session_state.model.get_factor_info(selection)
                
                c1, c2 = st.columns(2)
                with c1:
                    qty = st.number_input(f"数量 ({factor_info['unit']})", min_value=0.0, value=1.0, step=0.1)
                with c2:
                    stage = st.selectbox("フェーズ", ["素材調達", "製造", "輸送", "使用", "廃棄・リサイクル"])
                
                submit = st.form_submit_button("BOMに追加")
                if submit:
                    st.session_state.bom.append({
                        'name': selection,
                        'quantity': qty,
                        'unit': factor_info['unit'],
                        'gwp100': factor_info['gwp100'],
                        'stage': stage
                    })
                    st.success(f"{selection} を追加しました")
                    st.rerun()
        else:
            st.warning("該当するアイテムが見つかりません")

    # Display BOM
    if st.session_state.bom:
        st.subheader("部品構成表 (BOM)")
        bom_df = pd.DataFrame(st.session_state.bom)
        bom_df['インパクト (kg-CO2e)'] = bom_df['quantity'] * bom_df['gwp100']
        
        # Display with delete buttons
        for i, row in bom_df.iterrows():
            c1, c2, c3, c4, c5, c6 = st.columns([2, 1, 1, 1, 1, 0.5])
            c1.write(row['name'])
            c2.write(f"{row['quantity']} {row['unit']}")
            c3.write(row['stage'])
            c4.write(f"{row['gwp100']:.3f}")
            c5.write(f"{row['インパクト (kg-CO2e)']:.3f}")
            if c6.button("🗑️", key=f"del_{i}"):
                st.session_state.bom.pop(i)
                st.rerun()
        
        total_impact = bom_df['インパクト (kg-CO2e)'].sum()
        st.metric("合計インパクト", f"{total_impact:.3f} kg-CO2e")

# --- Tab 2: Network ---
with tab2:
    st.header("🕸️ プロセスフロー")
    if st.session_state.bom:
        dot = graphviz.Digraph()
        dot.attr(rankdir='LR')
        
        # Root Node
        dot.node('Project', st.session_state.project_name, shape='box', style='filled', fillcolor='lightblue')
        
        # Stage Nodes
        stages = ["素材調達", "製造", "輸送", "使用", "廃棄・リサイクル"]
        for s in stages:
            stage_items = [item for item in st.session_state.bom if item['stage'] == s]
            if stage_items:
                stage_impact = sum(item['quantity'] * item['gwp100'] for item in stage_items)
                dot.node(s, f"{s}\n({stage_impact:.2f})", shape='ellipse')
                dot.edge(s, 'Project')
                
                for item in stage_items:
                    item_impact = item['quantity'] * item['gwp100']
                    dot.node(item['name'], f"{item['name']}\n({item_impact:.2f})", fontsize='10')
                    dot.edge(item['name'], s)
        
        st.graphviz_chart(dot)
    else:
        st.info("BOMにアイテムを追加するとフローが表示されます")

# --- Tab 3: Results ---
with tab3:
    st.header("📊 分析結果")
    if st.session_state.bom:
        # 日本語フォントの設定（Windows用）
        plt.rcParams['font.family'] = 'MS Gothic'
        
        df = pd.DataFrame(st.session_state.bom)
        df['impact'] = df['quantity'] * df['gwp100']
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("フェーズ別内訳")
            stage_summary = df.groupby('stage')['impact'].sum()
            if stage_summary.sum() != 0:
                fig, ax = plt.subplots()
                stage_summary.plot(kind='pie', autopct='%1.1f%%', ax=ax)
                ax.set_ylabel('')
                st.pyplot(fig)
            else:
                st.warning("インパクトの合計が0のため、円グラフを表示できません")
            
        with col2:
            st.subheader("上位ホットスポット")
            top_items = df.sort_values('impact', ascending=False).head(10)
            if not top_items.empty and top_items['impact'].sum() != 0:
                fig, ax = plt.subplots()
                top_items.plot(kind='barh', x='name', y='impact', ax=ax)
                ax.invert_yaxis()
                st.pyplot(fig)
            else:
                st.warning("データがないか、インパクトが0です")
    else:
        st.info("データがありません")

# --- Tab 4: Database ---
with tab4:
    st.header("⚙️ データベース管理")
    st.subheader("カスタム係数の登録")
    with st.form("user_factor"):
        u_name = st.text_input("名称")
        u_unit = st.text_input("単位", value="kg")
        u_gwp = st.number_input("GWP100 (kg-CO2e/unit)", min_value=0.0, format="%.5f")
        u_cat = st.text_input("カテゴリ", value="Custom")
        if st.form_submit_button("登録"):
            st.session_state.db.save_user_factor(u_name, u_unit, u_gwp, u_cat)
            st.success(f"{u_name} を登録しました")
            st.rerun()

    st.subheader("登録済みアイテム一覧")
    st.write(st.session_state.db.get_all_factors())
