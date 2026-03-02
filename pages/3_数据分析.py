# -*- coding: utf-8 -*-
"""
数据分析页面：基于清洗后的数据创建多个透视表和数据查询
支持多行、多列、多值字段，并保存配置用于模板
"""
import streamlit as st
import pandas as pd
from utils import create_pivot_table, get_excel_buffer, init_session_state

st.set_page_config(page_title="数据分析", page_icon="📈", layout="wide")
st.title("📈 数据分析")
st.markdown("---")

# 初始化会话状态
data_state = init_session_state()
df = data_state.cleaned_df

if df is None:
    st.warning("请先在「数据清洗」页面完成清洗")
    st.stop()

# 创建标签页
tabs = st.tabs([
    "📋 数据预览", 
    "📊 透视表分析", 
    "🔍 数据查询"
])

with tabs[0]:
    st.subheader("数据预览")
    st.dataframe(df.head(1000), use_container_width=True)
    st.markdown(f"**数据基本信息**")
    st.write(f"总行数: {len(df):,}")
    st.write(f"总列数: {len(df.columns)}")
    st.write(f"列名: {', '.join(df.columns.tolist())}")

with tabs[1]:
    st.subheader("创建新透视表（支持多选）")

    # 获取数值列和类别列
    numeric_cols = df.select_dtypes(include='number').columns.tolist()
    categorical_cols = df.select_dtypes(include='object').columns.tolist()
    datetime_cols = df.select_dtypes(include=['datetime64']).columns.tolist()
    all_cols = df.columns.tolist()

    # 透视配置表单
    with st.form("pivot_form"):
        col1, col2 = st.columns(2)
        with col1:
            pivot_name = st.text_input("透视表名称", value="透视表1")
        with col2:
            aggfunc = st.selectbox("聚合函数（应用于所有值字段）", ["sum", "mean", "count", "min", "max"])

        st.markdown("##### 行索引（可多选）")
        index_cols = st.multiselect(
            "选择行索引字段",
            options=all_cols,
            default=[categorical_cols[0]] if categorical_cols else [],
            key="index_multi"
        )

        st.markdown("##### 列（可选，可多选）")
        columns_cols = st.multiselect(
            "选择列字段",
            options=all_cols,
            default=[],
            key="columns_multi"
        )

        st.markdown("##### 值字段（可多选）")
        values_cols = st.multiselect(
            "选择值字段（数值）",
            options=numeric_cols,
            default=[numeric_cols[0]] if numeric_cols else [],
            key="values_multi"
        )

        submitted = st.form_submit_button("生成透视表")

    if submitted:
        if not values_cols:
            st.error("请至少选择一个值字段")
        elif not index_cols:
            st.error("请至少选择一个行索引字段")
        elif not pivot_name.strip():
            st.error("请输入透视表名称")
        else:
            try:
                # 检查数据大小
                if len(df) > 1000000:
                    st.info("数据量较大，正在优化透视表生成...")
                    # 对于大文件，考虑使用更高效的方式
                    # 这里我们仍然使用create_pivot_table，但会在函数内部进行优化
                
                pivot = create_pivot_table(
                    df,
                    index_cols=index_cols,
                    values_cols=values_cols,
                    columns_cols=columns_cols if columns_cols else None,
                    aggfunc=aggfunc
                )
                # 存储透视表
                data_state.pivot_dfs[pivot_name.strip()] = pivot
                # 存储配置用于模板
                data_state.pivot_configs[pivot_name.strip()] = {
                    "index_cols": index_cols,
                    "values_cols": values_cols,
                    "columns_cols": columns_cols,
                    "aggfunc": aggfunc
                }
                st.success(f"透视表「{pivot_name}」生成成功")
                st.rerun()
            except Exception as e:
                st.error(f"透视失败：{e}")

    # 显示已创建的透视表列表
    if data_state.pivot_dfs:
        st.markdown("---")
        st.subheader("已创建的透视表")

        tab_names = list(data_state.pivot_dfs.keys())
        pivot_tabs = st.tabs(tab_names)

        for i, (name, pivot_df) in enumerate(data_state.pivot_dfs.items()):
            with pivot_tabs[i]:
                st.dataframe(pivot_df, use_container_width=True)

                # 下载和删除按钮
                col_dl, col_del = st.columns([1, 1])
                with col_dl:
                    st.download_button(
                        f"📥 下载 {name}",
                        data=get_excel_buffer(pivot_df),
                        file_name=f"{name}.xlsx"
                    )
                with col_del:
                    if st.button(f"🗑️ 删除 {name}", key=f"del_{name}"):
                        del data_state.pivot_dfs[name]
                        if name in data_state.pivot_configs:
                            del data_state.pivot_configs[name]
                        st.rerun()
    else:
        st.info("暂无透视表，请使用上方表单创建")

