# -*- coding: utf-8 -*-
"""
数据清洗页面：执行基础清洗、数据质量检查、多表关联与合并、字段处理、数据查询
"""
import streamlit as st
import pandas as pd
from datetime import datetime
from utils import (
    get_current_df, clean_finance_data, xlookup_match,
    check_data_types, check_missing_values, check_duplicates_in_column,
    get_excel_buffer, init_session_state
)
from config.settings import MERGE_HOW_MAP, MATCH_MODE, suggest_column_mapping

st.set_page_config(page_title="数据清洗", page_icon="🧼", layout="wide")
st.title("🧼 数据清洗")
st.markdown("---")

# 初始化会话状态
data_state = init_session_state()
current_df = get_current_df(data_state)

if current_df is None:
    st.warning("请先在「数据获取」页面导入数据")
    st.stop()

# 初始化操作历史记录
if "history" not in st.session_state:
    st.session_state.history = []

# 保存当前状态到历史记录
def save_to_history():
    # 对于大文件，不保存完整数据，只保存操作类型和参数
    # 这样可以避免内存溢出
    history_entry = {
        "operation": "general",
        "timestamp": datetime.now().isoformat(),
        # 只保存数据的基本信息，不保存完整数据
        "data_info": {
            "current_df_shape": current_df.shape if current_df is not None else None,
            "cleaned_df_shape": data_state.cleaned_df.shape if data_state.cleaned_df is not None else None,
            "merged_df_shape": data_state.merged_df.shape if data_state.merged_df is not None else None,
            "matched_df_shape": data_state.matched_df.shape if data_state.matched_df is not None else None,
            "query_result_shape": getattr(data_state, "query_result", None).shape if hasattr(data_state, "query_result") else None
        }
    }
    st.session_state.history.append(history_entry)
    # 限制历史记录长度
    if len(st.session_state.history) > 5:  # 减少历史记录数量以节省内存
        st.session_state.history.pop(0)

# 撤回至上一步
def undo():
    if st.session_state.history:
        st.session_state.history.pop()
        # 对于大文件，我们只记录操作历史，不保存完整数据
        # 因此撤销操作只是清除最后一条历史记录
        st.success("已记录撤回操作")
        # 注意：由于内存限制，我们无法恢复到之前的数据状态
        # 对于大文件操作，建议在执行前确认操作的必要性
        st.info("提示：对于大文件，撤销操作仅清除历史记录，不会恢复数据状态")
        st.rerun()
    else:
        st.warning("没有可撤回的操作")

# 侧边栏操作
with st.sidebar:
    st.header("操作历史")
    if st.button("🔙 撤回至上一步"):
        undo()
    st.write(f"历史操作数: {len(st.session_state.history)}")
    
    st.markdown("---")
    st.header("快速操作")
    if st.button("⏭️ 跳过清洗，直接进入数据分析"):
        data_state.cleaned_df = current_df
        st.success("已跳过清洗，数据已准备就绪")
        st.info("请前往「数据分析」页面继续操作")

# ===== 主界面标签页 =====
tabs = st.tabs([
    "📋 原始数据", 
    "🧹 基础检查", 
    "🔗 多表关联与合并", 
    "🔧 字段处理", 
    "📊 结果预览"
])

# --- 标签页1：原始数据 ---
with tabs[0]:
    st.subheader("原始数据预览")
    st.dataframe(current_df.head(5000), use_container_width=True)
    st.markdown(f"**数据基本信息**")
    st.write(f"总行数: {len(current_df):,}")
    st.write(f"总列数: {len(current_df.columns)}")
    st.write(f"列名: {', '.join(current_df.columns.tolist())}")

