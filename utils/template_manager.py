import json
import streamlit as st
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
from datetime import datetime
import os


TEMPLATE_VERSION = "2.3"
TEMPLATE_DIR = "templates"


def _ensure_template_dir():
    """确保模板目录存在"""
    if not os.path.exists(TEMPLATE_DIR):
        os.makedirs(TEMPLATE_DIR)


def save_template(template: Dict[str, Any]) -> str:
    """将模板保存为JSON字符串"""
    return json.dumps(template, ensure_ascii=False, indent=2)


def load_template(template_str: str) -> Dict[str, Any]:
    """从JSON字符串加载模板"""
    return json.loads(template_str)


def save_template_to_file(template: Dict[str, Any], filename: str) -> str:
    """将模板保存到文件"""
    _ensure_template_dir()
    filepath = os.path.join(TEMPLATE_DIR, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(template, f, ensure_ascii=False, indent=2)
    return filepath


def load_template_from_file(filename: str) -> Dict[str, Any]:
    """从文件加载模板"""
    filepath = os.path.join(TEMPLATE_DIR, filename)
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_saved_templates() -> List[str]:
    """获取所有已保存的模板文件列表"""
    _ensure_template_dir()
    templates = []
    for filename in os.listdir(TEMPLATE_DIR):
        if filename.endswith('.json'):
            templates.append(filename)
    return sorted(templates)


def delete_template_file(filename: str) -> bool:
    """删除模板文件"""
    try:
        filepath = os.path.join(TEMPLATE_DIR, filename)
        if os.path.exists(filepath):
            os.remove(filepath)
            return True
        return False
    except Exception as e:
        st.error(f"删除模板失败: {e}")
        return False


def rename_template_file(old_name: str, new_name: str) -> bool:
    """重命名模板文件"""
    try:
        _ensure_template_dir()
        if not new_name.endswith('.json'):
            new_name = new_name + '.json'
        old_path = os.path.join(TEMPLATE_DIR, old_name)
        new_path = os.path.join(TEMPLATE_DIR, new_name)
        if os.path.exists(old_path):
            os.rename(old_path, new_path)
            return True
        return False
    except Exception as e:
        st.error(f"重命名模板失败: {e}")
        return False


def validate_template(template: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """验证模板的完整性和有效性"""
    errors = []
    
    if "version" not in template:
        errors.append("模板缺少版本信息")
    
    if "cleaning" not in template:
        errors.append("模板缺少清洗配置")
    
    if "pivots" not in template:
        errors.append("模板缺少透视表配置")
    
    if "charts" not in template:
        errors.append("模板缺少图表配置")
    
    if "name" not in template:
        errors.append("模板缺少名称")
    
    return len(errors) == 0, errors


def apply_cleaning_template(data_state, template: Dict[str, Any]) -> Tuple[bool, str]:
    """应用模板中的清洗配置
    
    Returns:
        (success, log_message)
    """
    try:
        cleaning = template.get("cleaning", {})
        from utils.data_processor import clean_finance_data
        
        clean_config = {
            "date_col": cleaning.get("date_col", "无"),
            "amount_col": cleaning.get("amount_col", "无"),
            "remove_dup": cleaning.get("remove_dup", True)
        }
        
        df_clean, log = clean_finance_data(data_state.main_df, clean_config)
        data_state.cleaned_df = df_clean
        data_state.log = log
        data_state.cleaning_config = clean_config
        
        return True, f"✅ 数据清洗完成：{log}"
    except Exception as e:
        return False, f"❌ 数据清洗失败：{str(e)}"


def apply_pivot_template(data_state, template: Dict[str, Any]) -> Tuple[bool, str]:
    """应用模板中的透视表配置
    
    Returns:
        (success, log_message)
    """
    try:
        from utils.data_processor import create_pivot_table
        
        data_state.pivot_dfs.clear()
        data_state.pivot_configs.clear()
        
        success_count = 0
        error_messages = []
        
        for pivot_cfg in template.get("pivots", []):
            name = pivot_cfg.get("name", "未命名")
            try:
                pivot_df = create_pivot_table(
                    data_state.cleaned_df,
                    pivot_cfg["index_cols"],
                    pivot_cfg["values_cols"],
                    pivot_cfg.get("columns_cols"),
                    pivot_cfg.get("aggfunc", "sum")
                )
                data_state.pivot_dfs[name] = pivot_df
                data_state.pivot_configs[name] = pivot_cfg
                success_count += 1
            except Exception as e:
                error_messages.append(f"透视表「{name}」创建失败：{str(e)}")
        
        if success_count > 0:
            log = f"✅ 成功创建 {success_count} 个透视表"
            if error_messages:
                log += f"\n⚠️ 部分透视表创建失败：\n" + "\n".join(error_messages)
            return True, log
        else:
            return False, f"❌ 所有透视表创建失败：\n" + "\n".join(error_messages)
    except Exception as e:
        return False, f"❌ 透视表应用失败：{str(e)}"


def apply_chart_template(data_state, template: Dict[str, Any]) -> Tuple[bool, str]:
    """应用模板中的图表配置
    
    Returns:
        (success, log_message)
    """
    try:
        charts = template.get("charts", [])
        valid_charts = []
        skipped_charts = []
        
        for chart in charts:
            if chart.get("data_source") in data_state.pivot_dfs:
                valid_charts.append(chart)
            else:
                skipped_charts.append(chart.get("name", "未命名"))
        
        data_state.charts = valid_charts
        
        log = f"✅ 成功加载 {len(valid_charts)} 个图表"
        if skipped_charts:
            log += f"\n⚠️ 跳过 {len(skipped_charts)} 个图表（数据源不存在）：{', '.join(skipped_charts)}"
        
        return True, log
    except Exception as e:
        return False, f"❌ 图表应用失败：{str(e)}"


def apply_template(data_state, template: Dict[str, Any], show_progress: bool = True) -> Tuple[bool, str]:
    """应用完整模板，包括清洗、透视表和图表
    
    Args:
        data_state: 数据状态对象
        template: 模板字典
        show_progress: 是否显示进度条
    
    Returns:
        (success, log_message)
    """
    if data_state.main_df is None:
        return False, "❌ 请先上传主表数据"
    
    is_valid, errors = validate_template(template)
    if not is_valid:
        return False, f"❌ 模板验证失败：\n" + "\n".join(errors)
    
    logs = []
    success = True
    
    if show_progress:
        progress_bar = st.progress(0)
        status_text = st.empty()
    
    try:
        total_steps = 3
        current_step = 0
        
        if show_progress:
            status_text.text("正在应用清洗配置...")
            progress_bar.progress((current_step + 1) / total_steps)
        
        clean_success, clean_log = apply_cleaning_template(data_state, template)
        logs.append(clean_log)
        if not clean_success:
            success = False
            if show_progress:
                progress_bar.empty()
                status_text.empty()
            return False, "\n".join(logs)
        
        current_step += 1
        if show_progress:
            status_text.text("正在生成透视表...")
            progress_bar.progress((current_step + 1) / total_steps)
        
        pivot_success, pivot_log = apply_pivot_template(data_state, template)
        logs.append(pivot_log)
        if not pivot_success:
            success = False
        
        current_step += 1
        if show_progress:
            status_text.text("正在加载图表配置...")
            progress_bar.progress((current_step + 1) / total_steps)
        
        chart_success, chart_log = apply_chart_template(data_state, template)
        logs.append(chart_log)
        if not chart_success:
            success = False
        
        if show_progress:
            progress_bar.progress(1.0)
            status_text.empty()
        
        if success:
            logs.insert(0, f"🎉 模板「{template.get('name', '未命名')}」应用成功！")
        else:
            logs.insert(0, f"⚠️ 模板「{template.get('name', '未命名')}」部分应用成功")
        
        return success, "\n".join(logs)
    except Exception as e:
        if show_progress:
            progress_bar.empty()
            status_text.empty()
        return False, f"❌ 模板应用过程中发生错误：{str(e)}"


def extract_current_template(data_state, template_name: str = "未命名模板") -> Dict[str, Any]:
    """从当前状态提取完整模板"""
    cleaning_config = getattr(data_state, 'cleaning_config', {
        "remove_dup": True,
        "date_col": "无",
        "amount_col": "无"
    })
    
    template = {
        "version": TEMPLATE_VERSION,
        "name": template_name,
        "created_at": datetime.now().isoformat(),
        "cleaning": cleaning_config,
        "pivots": [],
        "charts": data_state.charts if hasattr(data_state, 'charts') else []
    }
    
    for name, config in data_state.pivot_configs.items():
        template["pivots"].append({
            "name": name,
            **config
        })
    
    return template


def get_template_info(template: Dict[str, Any]) -> Dict[str, Any]:
    """获取模板的基本信息"""
    return {
        "name": template.get("name", "未命名"),
        "version": template.get("version", "未知"),
        "created_at": template.get("created_at", "未知"),
        "pivots_count": len(template.get("pivots", [])),
        "charts_count": len(template.get("charts", [])),
        "cleaning_config": template.get("cleaning", {})
    }


def preview_template(template: Dict[str, Any]) -> str:
    """生成模板的预览文本"""
    info = get_template_info(template)
    
    preview = f"""
**模板名称**: {info['name']}
**版本**: {info['version']}
**创建时间**: {info['created_at']}

**清洗配置**:
- 日期列: {info['cleaning_config'].get('date_col', '无')}
- 金额列: {info['cleaning_config'].get('amount_col', '无')}
- 去重: {'是' if info['cleaning_config'].get('remove_dup', True) else '否'}

**透视表数量**: {info['pivots_count']}
**图表数量**: {info['charts_count']}
"""
    return preview
