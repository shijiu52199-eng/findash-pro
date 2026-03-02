# -*- coding: utf-8 -*-
"""
模板预处理页面：创建和管理数据处理模板
提供向导式配置界面，支持模板的创建、编辑、删除、重命名
"""
import streamlit as st
import pandas as pd
import json
from utils import (
    get_current_df, clean_finance_data, create_pivot_table,
    plot_trend_line, plot_pie_chart, plot_bar_chart, plot_anomaly_scatter, init_session_state,
    extract_current_template, save_template_to_file, get_saved_templates,
    load_template_from_file, delete_template_file, rename_template_file,
    preview_template, get_template_info, apply_template
)

st.set_page_config(page_title="模板预处理", page_icon="📋", layout="wide")
st.title("📋 模板预处理 - 配置数据处理流程")
st.markdown("---")

# 初始化会话状态
data_state = init_session_state()

# 确保 charts 存在
if not hasattr(data_state, 'charts'):
    data_state.charts = []

# ===== 使用说明 =====
with st.expander("💡 使用说明", expanded=False):
    st.markdown("""
    **模板工作流程：**
    1. 先配置好处理流程（清洗设置 → 透视表设置 → 图表设置）
    2. 保存为模板
    3. 之后每月只需上传新数据，在「数据获取」页面选择此模板即可一键生成报表
    
    **模板管理：**
    - 可以在「模板管理」标签页查看、编辑、删除已保存的模板
    - 可以从当前工作状态直接保存为模板
    - 可以加载模板预览其配置
    """)

# ===== 主功能区域 =====
tab1, tab2 = st.tabs(["向导式配置", "模板管理"])

