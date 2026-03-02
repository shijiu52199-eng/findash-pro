# -*- coding: utf-8 -*-
"""
数据可视化页面：基于透视表自由绘图，支持多图表并存
支持直接导入数据进行可视化
"""
import streamlit as st
import pandas as pd
from utils import plot_trend_line, plot_pie_chart, plot_bar_chart, plot_anomaly_scatter, init_session_state
from utils.data_loader import load_uploaded_file

st.set_page_config(page_title="数据可视化", page_icon="📊", layout="wide")
st.title("📊 数据可视化 - 多图表管理")
st.markdown("---")

# 初始化会话状态
data_state = init_session_state()

# 检查是否有数据源
if not hasattr(data_state, 'pivot_dfs'):
    data_state.pivot_dfs = {}
if not hasattr(data_state, 'query_results'):
    data_state.query_results = {}
if not hasattr(data_state, 'imported_data'):
    data_state.imported_data = {}

if not data_state.pivot_dfs and not data_state.query_results and not data_state.imported_data:
    st.warning("没有可用的数据源，请先在「数据分析」页面创建透视表或数据查询结果，或直接导入数据")
    st.stop()

# 确保 data_state.charts 存在（已在 DataState 中初始化）
if not hasattr(data_state, 'charts'):
    data_state.charts = []

# 侧边栏：数据导入和添加新图表
with st.sidebar:
    # 数据导入部分
    st.header("📁 数据导入")
    uploaded_file = st.file_uploader("上传CSV或Excel文件", type=["csv", "xlsx", "xls"])
    if uploaded_file:
        with st.form("import_data_form"):
            import_name = st.text_input("导入数据名称", value=f"导入数据{len(data_state.imported_data) + 1}")
            submitted = st.form_submit_button("导入数据")
            if submitted:
                df = load_uploaded_file(uploaded_file)
                if df is not None:
                    data_state.imported_data[import_name] = df
                    st.success(f"数据「{import_name}」导入成功！")
                    st.rerun()
    
    # 显示已导入的数据列表
    if data_state.imported_data:
        st.markdown("---")
        st.subheader("已导入数据")
        for name in data_state.imported_data.keys():
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(name)
            with col2:
                if st.button("❌", key=f"del_import_{name}"):
                    del data_state.imported_data[name]
                    st.rerun()
    
    st.markdown("---")
    st.header("➕ 添加新图表")
    with st.form("new_chart_form"):
        chart_name = st.text_input("图表名称", value=f"图表{len(data_state.charts) + 1}")
        # 选择数据源类型
        data_source_type = st.radio("选择数据源类型", options=["透视表", "数据查询结果", "导入数据"])
        
        # 根据类型选择具体数据源
        if data_source_type == "透视表":
            if data_state.pivot_dfs:
                pivot_names = list(data_state.pivot_dfs.keys())
                data_source = st.selectbox("选择透视表", options=pivot_names, key="src_pivot")
            else:
                st.error("没有可用的透视表")
                st.stop()
        elif data_source_type == "数据查询结果":
            if data_state.query_results:
                query_names = list(data_state.query_results.keys())
                data_source = st.selectbox("选择数据查询结果", options=query_names, key="src_query")
            else:
                st.error("没有可用的数据查询结果")
                st.stop()
        else:  # 导入数据
            if data_state.imported_data:
                import_names = list(data_state.imported_data.keys())
                data_source = st.selectbox("选择导入数据", options=import_names, key="src_import")
            else:
                st.error("没有可用的导入数据")
                st.stop()

        chart_type = st.selectbox("图表类型", options=["趋势图", "柱状图", "饼图", "散点图"], key="type")

        # 根据图表类型动态显示参数
        if data_source_type == "数据查询结果":
            df_preview = data_state.query_results[data_source]
        elif data_source_type == "导入数据":
            df_preview = data_state.imported_data[data_source]
        else:
            df_preview = data_state.pivot_dfs[data_source]
        all_cols = df_preview.columns.tolist()
        numeric_cols = df_preview.select_dtypes(include='number').columns.tolist()
        cat_cols = df_preview.select_dtypes(include=['object', 'category']).columns.tolist()

        if chart_type == "趋势图":
            x_col = st.selectbox("X轴（通常为日期）", options=all_cols, key="trend_x")
            y_col = st.selectbox("Y轴（数值）", options=numeric_cols, key="trend_y")
            color_col = st.selectbox("颜色分类（可选）", options=["无"] + cat_cols, key="trend_color")
            config = {
                "x": x_col,
                "y": y_col,
                "color": None if color_col == "无" else color_col
            }
        elif chart_type == "柱状图":
            x_col = st.selectbox("X轴（分类）", options=cat_cols, key="bar_x")
            y_col = st.selectbox("Y轴（数值）", options=numeric_cols, key="bar_y")
            color_col = st.selectbox("颜色分类（可选）", options=["无"] + cat_cols, key="bar_color")
            config = {
                "x": x_col,
                "y": y_col,
                "color": None if color_col == "无" else color_col
            }
        elif chart_type == "饼图":
            names_col = st.selectbox("分类字段（扇区）", options=cat_cols, key="pie_names")
            values_col = st.selectbox("数值字段", options=numeric_cols, key="pie_values")
            config = {
                "names": names_col,
                "values": values_col
            }
        elif chart_type == "散点图":
            x_col = st.selectbox("X轴", options=all_cols, key="scatter_x")
            y_col = st.selectbox("Y轴", options=numeric_cols, key="scatter_y")
            color_col = st.selectbox("颜色分类（可选）", options=["无"] + cat_cols, key="scatter_color")
            config = {
                "x": x_col,
                "y": y_col,
                "color": None if color_col == "无" else color_col
            }

        submitted = st.form_submit_button("添加图表")
        if submitted:
            data_state.charts.append({
                "name": chart_name,
                "data_source": data_source,
                "data_source_type": data_source_type,
                "chart_type": chart_type,
                "config": config
            })
            st.success(f"图表「{chart_name}」已添加")
            st.rerun()

    st.markdown("---")
    if st.button("🗑️ 清空所有图表", use_container_width=True):
        data_state.charts = []
        st.rerun()