# --- 标签页2：基础检查 ---
with tabs[1]:
    st.subheader("基础检查功能")
    
    # 重复行检查与处理
    st.markdown("### 1. 重复行处理")
    all_cols = current_df.columns.tolist()
    dup_check_cols = st.multiselect("选择用于检查重复行的列", options=all_cols, default=all_cols)
    if dup_check_cols:
        # 对于大文件，先检查数据量，避免内存问题
        if len(current_df) > 1000000:
            st.info("数据量较大，正在快速检查重复行...")
            # 对于超大文件，只检查前100万行
            sample_df = current_df.head(1000000)
            dup_rows = sample_df.duplicated(subset=dup_check_cols, keep=False)
            total_dups = dup_rows.sum()
            if total_dups > 0:
                st.warning(f"在前100万行中发现 {total_dups} 行重复数据")
                with st.expander("查看重复行样例"):
                    st.dataframe(sample_df[dup_rows].head(100), use_container_width=True)
            else:
                st.success("在前100万行中未发现重复行")
        else:
            dup_rows = current_df.duplicated(subset=dup_check_cols, keep=False)
            total_dups = dup_rows.sum()
            if total_dups > 0:
                st.warning(f"发现 {total_dups} 行重复数据")
                with st.expander("查看重复行"):
                    # 只显示前1000行重复数据，避免内存问题
                    st.dataframe(current_df[dup_rows].head(1000), use_container_width=True)
            else:
                st.success("未发现重复行")
        
        dup_action = st.radio("重复行处理方式", options=["保留所有", "删除重复行（保留第一个）", "删除重复行（保留最后一个）", "删除所有重复行"])
        if st.button("执行重复行处理"):
            save_to_history()
            if dup_action == "保留所有":
                st.info("未执行任何操作")
            elif dup_action == "删除重复行（保留第一个）":
                data_state.cleaned_df = current_df.drop_duplicates(subset=dup_check_cols, keep="first")
                st.success(f"已删除重复行，保留第一个，剩余 {len(data_state.cleaned_df):,} 行")
            elif dup_action == "删除重复行（保留最后一个）":
                data_state.cleaned_df = current_df.drop_duplicates(subset=dup_check_cols, keep="last")
                st.success(f"已删除重复行，保留最后一个，剩余 {len(data_state.cleaned_df):,} 行")
            elif dup_action == "删除所有重复行":
                data_state.cleaned_df = current_df[~current_df.duplicated(subset=dup_check_cols, keep=False)]
                # 优化数据类型，减少内存使用
                data_state.cleaned_df = data_state.optimize_data_types(data_state.cleaned_df)
                # 清理未使用的数据，释放内存
                data_state.clear_unused_data()
                st.success(f"已删除所有重复行，剩余 {len(data_state.cleaned_df):,} 行")
    
    st.markdown("---")
    
    # 缺失值检查
    st.markdown("### 2. 缺失值检查")
    missing_check_cols = st.multiselect("选择要检查缺失值的列", options=all_cols, default=all_cols)
    if missing_check_cols:
        # 优化缺失值检查，使用更高效的方法
        missing_stats = current_df[missing_check_cols].isnull().sum()
        missing_stats = missing_stats[missing_stats > 0]
        if not missing_stats.empty:
            st.warning("发现缺失值")
            st.dataframe(missing_stats.to_frame("缺失数"), use_container_width=True)
        else:
            st.success("未发现缺失值")
    
    st.markdown("---")
    
    # 数据类型检查
    st.markdown("### 3. 数据类型一致性检查")
    type_check_cols = st.multiselect("选择要检查数据类型的列", options=all_cols, default=all_cols)
    if type_check_cols:
        # 对于大文件，只检查前10000行的数据类型
        check_rows = min(10000, len(current_df))
        sample_df = current_df.head(check_rows)
        
        for col in type_check_cols:
            # 排除标题行，检查数据行的类型
            data_series = sample_df[col].dropna()
            if len(data_series) > 0:
                # 更高效的类型检查方法
                types = set()
                for val in data_series[:1000]:  # 只检查前1000个非空值
                    types.add(type(val))
                if len(types) > 1:
                    st.warning(f"列 `{col}` 包含多种数据类型: {[t.__name__ for t in types]}")
                else:
                    st.success(f"列 `{col}` 数据类型一致: {list(types)[0].__name__}")

