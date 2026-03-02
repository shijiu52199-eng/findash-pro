# -*- coding: utf-8 -*-
"""
数据获取页面：上传主表和多张辅助表，预览数据
支持一键应用模板，自动完成数据清洗、透视表生成和图表绘制
"""
import streamlit as st
import pandas as pd
from utils import (
    load_uploaded_file,
    init_session_state,
    get_saved_templates,
    load_template_from_file,
    apply_template,
    preview_template,
    get_template_info,
)

st.set_page_config(page_title="数据获取", page_icon="📥", layout="wide")
st.title("📥 数据获取")
st.markdown("---")

# 初始化会话状态
data_state = init_session_state()

# ===== 主表上传 =====
tab1, tab2, tab3 = st.tabs(["主表上传", "辅助表上传", "应用模板"])

with tab1:
    st.subheader("上传主表")
    main_file = st.file_uploader("选择主表文件 (CSV/Excel)", type=["csv", "xlsx", "xls"], key="main")
    if main_file is not None:
        with st.spinner("加载中..."):
            df = load_uploaded_file(main_file)
            if df is not None:
                data_state.main_df = df
                st.success(f"主表加载成功，共 {len(df):,} 行")
                st.dataframe(df.head(1000), use_container_width=True)

with tab2:
    st.subheader("上传辅助表（支持多张）")
    
    # 辅助表管理
    if "aux_tables" not in st.session_state:
        st.session_state.aux_tables = ["辅助表1"]
    
    # 添加新辅助表
    col1, col2 = st.columns([3, 1])
    with col1:
        new_table_name = st.text_input("新辅助表名称", value=f"辅助表{len(st.session_state.aux_tables) + 1}")
    with col2:
        if st.button("➕ 添加辅助表", use_container_width=True):
            if new_table_name and new_table_name not in st.session_state.aux_tables:
                st.session_state.aux_tables.append(new_table_name)
                st.rerun()
    
    # 上传每个辅助表
    for table_name in st.session_state.aux_tables:
        with st.expander(f"辅助表：{table_name}", expanded=True):
            col1, col2 = st.columns([3, 1])
            with col1:
                aux_file = st.file_uploader(
                    f"选择 {table_name} 文件", 
                    type=["csv", "xlsx", "xls"], 
                    key=f"aux_{table_name}"
                )
                if aux_file is not None:
                    with st.spinner(f"加载 {table_name} 中..."):
                        df = load_uploaded_file(aux_file)
                        if df is not None:
                            data_state.aux_dfs[table_name] = df
                            st.success(f"{table_name} 加载成功，共 {len(df):,} 行")
                            st.dataframe(df.head(1000), use_container_width=True)
            with col2:
                if st.button(f"❌ 删除", key=f"del_{table_name}", use_container_width=True):
                    st.session_state.aux_tables.remove(table_name)
                    if table_name in data_state.aux_dfs:
                        del data_state.aux_dfs[table_name]
                    st.rerun()

