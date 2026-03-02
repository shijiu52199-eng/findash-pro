from .data_loader import load_uploaded_file, get_sample_data
from .data_processor import (
    get_current_df, clean_finance_data, xlookup_match,
    check_data_types, check_missing_values, check_duplicates_in_column,
    create_pivot_table
)
from .exporter import get_excel_buffer, generate_finance_report
from .visualization import (
    plot_trend_line, plot_pie_chart, plot_bar_chart, plot_anomaly_scatter
)
from .template_manager import (
    save_template, load_template, apply_template, extract_current_template,
    save_template_to_file, load_template_from_file, get_saved_templates,
    delete_template_file, rename_template_file, validate_template,
    get_template_info, preview_template
)
from config.settings import DataState
import streamlit as st

# 月度业绩表处理模块
from .performance_data_validator import PerformanceDataValidator
from .performance_data_cleaner import PerformanceDataCleaner
from .performance_data_processor import PerformanceDataProcessor
from .performance_data_analyzer import PerformanceDataAnalyzer
from .performance_data_visualizer import PerformanceDataVisualizer
from .performance_template_manager import PerformanceTemplateManager
from .performance_file_manager import PerformanceFileManager
from .performance_workflow_manager import PerformanceWorkflowManager


def init_session_state():
    """初始化会话状态"""
    if "data_state" not in st.session_state:
        st.session_state.data_state = DataState()
    if "last_cleaning_config" not in st.session_state:
        st.session_state.last_cleaning_config = {
            "date_col": "无",
            "amount_col": "无",
            "remove_dup": True
        }
    return st.session_state.data_state