# --- 标签页3：多表关联与合并 ---
with tabs[2]:
    st.subheader("多表关联与合并功能")
    
    # 横向拼接（关联）
    st.markdown("### 1. 横向拼接（关联）")
    if not data_state.aux_dfs:
        st.warning("请先在「数据获取」页面上传辅助表")
    else:
        aux_name = st.selectbox("选择辅助表", options=list(data_state.aux_dfs.keys()))
        aux_df = data_state.aux_dfs[aux_name]

        # 检查数据大小
        main_rows = len(current_df)
        aux_rows = len(aux_df)
        
        if main_rows > 1000000 or aux_rows > 1000000:
            st.warning(f"主表 {main_rows:,} 行，辅助表 {aux_rows:,} 行，关联操作可能耗时较长")
            st.info("建议：对于大表关联，确保连接键有索引，或考虑使用更高效的连接方式")

        # 自动建议匹配列
        main_cols = current_df.columns.tolist()
        aux_cols = aux_df.columns.tolist()
        suggestions = suggest_column_mapping(main_cols, aux_cols)

        st.markdown("**建议匹配列**")
        if suggestions:
            for m, a_list in suggestions.items():
                st.write(f"主表 `{m}` 可能匹配辅助表: {a_list}")
        else:
            st.info("未发现明显相似的列名，请手动选择")

        how = st.selectbox("连接方式", options=list(MERGE_HOW_MAP.keys()))
        left_on = st.selectbox("主表连接键", options=main_cols)
        right_on = st.selectbox("辅助表连接键", options=aux_cols)

        if st.button("执行横向拼接"):
            save_to_history()
            try:
                # 优化合并操作
                # 对于大表，创建索引以提高合并速度
                if main_rows > 100000 or aux_rows > 100000:
                    st.info("正在优化合并操作...")
                    # 为连接键创建索引
                    current_df_indexed = current_df.set_index(left_on)
                    aux_df_indexed = aux_df.set_index(right_on)
                    
                    # 使用join方法，可能更高效
                    merged = current_df_indexed.join(aux_df_indexed, how=MERGE_HOW_MAP[how], rsuffix='_辅')
                    merged = merged.reset_index()  # 恢复原始索引
                else:
                    # 对于小表，使用常规merge
                    merged = pd.merge(current_df, aux_df, left_on=left_on, right_on=right_on,
                                      how=MERGE_HOW_MAP[how], suffixes=('_主', '_辅'))
                
                data_state.merged_df = merged
                st.success(f"横向拼接成功，结果 {len(merged):,} 行")
                # 只显示前1000行，避免内存问题
                st.dataframe(merged.head(1000), use_container_width=True)
            except Exception as e:
                st.error(f"拼接失败：{e}")
    
    st.markdown("---")
    
    # 纵向拼接（追加）
    st.markdown("### 2. 纵向拼接（追加）")
    if not data_state.aux_dfs:
        st.warning("请先在「数据获取」页面上传辅助表")
    else:
        append_aux_names = st.multiselect("选择要追加的辅助表", options=list(data_state.aux_dfs.keys()))
        if append_aux_names:
            if st.button("执行纵向拼接"):
                save_to_history()
                try:
                    # 先复制主表
                    appended = current_df.copy()
                    # 追加选中的辅助表
                    for aux_name in append_aux_names:
                        aux_df = data_state.aux_dfs[aux_name]
                        # 只保留与主表相同的列
                        common_cols = list(set(appended.columns) & set(aux_df.columns))
                        if common_cols:
                            appended = pd.concat([appended[common_cols], aux_df[common_cols]], ignore_index=True)
                            st.success(f"已追加表 `{aux_name}`，当前总行数：{len(appended):,}")
                        else:
                            st.warning(f"表 `{aux_name}` 与主表无共同列，跳过")
                    
                    data_state.merged_df = appended
                    st.success(f"纵向拼接完成，结果 {len(appended):,} 行")
                    st.dataframe(appended.head(1000), use_container_width=True)
                except Exception as e:
                    st.error(f"拼接失败：{e}")