# ==================== 向导式配置 ====================
with tab1:
    # 检查是否有数据（用于配置预览）
    if data_state.main_df is None:
        st.info("请先加载数据以进行模板配置。您可以从数据获取页面上传，或点击下方加载示例数据。")
        if st.button("📋 加载示例数据", use_container_width=True):
            from utils import get_sample_data
            data_state.main_df = get_sample_data()
            st.success("示例数据已加载")
            st.rerun()
        st.stop()

    # 创建多步骤配置的UI
    with st.sidebar:
        st.header("📌 配置步骤")
        step = st.radio(
            "选择配置步骤",
            ["1. 清洗设置", "2. 透视表设置", "3. 图表设置", "4. 保存模板"],
            index=0
        )

    # 根据步骤显示不同内容
    if step == "1. 清洗设置":
        st.subheader("步骤1: 清洗设置")
        all_cols = data_state.main_df.columns.tolist()
        date_col = st.selectbox("日期列（可选）", options=["无"] + all_cols)
        amount_col = st.selectbox("金额列（可选）", options=["无"] + all_cols)
        remove_dup = st.checkbox("删除重复行", value=True)

        if st.button("保存清洗设置并预览"):
            # 暂存到会话状态
            st.session_state.temp_cleaning = {
                "date_col": date_col,
                "amount_col": amount_col,
                "remove_dup": remove_dup
            }
            # 立即清洗并保存到 data_state.cleaned_df 供后续步骤预览
            with st.spinner("正在清洗数据..."):
                df_clean, log = clean_finance_data(data_state.main_df, st.session_state.temp_cleaning)
                data_state.cleaned_df = df_clean
                data_state.cleaning_config = st.session_state.temp_cleaning
            st.success("清洗设置已保存，可继续下一步。")
            st.rerun()

        if data_state.cleaned_df is not None:
            st.markdown("**清洗后预览**")
            st.dataframe(data_state.cleaned_df.head(100), use_container_width=True)

    elif step == "2. 透视表设置":
        st.subheader("步骤2: 创建透视表")
        st.markdown("在此配置您需要的透视表，可以创建多个。")

        # 确保数据已清洗
        if data_state.cleaned_df is None:
            with st.spinner("正在清洗数据..."):
                # 如果还没有清洗配置，使用默认
                if not hasattr(st.session_state, 'temp_cleaning'):
                    st.session_state.temp_cleaning = {"date_col": "无", "amount_col": "无", "remove_dup": True}
                df_clean, log = clean_finance_data(data_state.main_df, st.session_state.temp_cleaning)
                data_state.cleaned_df = df_clean
                data_state.cleaning_config = st.session_state.temp_cleaning
            st.success("数据清洗完成（使用默认设置）")

        df = data_state.cleaned_df
        numeric_cols = df.select_dtypes(include='number').columns.tolist()
        all_cols = df.columns.tolist()

        # 显示已有透视表
        if data_state.pivot_dfs:
            st.markdown("**已创建的透视表:**")
            for name in data_state.pivot_dfs.keys():
                st.write(f"- {name}")

        # 新建透视表表单
        with st.expander("➕ 新建透视表", expanded=True):
            with st.form("pivot_form"):
                pivot_name = st.text_input("透视表名称", value=f"透视表{len(data_state.pivot_dfs)+1}")
                aggfunc = st.selectbox("聚合函数", ["sum", "mean", "count", "min", "max"])
                index_cols = st.multiselect("行索引（可多选）", options=all_cols, default=[])
                columns_cols = st.multiselect("列（可选，可多选）", options=all_cols, default=[])
                values_cols = st.multiselect("值字段（可多选）", options=numeric_cols, default=[])

                if st.form_submit_button("生成透视表"):
                    if not values_cols:
                        st.error("请至少选择一个值字段")
                    elif not index_cols:
                        st.error("请至少选择一个行索引字段")
                    else:
                        try:
                            pivot = create_pivot_table(
                                df,
                                index_cols=index_cols,
                                values_cols=values_cols,
                                columns_cols=columns_cols if columns_cols else None,
                                aggfunc=aggfunc
                            )
                            data_state.pivot_dfs[pivot_name] = pivot
                            data_state.pivot_configs[pivot_name] = {
                                "index_cols": index_cols,
                                "values_cols": values_cols,
                                "columns_cols": columns_cols,
                                "aggfunc": aggfunc
                            }
                            st.success(f"透视表「{pivot_name}」生成成功")
                            st.rerun()
                        except Exception as e:
                            st.error(f"透视失败：{e}")

    elif step == "3. 图表设置":
        st.subheader("步骤3: 创建图表")
        st.markdown("在此配置您需要的图表，可以添加多个。")

        if not data_state.pivot_dfs:
            st.warning("请先在步骤2中创建至少一个透视表")
        else:
            # 显示已有图表
            if data_state.charts:
                st.markdown("**已创建的图表:**")
                for i, chart in enumerate(data_state.charts):
                    st.write(f"{i+1}. {chart['name']} ({chart['chart_type']})")

            # 添加新图表表单
            with st.expander("➕ 添加新图表", expanded=True):
                with st.form("chart_form"):
                    chart_name = st.text_input("图表名称", value=f"图表{len(data_state.charts)+1}")
                    pivot_names = list(data_state.pivot_dfs.keys())
                    data_source = st.selectbox("选择数据源（透视表）", options=pivot_names)
                    chart_type = st.selectbox("图表类型", options=["趋势图", "柱状图", "饼图", "散点图"])

                    df_preview = data_state.pivot_dfs[data_source]
                    all_cols = df_preview.columns.tolist()
                    numeric_cols = df_preview.select_dtypes(include='number').columns.tolist()
                    cat_cols = df_preview.select_dtypes(include=['object', 'category']).columns.tolist()

                    config = {}
                    if chart_type == "趋势图":
                        x_col = st.selectbox("X轴", options=all_cols, key="trend_x")
                        y_col = st.selectbox("Y轴", options=numeric_cols, key="trend_y")
                        color_col = st.selectbox("颜色分类", options=["无"] + cat_cols, key="trend_color")
                        config = {"x": x_col, "y": y_col, "color": None if color_col == "无" else color_col}
                    elif chart_type == "柱状图":
                        x_col = st.selectbox("X轴", options=cat_cols, key="bar_x")
                        y_col = st.selectbox("Y轴", options=numeric_cols, key="bar_y")
                        color_col = st.selectbox("颜色分类", options=["无"] + cat_cols, key="bar_color")
                        config = {"x": x_col, "y": y_col, "color": None if color_col == "无" else color_col}
                    elif chart_type == "饼图":
                        names_col = st.selectbox("分类字段", options=cat_cols, key="pie_names")
                        values_col = st.selectbox("数值字段", options=numeric_cols, key="pie_values")
                        config = {"names": names_col, "values": values_col}
                    elif chart_type == "散点图":
                        x_col = st.selectbox("X轴", options=all_cols, key="scatter_x")
                        y_col = st.selectbox("Y轴", options=numeric_cols, key="scatter_y")
                        color_col = st.selectbox("颜色分类", options=["无"] + cat_cols, key="scatter_color")
                        config = {"x": x_col, "y": y_col, "color": None if color_col == "无" else color_col}

                    if st.form_submit_button("添加图表"):
                        data_state.charts.append({
                            "name": chart_name,
                            "data_source": data_source,
                            "chart_type": chart_type,
                            "config": config
                        })
                        st.success(f"图表「{chart_name}」已添加")
                        st.rerun()

            # 预览最后一个图表
            if data_state.charts:
                st.markdown("**预览最后一个图表:**")
                last_chart = data_state.charts[-1]
                df_chart = data_state.pivot_dfs[last_chart["data_source"]]
                try:
                    if last_chart["chart_type"] == "趋势图":
                        fig = plot_trend_line(df_chart, x_col=last_chart["config"]["x"], y_col=last_chart["config"]["y"], color_col=last_chart["config"]["color"])
                    elif last_chart["chart_type"] == "柱状图":
                        fig = plot_bar_chart(df_chart, x_col=last_chart["config"]["x"], y_col=last_chart["config"]["y"], color_col=last_chart["config"]["color"])
                    elif last_chart["chart_type"] == "饼图":
                        fig = plot_pie_chart(df_chart, names_col=last_chart["config"]["names"], values_col=last_chart["config"]["values"])
                    elif last_chart["chart_type"] == "散点图":
                        fig = plot_anomaly_scatter(df_chart, x_col=last_chart["config"]["x"], y_col=last_chart["config"]["y"], flag_col=last_chart["config"]["color"])
                    st.plotly_chart(fig, use_container_width=True)
                except Exception as e:
                    st.error(f"预览失败：{e}")

    elif step == "4. 保存模板":
        st.subheader("步骤4: 保存模板")
        st.markdown("将当前配置保存为模板文件，用于后续一键处理。")

        # 模板名称输入
        template_name = st.text_input("模板名称", value="我的模板")

        # 提取模板
        template = extract_current_template(data_state, template_name)
        template["name"] = template_name

        # 显示模板预览
        with st.expander("📄 查看模板配置", expanded=False):
            st.markdown(preview_template(template))

        col1, col2 = st.columns(2)

        with col1:
            if st.button("💾 保存到模板库", type="primary", use_container_width=True):
                try:
                    filename = f"{template_name}.json"
                    save_template_to_file(template, filename)
                    st.success(f"模板「{template_name}」已保存到模板库")
                    st.info("💡 现在您可以前往「数据获取」页面，上传新数据后一键应用此模板")
                except Exception as e:
                    st.error(f"保存失败：{e}")

        with col2:
            template_json = json.dumps(template, ensure_ascii=False, indent=2)
            st.download_button(
                "⬇️ 下载模板文件",
                data=template_json,
                file_name=f"{template_name}.json",
                mime="application/json",
                use_container_width=True
            )

