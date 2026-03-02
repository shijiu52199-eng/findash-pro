# -*- coding: utf-8 -*-
"""
月度业绩表处理页面
提供模板构建和模板复用的用户界面
"""
import streamlit as st
import pandas as pd
from datetime import datetime
import os

from utils.performance_workflow_manager import PerformanceWorkflowManager
from utils.performance_template_manager import PerformanceTemplateManager

st.set_page_config(page_title="月度业绩表处理", page_icon="📊", layout="wide")
st.title("📊 月度业绩表处理")
st.markdown("---")

# ===== 使用说明 =====
with st.expander("💡 使用说明", expanded=False):
    st.markdown("""
    **系统功能：**
    1. **模板构建**：以上月业绩表为基准，固化全流程为标准化模板
    2. **模板复用**：本月业绩表直接复用模板，一键完成全流程处理
    
    **工作流程：**
    - **模板构建阶段**：上传上月业绩表 → 配置处理规则 → 生成模板 → 校验模板
    - **模板复用阶段**：上传本月业绩表 → 选择模板 → 一键应用 → 查看结果
    
    **输出结果：**
    - 原始数据备份
    - 清洗后数据
    - 异常数据日志
    - 分析结果
    - 可视化图表（PNG、PDF、Excel三种格式）
    """)

# ===== 主功能区域 =====
tab1, tab2 = st.tabs(["模板构建", "模板复用"])