# --- 标签页4：字段处理 ---
with tabs[3]:
    st.subheader("字段拆分与合并功能")
    
    # 字段拆分
    st.markdown("### 1. 字段拆分")
    split_col = st.selectbox("选择要拆分的列", options=all_cols)
    if split_col:
        delimiter = st.text_input("分隔符", value=",")
        new_cols = st.text_input("新列名（用逗号分隔）", value=f"{split_col}_1,{split_col}_2")
        if st.button("执行字段拆分"):
            save_to_history()
            try:
                new_col_list = [col.strip() for col in new_cols.split(",")]
                split_result = current_df[split_col].str.split(delimiter, expand=True)
                # 只取需要的列数
                split_result = split_result.iloc[:, :len(new_col_list)]
                split_result.columns = new_col_list
                # 合并回原数据
                result_df = pd.concat([current_df, split_result], axis=1)
                data_state.cleaned_df = result_df
                # 优化数据类型，减少内存使用
                data_state.cleaned_df = data_state.optimize_data_types(data_state.cleaned_df)
                # 清理未使用的数据，释放内存
                data_state.clear_unused_data()
                st.success(f"字段拆分完成，新增 {len(new_col_list)} 列")
                st.dataframe(result_df.head(1000), use_container_width=True)
            except Exception as e:
                st.error(f"拆分失败：{e}")
    
    st.markdown("---")
    
    # 字段合并
    st.markdown("### 2. 字段合并")
    merge_cols = st.multiselect("选择要合并的列", options=all_cols)
    if merge_cols:
        merge_delimiter = st.text_input("合并分隔符", value=" ")
        new_col_name = st.text_input("新列名", value="merged_column")
        if st.button("执行字段合并"):
            save_to_history()
            try:
                result_df = current_df.copy()
                result_df[new_col_name] = result_df[merge_cols].astype(str).agg(merge_delimiter.join, axis=1)
                data_state.cleaned_df = result_df
                # 优化数据类型，减少内存使用
                data_state.cleaned_df = data_state.optimize_data_types(data_state.cleaned_df)
                # 清理未使用的数据，释放内存
                data_state.clear_unused_data()
                st.success(f"字段合并完成，新增列 `{new_col_name}`")
                st.dataframe(result_df.head(1000), use_container_width=True)
            except Exception as e:
                st.error(f"合并失败：{e}")

# --- 标签页5：结果预览 ---
with tabs[4]:
    st.subheader("结果预览与导出")
    
    # 选择要预览的数据
    data_options = ["原始数据"]
    if data_state.cleaned_df is not None:
        data_options.append("清洗后数据")
    if data_state.merged_df is not None:
        data_options.append("合并后数据")
    if data_state.matched_df is not None:
        data_options.append("匹配后数据")
    
    selected_data = st.selectbox("选择要预览的数据", options=data_options)
    
    # 显示选中的数据
    if selected_data == "原始数据":
        display_df = current_df
    elif selected_data == "清洗后数据":
        display_df = data_state.cleaned_df
    elif selected_data == "合并后数据":
        display_df = data_state.merged_df
    elif selected_data == "匹配后数据":
        display_df = data_state.matched_df
    
    st.dataframe(display_df.head(5000), use_container_width=True)
    
    # 导出功能
    st.markdown("---")
    st.subheader("数据导出")
    if st.button("📥 下载当前数据", type="primary"):
        try:
            buffer = get_excel_buffer(display_df)
            st.download_button(
                "下载 Excel 文件",
                data=buffer,
                file_name=f"数据_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                use_container_width=True
            )
        except Exception as e:
            st.error(f"导出失败：{e}")