# 主区域：展示所有已添加的图表
if not data_state.charts:
    st.info("👈 请在左侧添加图表开始可视化")
else:
    # 使用网格布局显示图表，每行最多2个
    for i in range(0, len(data_state.charts), 2):
        cols = st.columns(2)
        for j in range(2):
            if i + j < len(data_state.charts):
                chart = data_state.charts[i + j]
                with cols[j]:
                    with st.container():
                        st.subheader(f"{chart['name']} (数据源：{chart['data_source']})")
                        if chart.get("data_source_type") == "数据查询结果":
                            df_chart = data_state.query_results[chart["data_source"]]
                        elif chart.get("data_source_type") == "导入数据":
                            df_chart = data_state.imported_data[chart["data_source"]]
                        else:
                            df_chart = data_state.pivot_dfs[chart["data_source"]]

                        try:
                            if chart["chart_type"] == "趋势图":
                                fig = plot_trend_line(
                                    df_chart,
                                    x_col=chart["config"]["x"],
                                    y_col=chart["config"]["y"],
                                    color_col=chart["config"]["color"],
                                    title=chart["name"]
                                )
                            elif chart["chart_type"] == "柱状图":
                                fig = plot_bar_chart(
                                    df_chart,
                                    x_col=chart["config"]["x"],
                                    y_col=chart["config"]["y"],
                                    color_col=chart["config"]["color"],
                                    title=chart["name"]
                                )
                            elif chart["chart_type"] == "饼图":
                                fig = plot_pie_chart(
                                    df_chart,
                                    names_col=chart["config"]["names"],
                                    values_col=chart["config"]["values"],
                                    title=chart["name"]
                                )
                            elif chart["chart_type"] == "散点图":
                                fig = plot_anomaly_scatter(
                                    df_chart,
                                    x_col=chart["config"]["x"],
                                    y_col=chart["config"]["y"],
                                    color_col=chart["config"]["color"],  # 修正参数名
                                    title=chart["name"]
                                )
                            st.plotly_chart(fig, use_container_width=True)
                        except Exception as e:
                            st.error(f"绘制图表失败：{e}")

                        col1, col2 = st.columns([1, 10])
                        with col1:
                            if st.button(f"❌ 删除", key=f"del_chart_{i+j}"):
                                data_state.charts.pop(i+j)
                                st.rerun()
                        st.markdown("---")