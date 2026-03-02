import pandas as pd
import numpy as np
from datetime import datetime
import streamlit as st
from typing import Dict, List, Optional, Tuple, Any, Union


def get_current_df(data_state) -> Optional[pd.DataFrame]:
    """获取当前数据框"""
    if data_state.cleaned_df is not None: 
        return data_state.cleaned_df
    elif data_state.merged_df is not None: 
        return data_state.merged_df
    elif data_state.matched_df is not None: 
        return data_state.matched_df
    elif data_state.main_df is not None: 
        return data_state.main_df
    return None


def xlookup_match(
    main_df: pd.DataFrame, 
    aux_df: pd.DataFrame, 
    main_lookup_col: str, 
    aux_lookup_col: str, 
    return_col: str, 
    match_mode: str = "精确匹配"
) -> Tuple[pd.DataFrame, int, str, str]:
    """XLOOKUP 匹配
    
    Args:
        main_df: 主数据框
        aux_df: 辅助数据框
        main_lookup_col: 主表查找列
        aux_lookup_col: 辅助表查找列
        return_col: 返回列
        match_mode: 匹配模式："精确匹配" 或 "模糊匹配（包含）"
    
    Returns:
        匹配后的数据框，匹配数量，新列名，日志信息
    """
    try:
        # 验证输入
        if main_lookup_col not in main_df.columns:
            raise ValueError(f"主表中不存在列: {main_lookup_col}")
        if aux_lookup_col not in aux_df.columns:
            raise ValueError(f"辅助表中不存在列: {aux_lookup_col}")
        if return_col not in aux_df.columns:
            raise ValueError(f"辅助表中不存在列: {return_col}")
        
        df = main_df.copy()
        new_col_name = f"XLOOKUP_{return_col}"

        # 性能警告
        if match_mode == "模糊匹配（包含）" and len(df) > 100_000:
            st.warning("数据量超过10万行，模糊匹配可能极慢，已自动切换为精确匹配")
            match_mode = "精确匹配"

        if match_mode == "精确匹配":
            match_dict = dict(zip(aux_df[aux_lookup_col], aux_df[return_col]))
            df[new_col_name] = df[main_lookup_col].map(match_dict)
        else:
            # 限制模糊匹配在较小数据集上使用
            if len(aux_df) > 5000:
                st.warning(
                    "辅助表行数超过 5000 行，模糊匹配开销过大，已自动切换为精确匹配。"
                )
                match_mode = "精确匹配"
                match_dict = dict(zip(aux_df[aux_lookup_col], aux_df[return_col]))
                df[new_col_name] = df[main_lookup_col].map(match_dict)
            else:
                st.warning("模糊匹配较慢，请耐心等待...")
                # 向量化优化：预计算辅助表的查找列，减少重复操作
                aux_vals = aux_df[aux_lookup_col].astype(str).str.lower().str.strip()
                main_vals = df[main_lookup_col].astype(str).str.lower().str.strip()

                # 构建键值对列表，用于模糊匹配
                key_value_pairs = list(zip(aux_vals, aux_df[return_col]))
                # 使用列表推导式替代apply，提高性能
                results = []
                for x in main_vals:
                    found = False
                    for key, value in key_value_pairs:
                        if x in key:
                            results.append(value)
                            found = True
                            break
                    if not found:
                        results.append(np.nan)
                df[new_col_name] = results

        match_count = int(df[new_col_name].notna().sum())
        log = f"[{datetime.now():%H:%M:%S}] {match_mode}完成，匹配 {match_count:,} 行，新列：{new_col_name}\n"
        return df, match_count, new_col_name, log
    except Exception as e:
        st.error(f"XLOOKUP 匹配失败: {str(e)}")
        return main_df, 0, "", f"错误: {str(e)}"


def clean_finance_data(df: pd.DataFrame, config: Dict[str, Any]) -> Tuple[pd.DataFrame, str]:
    """清洗财务数据
    
    Args:
        df: 原始数据框
        config: 清洗配置
    
    Returns:
        清洗后的数据框，日志信息
    """
    try:
        df_clean = df.copy()
        log = ""

        # 删除全空行
        before = len(df_clean)
        df_clean = df_clean.dropna(how='all')
        if before > len(df_clean):
            log += f"✅ 删除全空行：{before - len(df_clean)} 行\n"

        # 删除重复行
        if config.get("remove_dup", False):
            before = len(df_clean)
            df_clean = df_clean.drop_duplicates()
            log += f"✅ 删除重复行：{before - len(df_clean)} 行\n"

        # 日期列转换
        date_col = config.get("date_col", "无")
        if date_col != "无" and date_col in df_clean.columns:
            df_clean[date_col] = pd.to_datetime(df_clean[date_col], errors='coerce')
            log += f"✅ 日期列「{date_col}」转换完成\n"

        # 金额列转换
        amount_col = config.get("amount_col", "无")
        if amount_col != "无" and amount_col in df_clean.columns:
            # 移除货币符号和逗号
            df_clean[amount_col] = pd.to_numeric(
                df_clean[amount_col].astype(str).str.replace(r'[¥$ ,]', '', regex=True),
                errors='coerce'
            )
            log += f"✅ 金额列「{amount_col}」转换完成\n"

        log += f"✅ 清洗完成，剩余 {len(df_clean):,} 行"
        return df_clean, log
    except Exception as e:
        st.error(f"数据清洗失败: {str(e)}")
        return df, f"错误: {str(e)}"