with tab3:
    st.subheader("🚀 一键应用模板")
    
    # 帮助信息
    with st.expander("💡 使用说明", expanded=False):
        st.markdown("""
        **模板应用流程：**
        1. 先在「主表上传」页面上传新数据
        2. 从下方选择已保存的模板
        3. 点击「一键应用」按钮
        4. 系统将自动完成：
           - 数据清洗（根据模板配置）
           - 透视表生成
           - 图表绘制
        5. 完成后自动跳转到「数据可视化」页面查看结果
        
        **如何创建模板？**
        - 前往「模板预处理」页面，配置好数据处理流程后保存为模板
        - 建议先配置好处理流程，保存为模板；之后每月只需上传新数据，在此页面选择模板即可一键生成报表
        """)
    
    # 检查是否有主表数据
    if data_state.main_df is None:
        st.warning("⚠️ 请先在「主表上传」页面上传数据")
        st.info("💡 提示：上传数据后返回此页面即可应用模板")
    else:
        st.success(f"✅ 主表已加载：{len(data_state.main_df):,} 行")
        
        # 获取已保存的模板列表
        templates = get_saved_templates()
        
        if not templates:
            st.info("📋 暂无可用模板，请前往「模板预处理」页面创建并保存模板")
        else:
            # 模板选择区域
            st.markdown("### 选择模板")
            
            # 两列布局：左侧选择模板，右侧显示模板信息
            col1, col2 = st.columns([1, 1])
            
            with col1:
                selected_template = st.selectbox(
                    "选择要应用的模板",
                    options=templates,
                    key="template_selector"
                )
            
            with col2:
                if selected_template:
                    try:
                        # 缓存当前选择的模板，避免重复读取文件
                        if (
                            "selected_template_name" not in st.session_state
                            or st.session_state.selected_template_name != selected_template
                        ):
                            st.session_state.selected_template_obj = load_template_from_file(
                                selected_template
                            )
                            st.session_state.selected_template_name = selected_template

                        template = st.session_state.selected_template_obj
                        info = get_template_info(template)
                        st.markdown(
                            f"""
                        **模板信息**
                        - 名称：{info['name']}
                        - 版本：{info['version']}
                        - 透视表：{info['pivots_count']} 个
                        - 图表：{info['charts_count']} 个
                        """
                        )
                    except Exception as e:
                        st.error(f"加载模板信息失败：{e}")
            
            # 显示模板详细配置
            if selected_template:
                with st.expander("📄 查看模板详细配置", expanded=False):
                    try:
                        template = st.session_state.get("selected_template_obj")
                        if template is None:
                            template = load_template_from_file(selected_template)
                            st.session_state.selected_template_obj = template
                            st.session_state.selected_template_name = selected_template
                        st.markdown(preview_template(template))
                    except Exception as e:
                        st.error(f"加载模板详情失败：{e}")
            
            # 一键应用按钮
            st.markdown("---")
            col1, col2, col3 = st.columns([1, 1, 1])
            
            with col1:
                if st.button("🚀 一键应用模板", type="primary", use_container_width=True):
                    if selected_template:
                        try:
                            template = st.session_state.get("selected_template_obj")
                            if template is None:
                                template = load_template_from_file(selected_template)
                                st.session_state.selected_template_obj = template
                                st.session_state.selected_template_name = selected_template

                            # 应用模板（带进度条）
                            success, log = apply_template(
                                data_state, template, show_progress=True
                            )

                            if success:
                                st.success(log)
                                # 自动跳转到数据可视化页面
                                st.session_state.page = "4_数据可视化"
                                st.info("📊 正在跳转到数据可视化页面...")
                                st.rerun()
                            else:
                                st.error(log)
                        except Exception as e:
                            st.error(f"应用模板失败：{str(e)}")
            
            with col2:
                if st.button("🔄 重置当前状态", use_container_width=True):
                    data_state.cleaned_df = None
                    data_state.pivot_dfs.clear()
                    data_state.pivot_configs.clear()
                    data_state.charts = []
                    st.success("已重置当前状态")
                    st.rerun()
            
            with col3:
                if st.button("📋 前往模板管理", use_container_width=True):
                    st.session_state.page = "5_模板预处理"
                    st.rerun()

# ===== 当前数据状态预览 =====
st.markdown("---")
st.subheader("📊 当前数据状态")

col1, col2 = st.columns(2)

with col1:
    if data_state.main_df is not None:
        st.info(f"✅ 主表已加载：{len(data_state.main_df):,} 行")
    else:
        st.warning("⚠️ 主表未加载")

with col2:
    if data_state.aux_dfs:
        st.info(f"📎 辅助表：{', '.join(data_state.aux_dfs.keys())}")
    else:
        st.info("📎 辅助表：无")

# 显示已应用的模板信息
if data_state.cleaned_df is not None or data_state.pivot_dfs or data_state.charts:
    st.markdown("### 已应用的处理结果")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if data_state.cleaned_df is not None:
            st.metric("清洗后数据", f"{len(data_state.cleaned_df):,} 行")
        else:
            st.metric("清洗后数据", "未处理")
    
    with col2:
        if data_state.pivot_dfs:
            st.metric("透视表", f"{len(data_state.pivot_dfs)} 个")
        else:
            st.metric("透视表", "0 个")
    
    with col3:
        if data_state.charts:
            st.metric("图表", f"{len(data_state.charts)} 个")
        else:
            st.metric("图表", "0 个")