# ==================== 模板管理 ====================
with tab2:
    st.subheader("📚 模板管理")
    
    # 获取已保存的模板列表
    templates = get_saved_templates()
    
    if not templates:
        st.info("📋 暂无已保存的模板，请前往「向导式配置」页面创建并保存模板")
    else:
        # 模板列表
        st.markdown("### 已保存的模板")
        
        for template_file in templates:
            with st.expander(f"📄 {template_file}", expanded=False):
                col1, col2, col3 = st.columns([3, 1, 1])
                
                with col1:
                    try:
                        template = load_template_from_file(template_file)
                        info = get_template_info(template)
                        st.markdown(f"""
                        **名称**: {info['name']}
                        **版本**: {info['version']}
                        **创建时间**: {info['created_at']}
                        **透视表**: {info['pivots_count']} 个
                        **图表**: {info['charts_count']} 个
                        """)
                    except Exception as e:
                        st.error(f"加载模板信息失败：{e}")
                
                with col2:
                    if st.button("👁️ 预览", key=f"preview_{template_file}", use_container_width=True):
                        try:
                            template = load_template_from_file(template_file)
                            st.markdown(preview_template(template))
                        except Exception as e:
                            st.error(f"预览失败：{e}")
                
                with col3:
                    if st.button("🗑️ 删除", key=f"delete_{template_file}", use_container_width=True):
                        if delete_template_file(template_file):
                            st.success(f"模板「{template_file}」已删除")
                            st.rerun()
                        else:
                            st.error(f"删除模板「{template_file}」失败")
            
            # 模板操作按钮
            col1, col2, col3 = st.columns(3)
            
            with col1:
                new_name = st.text_input("重命名", key=f"rename_{template_file}", placeholder="输入新名称")
                if st.button("✏️ 重命名", key=f"rename_btn_{template_file}", use_container_width=True):
                    if new_name:
                        if rename_template_file(template_file, new_name):
                            st.success(f"模板已重命名为「{new_name}」")
                            st.rerun()
                        else:
                            st.error(f"重命名失败")
            
            with col2:
                if st.button("🔄 应用到当前数据", key=f"apply_{template_file}", use_container_width=True):
                    if data_state.main_df is None:
                        st.warning("请先上传数据")
                    else:
                        try:
                            template = load_template_from_file(template_file)
                            success, log = apply_template(data_state, template, show_progress=True)
                            if success:
                                st.success(log)
                                st.info("💡 模板已应用，您可以前往「数据可视化」页面查看结果")
                            else:
                                st.error(log)
                        except Exception as e:
                            st.error(f"应用模板失败：{e}")
            
            with col3:
                if st.button("📥 下载", key=f"download_{template_file}", use_container_width=True):
                    try:
                        template = load_template_from_file(template_file)
                        template_json = json.dumps(template, ensure_ascii=False, indent=2)
                        st.download_button(
                            "⬇️ 下载",
                            data=template_json,
                            file_name=template_file,
                            mime="application/json"
                        )
                    except Exception as e:
                        st.error(f"下载失败：{e}")
            
            st.markdown("---")
