# -*- coding: utf-8 -*-
"""
FinDash Pro - 主入口
仅用于初始化会话状态和导航提示
"""
import streamlit as st
from config.settings import PAGE_CONFIG, APP_TITLE, APP_SUBTITLE, COPYRIGHT, DataState
from utils import init_session_state

st.set_page_config(**PAGE_CONFIG)
st.title(APP_TITLE)
st.subheader(APP_SUBTITLE)
st.markdown("---")

# 检查依赖项
import importlib
missing_deps = []
deps = ["streamlit", "pandas", "numpy", "plotly", "openpyxl", "pyarrow"]
for dep in deps:
    try:
        importlib.import_module(dep)
    except ImportError:
        missing_deps.append(dep)

if missing_deps:
    st.error(f"缺少以下依赖项: {', '.join(missing_deps)}")
    st.info("请运行: pip install " + " ".join(missing_deps))
    st.stop()

# 初始化会话状态
data_state = init_session_state()

st.info("👈 请从左侧边栏选择功能页面开始工作")
st.markdown("""
### 页面说明
- **1. 数据获取**：上传主表/辅助表
- **2. 数据清洗**：手动选择日期/金额列，执行基础清洗，检查数据质量
- **3. 数据分析**：对清洗后数据进行数据透视
- **4. 数据可视化**：手动选择坐标轴，自由绘图
- **5. 模板预处理**：保存/加载完整处理模板
""")
st.caption(COPYRIGHT)