def create_pivot_table(
    df: pd.DataFrame, 
    index_cols: List[str], 
    values_cols: List[str], 
    columns_cols: Optional[List[str]] = None, 
    aggfunc: Union[str, Dict[str, str]] = 'sum'
) -> pd.DataFrame:
    """创建透视表
    
    Args:
        df: 数据源
        index_cols: 行索引列
        values_cols: 值列
        columns_cols: 列索引列
        aggfunc: 聚合函数
    
    Returns:
        透视表数据框
    """
    try:
        if not index_cols or not values_cols:
            raise ValueError("至少需要行索引和值字段")

        # 验证列是否存在
        for col in index_cols + values_cols:
            if col not in df.columns:
                raise ValueError(f"数据框中不存在列: {col}")
        if columns_cols:
            for col in columns_cols:
                if col not in df.columns:
                    raise ValueError(f"数据框中不存在列: {col}")

        # 检查数据大小
        data_size = len(df)
        if data_size > 1000000:
            st.info(f"处理 {data_size:,} 行数据，正在优化透视表生成...")
            
            # 对于大文件，使用更高效的方式
            # 1. 只选择需要的列，减少内存使用
            required_cols = index_cols + values_cols
            if columns_cols:
                required_cols.extend(columns_cols)
            df_subset = df[required_cols].copy()
            
            # 2. 对于分类列，转换为category类型以减少内存
            for col in index_cols + (columns_cols or []):
                if df_subset[col].dtype == 'object':
                    df_subset[col] = df_subset[col].astype('category')
        else:
            df_subset = df

        if not columns_cols or len(columns_cols) == 0:
            pivot = pd.pivot_table(df_subset, values=values_cols, index=index_cols, aggfunc=aggfunc, fill_value=0).reset_index()
        else:
            pivot = pd.pivot_table(
                df_subset, values=values_cols, index=index_cols, columns=columns_cols,
                aggfunc=aggfunc, fill_value=0
            )
            # MultiIndex 扁平化
            if isinstance(pivot.columns, pd.MultiIndex):
                pivot.columns = ['_'.join(map(str, col)).strip() for col in pivot.columns.values]
            pivot = pivot.reset_index()

        return pivot
    except Exception as e:
        st.error(f"创建透视表失败: {str(e)}")
        raise


def check_data_types(df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """检查数据类型问题
    
    Args:
        df: 数据框
    
    Returns:
        存在类型问题的列及其信息
    """
    issues = {}
    try:
        # 对大数据集只在采样子集上检查，避免性能问题
        sample_df = df
        if len(df) > 5000:
            sample_df = df.sample(n=5000, random_state=42)

        for col in sample_df.columns:
            types = sample_df[col].apply(type).unique()
            if len(types) > 1:
                issues[col] = {
                    'types': [t.__name__ for t in types],
                    'examples': sample_df[col].dropna().head(3).tolist()
                }
    except Exception as e:
        st.error(f"检查数据类型失败: {str(e)}")
    return issues


def check_missing_values(df: pd.DataFrame, columns: Optional[List[str]] = None) -> Dict[str, int]:
    """检查缺失值
    
    Args:
        df: 数据框
        columns: 要检查的列
    
    Returns:
        存在缺失值的列及其缺失数量
    """
    try:
        if columns is None:
            columns = df.columns
        return {col: int(df[col].isnull().sum()) for col in columns if df[col].isnull().sum() > 0}
    except Exception as e:
        st.error(f"检查缺失值失败: {str(e)}")
        return {}


def check_duplicates_in_column(df: pd.DataFrame, column: str) -> Optional[Dict[str, Any]]:
    """检查列中的重复值
    
    Args:
        df: 数据框
        column: 要检查的列
    
    Returns:
        重复值信息
    """
    try:
        if column not in df.columns:
            st.warning(f"列 '{column}' 不存在")
            return None
        duplicated = df[column].duplicated(keep=False)
        return {
            'total_duplicates': int(duplicated.sum()),
            'duplicate_values': df[duplicated][column].value_counts().to_dict(),
            'data': df[duplicated]
        }
    except Exception as e:
        st.error(f"检查重复值失败: {str(e)}")
        return None