with tabs[2]:
    st.subheader("数据查询功能")
    
    all_cols = df.columns.tolist()
    
    # 确保查询结果字典存在
    if not hasattr(data_state, "query_results"):
        data_state.query_results = {}
    
    # 组合查询功能
    with st.form("combined_query_form"):
        st.markdown("### 组合查询")
        
        # 查询名称
        query_name = st.text_input("查询结果名称", value=f"查询结果{len(data_state.query_results) + 1}")
        
        # 筛选条件
        st.markdown("#### 1. 筛选条件")
        # 使用滑块替代数字输入，减少频繁重渲染
        filter_count = st.slider("筛选条件数量", min_value=0, max_value=5, value=0, step=1, key="filter_count")
        filters = []
        
        # 预创建所有可能的筛选条件，使用条件显示而非动态创建
        for i in range(5):
            if i < filter_count:
                with st.expander(f"筛选条件 {i+1}"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        # 限制选择框宽度，减少渲染开销
                        filter_col = st.selectbox(f"选择列 {i+1}", options=all_cols, key=f"filter_col_{i}", label_visibility="collapsed")
                        st.caption("选择列")
                    with col2:
                        filter_op = st.selectbox(f"操作 {i+1}", options=["等于", "不等于", "大于", "小于", "大于等于", "小于等于", "包含", "不包含"], key=f"filter_op_{i}", label_visibility="collapsed")
                        st.caption("操作")
                    with col3:
                        filter_value = st.text_input(f"值 {i+1}", key=f"filter_value_{i}", label_visibility="collapsed")
                        st.caption("值")
                    if filter_col and filter_value:
                        filters.append((filter_col, filter_op, filter_value))
        
        st.markdown("---")
        
        # 分组聚合
        st.markdown("#### 2. 分组聚合")
        group_cols = st.multiselect("选择分组列", options=all_cols)
        agg_cols = st.multiselect("选择聚合列", options=all_cols)
        agg_func = st.selectbox("聚合函数", options=["sum", "mean", "count", "min", "max"])
        
        st.markdown("---")
        
        # 排序
        st.markdown("#### 3. 排序")
        sort_col = st.selectbox("选择排序列", options=["无"] + all_cols)
        sort_order = st.radio("排序顺序", options=["升序", "降序"])
        
        st.markdown("---")
        
        # 执行查询
        submitted = st.form_submit_button("执行组合查询")
    
    if submitted:
        try:
            # 检查数据大小
            data_size = len(df)
            if data_size > 1000000:
                st.info(f"处理 {data_size:,} 行数据，正在优化查询...")
            
            # 1. 应用筛选条件
            # 对于大文件，使用更高效的查询方式
            if data_size > 1000000:
                # 构建查询字符串
                query_conditions = []
                for filter_col, filter_op, filter_value in filters:
                    if filter_op == "等于":
                        query_conditions.append(f"`{filter_col}` == '{filter_value}'")
                    elif filter_op == "不等于":
                        query_conditions.append(f"`{filter_col}` != '{filter_value}'")
                    elif filter_op == "大于":
                        try:
                            query_conditions.append(f"`{filter_col}` > {float(filter_value)}")
                        except (ValueError, TypeError):
                            st.warning(f"列 {filter_col} 无法转换为数值类型，跳过该筛选条件")
                    elif filter_op == "小于":
                        try:
                            query_conditions.append(f"`{filter_col}` < {float(filter_value)}")
                        except (ValueError, TypeError):
                            st.warning(f"列 {filter_col} 无法转换为数值类型，跳过该筛选条件")
                    elif filter_op == "大于等于":
                        try:
                            query_conditions.append(f"`{filter_col}` >= {float(filter_value)}")
                        except (ValueError, TypeError):
                            st.warning(f"列 {filter_col} 无法转换为数值类型，跳过该筛选条件")
                    elif filter_op == "小于等于":
                        try:
                            query_conditions.append(f"`{filter_col}` <= {float(filter_value)}")
                        except (ValueError, TypeError):
                            st.warning(f"列 {filter_col} 无法转换为数值类型，跳过该筛选条件")
                    elif filter_op == "包含":
                        query_conditions.append(f"`{filter_col}`.astype(str).str.contains('{filter_value}')")
                    elif filter_op == "不包含":
                        query_conditions.append(f"~`{filter_col}`.astype(str).str.contains('{filter_value}')")
                
                # 执行查询
                if query_conditions:
                    query_str = " and ".join(query_conditions)
                    result = df.query(query_str)
                else:
                    result = df.copy()
            else:
                # 对于小文件，使用原有的过滤方式
                result = df.copy()
                for filter_col, filter_op, filter_value in filters:
                    if filter_op == "等于":
                        result = result[result[filter_col] == filter_value]
                    elif filter_op == "不等于":
                        result = result[result[filter_col] != filter_value]
                    elif filter_op == "大于":
                        # 尝试转换为数值类型
                        try:
                            result = result[result[filter_col] > float(filter_value)]
                        except (ValueError, TypeError):
                            st.warning(f"列 {filter_col} 无法转换为数值类型，跳过该筛选条件")
                    elif filter_op == "小于":
                        try:
                            result = result[result[filter_col] < float(filter_value)]
                        except (ValueError, TypeError):
                            st.warning(f"列 {filter_col} 无法转换为数值类型，跳过该筛选条件")
                    elif filter_op == "大于等于":
                        try:
                            result = result[result[filter_col] >= float(filter_value)]
                        except (ValueError, TypeError):
                            st.warning(f"列 {filter_col} 无法转换为数值类型，跳过该筛选条件")
                    elif filter_op == "小于等于":
                        try:
                            result = result[result[filter_col] <= float(filter_value)]
                        except (ValueError, TypeError):
                            st.warning(f"列 {filter_col} 无法转换为数值类型，跳过该筛选条件")
                    elif filter_op == "包含":
                        result = result[result[filter_col].astype(str).str.contains(filter_value)]
                    elif filter_op == "不包含":
                        result = result[~result[filter_col].astype(str).str.contains(filter_value)]
            
            # 2. 应用分组聚合
            if group_cols and agg_cols:
                # 对于大文件，使用sort=False提高性能
                if data_size > 1000000:
                    result = result.groupby(group_cols, sort=False)[agg_cols].agg(agg_func).reset_index()
                else:
                    result = result.groupby(group_cols)[agg_cols].agg(agg_func).reset_index()
            
            # 3. 应用排序
            if sort_col != "无":
                result = result.sort_values(by=sort_col, ascending=(sort_order == "升序"))
            
            # 保存查询结果
            data_state.query_results[query_name.strip()] = result
            
            # 显示结果（限制显示行数）
            result_size = len(result)
            st.success(f"查询完成，结果 {result_size:,} 行")
            
            # 对于大结果集，只显示前1000行
            if result_size > 1000:
                st.info(f"结果数据较多，仅显示前1000行")
                st.dataframe(result.head(1000), use_container_width=True)
            else:
                st.dataframe(result, use_container_width=True)
            
            st.rerun()
            
        except Exception as e:
            st.error(f"查询失败：{e}")
    
    # 显示已保存的查询结果
    if data_state.query_results:
        st.markdown("---")
        st.subheader("已保存的查询结果")
        
        query_names = list(data_state.query_results.keys())
        query_tabs = st.tabs(query_names)
        
        for i, (name, query_df) in enumerate(data_state.query_results.items()):
            with query_tabs[i]:
                st.dataframe(query_df, use_container_width=True)
                
                # 导出查询结果
                st.markdown("#### 导出查询结果")
                try:
                    buffer = get_excel_buffer(query_df)
                    st.download_button(
                        f"📥 下载 {name}",
                        data=buffer,
                        file_name=f"{name}_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        use_container_width=True
                    )
                except Exception as e:
                    st.error(f"导出失败：{e}")
                
                # 删除查询结果
                if st.button(f"🗑️ 删除 {name}", key=f"del_query_{name}"):
                    del data_state.query_results[name]
                    st.rerun()
    else:
        st.info("暂无查询结果，请使用上方表单创建")