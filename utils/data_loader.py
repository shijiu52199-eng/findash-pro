import pandas as pd
import streamlit as st
import numpy as np
from .dtype_utils import optimize_dtypes

@st.cache_data(show_spinner=False, ttl=3600)
def get_sample_data():
    np.random.seed(42)
    sample_data = {
        "日期": pd.date_range(start="2025-01-01", end="2025-12-31", periods=100),
        "金额": np.random.randint(-10000, 50000, size=100),
        "类型": np.random.choice(["收入", "支出"], size=100),
        "科目": np.random.choice(["主营业务收入", "销售费用", "管理费用", "财务费用"], size=100),
    }
    return pd.DataFrame(sample_data)

def load_uploaded_file(uploaded_file, large_mode=True, nrows=None, usecols=None, chunk_size: int = 100000):
    """
    加载上传的文件，支持CSV和Excel。
    若large_mode=True且为CSV，则分块读取并优化内存使用。
    
    参数:
    - uploaded_file: 上传的文件对象
    - large_mode: 是否启用大文件模式（默认True）
    - nrows: 读取的行数限制（None表示读取所有）
    - usecols: 需要读取的列（None表示读取所有）
    """
    try:
        # 对于真实的上传文件对象
        file_size = uploaded_file.size / (1024 * 1024)  # MB
    except AttributeError:
        # 对于BytesIO对象（测试用）
        file_size = len(uploaded_file.getvalue()) / (1024 * 1024)  # MB
    
    if file_size > 100:
        st.warning(f"⚠️ 文件大小 {file_size:.1f} MB，加载可能较慢，建议使用CSV格式并分批处理。")

    try:
        if uploaded_file.name.endswith(".csv"):
            # 优化CSV读取
            if large_mode and not nrows:
                # 大文件模式：使用默认引擎进行分块读取
                csv_options = {
                    "low_memory": False  # 禁用低内存模式以提高类型推断准确性
                }

                if usecols:
                    csv_options["usecols"] = usecols

                chunks = []
                for chunk in pd.read_csv(uploaded_file, chunksize=chunk_size, **csv_options):
                    chunks.append(chunk)
                df = pd.concat(chunks, ignore_index=True)
                # 只在合并后做一次类型优化，避免重复开销
                df = optimize_dtypes(df)
            else:
                # 小文件模式：使用pyarrow引擎加速
                csv_options = {
                    "engine": "pyarrow",  # 使用pyarrow引擎加速
                    "dtype_backend": "pyarrow",  # 使用pyarrow数据类型减少内存
                    "low_memory": False,  # 禁用低内存模式以提高类型推断准确性
                }

                if usecols:
                    csv_options["usecols"] = usecols

                if nrows:
                    csv_options["nrows"] = nrows

                # 直接读取
                df = pd.read_csv(uploaded_file, **csv_options)
                if large_mode:
                    df = optimize_dtypes(df)
        elif uploaded_file.name.endswith((".xlsx", ".xls")):
            # Excel文件处理
            excel_options = {"engine": "openpyxl"}
            if usecols:
                excel_options["usecols"] = usecols
            if nrows:
                excel_options["nrows"] = nrows

            df = pd.read_excel(uploaded_file, **excel_options)
            if len(df) > 500_000:
                st.warning("⚠️ Excel超过50万行，建议转CSV以提高性能，或在加载时限制预览行数。")
            if large_mode:
                df = optimize_dtypes(df)
        else:
            raise ValueError(f"不支持格式：{uploaded_file.name}")

        # 预览警告
        if len(df) > 500_000:
            st.warning(f"⚠️ 大文件（{len(df):,}行），预览仅显示前5000行")
        return df
    except Exception as e:
        st.error(f"文件加载失败：{e}")
        return None


def optimize_dtypes(df):
    """
    优化DataFrame的数据类型以减少内存使用
    """
    # 优化数值类型
    for col in df.select_dtypes(include=['int64']).columns:
        df[col] = pd.to_numeric(df[col], downcast='integer')
    
    for col in df.select_dtypes(include=['float64']).columns:
        df[col] = pd.to_numeric(df[col], downcast='float')
    
    # 优化字符串类型
    for col in df.select_dtypes(include=['object']).columns:
        # 检查唯一值比例
        if len(df[col].unique()) / len(df) < 0.5:
            df[col] = df[col].astype('category')
    
    return df