# ==================== 模板构建 ====================
with tab1:
    st.header("🔧 模板构建")
    st.markdown("以上月业绩表为基准，固化全流程为标准化模板")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("1. 数据上传")
        st.markdown("上传上月业绩表文件（必须包含：销售明细、员工信息、产品信息）")
        
        uploaded_file = st.file_uploader(
            "选择上月业绩表文件 (Excel)",
            type=["xlsx", "xls"],
            key="template_build_upload"
        )
        
        if uploaded_file is not None:
            st.success(f"✅ 文件已上传：{uploaded_file.name}")
            
            # 保存临时文件
            temp_dir = "temp_uploads"
            os.makedirs(temp_dir, exist_ok=True)
            temp_path = os.path.join(temp_dir, uploaded_file.name)
            with open(temp_path, 'wb') as f:
                f.write(uploaded_file.getbuffer())
            
            st.info(f"临时保存路径：{temp_path}")
    
    with col2:
        st.subheader("2. 模板配置")
        st.markdown("配置模板的处理规则")
        
        with st.form("template_config_form"):
            year = st.number_input("年份", value=datetime.now().year, min_value=2020, max_value=2030)
            month = st.number_input("月份", value=datetime.now().month, min_value=1, max_value=12)
            
            st.markdown("**筛选配置**")
            filter_region = st.multiselect(
                "区域筛选（可选）",
                options=["华东", "华南", "华北", "西南", "西北"],
                key="filter_region"
            )
            filter_category = st.selectbox(
                "产品类别筛选（可选）",
                options=["无", "硬件", "软件", "服务"],
                key="filter_category"
            )
            
            col_date1, col_date2 = st.columns(2)
            with col_date1:
                start_date = st.date_input("开始日期", key="start_date")
            with col_date2:
                end_date = st.date_input("结束日期", key="end_date")
            
            st.markdown("**其他配置**")
            last_month_data_path = st.text_input(
                "上月数据路径（用于环比计算，可选）",
                placeholder="/path/to/last_month.xlsx",
                key="last_month_data_path"
            )
            
            config = {
                "filter": {
                    "region": filter_region,
                    "product_category": filter_category if filter_category != "无" else None,
                    "date_range": (str(start_date), str(end_date)) if start_date and end_date else None
                },
                "last_month_data_path": last_month_data_path if last_month_data_path else None
            }
            
            submitted = st.form_submit_button("🚀 开始构建模板", type="primary", use_container_width=True)
            
            if submitted and uploaded_file is not None:
                st.session_state.template_build_config = config
                st.session_state.template_build_year = year
                st.session_state.template_build_month = month
                st.session_state.template_build_path = temp_path
                st.success("配置已保存，点击下方按钮开始构建")
    
    st.markdown("---")
    
    if "template_build_path" in st.session_state and os.path.exists(st.session_state.template_build_path):
        st.subheader("3. 执行构建")
        
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            if st.button("🔨 构建模板", type="primary", use_container_width=True):
                with st.spinner("正在构建模板，请稍候..."):
                    try:
                        workflow = PerformanceWorkflowManager(
                            st.session_state.template_build_year,
                            st.session_state.template_build_month
                        )
                        
                        success, results = workflow.build_template(
                            st.session_state.template_build_path,
                            st.session_state.template_build_config
                        )
                        
                        if success:
                            st.success("🎉 模板构建成功！")
                            st.session_state.template_build_results = results
                        else:
                            st.error("❌ 模板构建失败！")
                            for error in results.get("errors", []):
                                st.error(error)
                    except Exception as e:
                        st.error(f"❌ 构建过程中发生错误：{str(e)}")
        
        with col2:
            if st.button("📊 查看结果", use_container_width=True):
                if "template_build_results" in st.session_state:
                    results = st.session_state.template_build_results
                    st.session_state.show_results = True
                    st.rerun()
        
        with col3:
            if st.button("🔄 重置", use_container_width=True):
                for key in list(st.session_state.keys()):
                    if key.startswith("template_build"):
                        del st.session_state[key]
                st.success("已重置")
                st.rerun()
    
    # 显示结果
    if st.session_state.get("show_results", False) and "template_build_results" in st.session_state:
        st.markdown("---")
        st.subheader("📋 构建结果")
        
        results = st.session_state.template_build_results
        
        # 显示进度
        st.markdown("### 处理进度")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("数据验证", "✅ 完成" if "validation_summary" in results else "⏳ 待处理")
        with col2:
            st.metric("数据清洗", "✅ 完成" if "cleaning_summary" in results else "⏳ 待处理")
        with col3:
            st.metric("数据处理", "✅ 完成" if "processing_summary" in results else "⏳ 待处理")
        with col4:
            st.metric("数据分析", "✅ 完成" if "analysis_summary" in results else "⏳ 待处理")
        
        # 显示文件路径
        st.markdown("### 生成的文件")
        if "file_paths" in results:
            for file_type, file_path in results["file_paths"].items():
                st.write(f"- **{file_type}**: `{file_path}`")
        
        # 显示模板信息
        if "template" in results:
            template = results["template"]
            st.markdown("### 模板信息")
            st.json(template, expanded=False)
        
        # 显示日志
        st.markdown("### 处理日志")
        if "errors" in results and results["errors"]:
            st.error("错误信息：")
            for error in results["errors"]:
                st.error(f"- {error}")
        
        if "warnings" in results and results["warnings"]:
            st.warning("警告信息：")
            for warning in results["warnings"]:
                st.warning(f"- {warning}")

# ==================== 模板复用 ====================
with tab2:
    st.header("🔄 模板复用")
    st.markdown("本月业绩表直接复用模板，一键完成全流程处理")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("1. 选择模板")
        st.markdown("从已保存的模板中选择要应用的模板")
        
        template_manager = PerformanceTemplateManager()
        templates = template_manager.list_templates()
        
        if not templates:
            st.info("📋 暂无可用模板，请先在「模板构建」页面创建模板")
        else:
            selected_template = st.selectbox(
                "选择模板",
                options=templates,
                key="template_select"
            )
            
            if selected_template:
                template = template_manager.load_template(selected_template)
                if template:
                    st.markdown(f"""
                    **模板信息：**
                    - 名称：{template['name']}
                    - 版本：{template['version']}
                    - 创建时间：{template['created_at']}
                    - 适用月份：{template['year']}年{template['month']}月
                    """)
                    
                    with st.expander("📄 查看模板详细配置", expanded=False):
                        st.json(template, expanded=False)
    
    with col2:
        st.subheader("2. 上传本月数据")
        st.markdown("上传本月业绩表文件")
        
        uploaded_file = st.file_uploader(
            "选择本月业绩表文件 (Excel)",
            type=["xlsx", "xls"],
            key="template_apply_upload"
        )
        
        if uploaded_file is not None:
            st.success(f"✅ 文件已上传：{uploaded_file.name}")
            
            # 保存临时文件
            temp_dir = "temp_uploads"
            os.makedirs(temp_dir, exist_ok=True)
            temp_path = os.path.join(temp_dir, uploaded_file.name)
            with open(temp_path, 'wb') as f:
                f.write(uploaded_file.getbuffer())
            
            st.info(f"临时保存路径：{temp_path}")
    
    st.markdown("---")
    
    if "template_apply_path" in st.session_state and os.path.exists(st.session_state.template_apply_path):
        st.subheader("3. 配置应用参数")
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            new_year = st.number_input("新数据年份", value=datetime.now().year, min_value=2020, max_value=2030, key="new_year")
            new_month = st.number_input("新数据月份", value=datetime.now().month, min_value=1, max_value=12, key="new_month")
        
        with col2:
            st.markdown("**应用说明：**")
            st.markdown("""
            - 系统将自动应用模板的所有规则
            - 文件路径中的月份将自动替换为新月份
            - 处理结果将保存到新月份的目录中
            """)
        
        st.markdown("---")
        st.subheader("4. 执行应用")
        
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            if st.button("🚀 一键应用模板", type="primary", use_container_width=True, key="apply_template"):
                if "template_select" not in st.session_state:
                    st.warning("请先选择模板")
                else:
                    with st.spinner("正在应用模板，请稍候..."):
                        try:
                            workflow = PerformanceWorkflowManager(
                                new_year,
                                new_month
                            )
                            
                            success, results = workflow.apply_template(
                                st.session_state.template_select,
                                st.session_state.template_apply_path,
                                new_year,
                                new_month
                            )
                            
                            if success:
                                st.success("🎉 模板应用成功！")
                                st.session_state.template_apply_results = results
                            else:
                                st.error("❌ 模板应用失败！")
                                for error in results.get("errors", []):
                                    st.error(error)
                        except Exception as e:
                            st.error(f"❌ 应用过程中发生错误：{str(e)}")
        
        with col2:
            if st.button("📊 查看结果", use_container_width=True, key="view_apply_results"):
                if "template_apply_results" in st.session_state:
                    results = st.session_state.template_apply_results
                    st.session_state.show_apply_results = True
                    st.rerun()
        
        with col3:
            if st.button("🔄 重置", use_container_width=True, key="reset_apply"):
                for key in list(st.session_state.keys()):
                    if key.startswith("template_apply"):
                        del st.session_state[key]
                st.success("已重置")
                st.rerun()
    
    # 显示结果
    if st.session_state.get("show_apply_results", False) and "template_apply_results" in st.session_state:
        st.markdown("---")
        st.subheader("📋 应用结果")
        
        results = st.session_state.template_apply_results
        
        # 显示进度
        st.markdown("### 处理进度")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("数据验证", "✅ 完成" if "validation_summary" in results else "⏳ 待处理")
        with col2:
            st.metric("数据清洗", "✅ 完成" if "cleaning_summary" in results else "⏳ 待处理")
        with col3:
            st.metric("数据处理", "✅ 完成" if "processing_summary" in results else "⏳ 待处理")
        with col4:
            st.metric("数据分析", "✅ 完成" if "analysis_summary" in results else "⏳ 待处理")
        
        # 显示文件路径
        st.markdown("### 生成的文件")
        if "file_paths" in results:
            for file_type, file_path in results["file_paths"].items():
                st.write(f"- **{file_type}**: `{file_path}`")
        
        # 显示日志
        st.markdown("### 处理日志")
        if "errors" in results and results["errors"]:
            st.error("错误信息：")
            for error in results["errors"]:
                st.error(f"- {error}")
        
        if "warnings" in results and results["warnings"]:
            st.warning("警告信息：")
            for warning in results["warnings"]:
                st.warning(f"- {warning}")

# ===== 底部信息 =====
st.markdown("---")
st.markdown("""
**系统信息：**
- 版本：v1.0
- 支持格式：Excel (.xlsx, .xls)
- 输出格式：PNG（高清）、PDF（矢量）、Excel（嵌入图表）

**技术支持：**
如有问题，请联系技术支持团队。
""")
