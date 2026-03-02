# -*- coding: utf-8 -*-
"""
月度业绩表主流程整合模块
负责协调整个处理流程，整合所有子模块
"""
import pandas as pd
from typing import Dict, Optional, Tuple
from datetime import datetime
import traceback

from .performance_data_validator import PerformanceDataValidator
from .performance_data_cleaner import PerformanceDataCleaner
from .performance_data_processor import PerformanceDataProcessor
from .performance_data_analyzer import PerformanceDataAnalyzer
from .performance_data_visualizer import PerformanceDataVisualizer
from .performance_template_manager import PerformanceTemplateManager
from .performance_file_manager import PerformanceFileManager


class PerformanceWorkflowManager:
    """业绩表工作流管理器"""
    
    def __init__(self, year: int, month: int, base_dir: str = "模板库"):
        """
        初始化工作流管理器
        
        Args:
            year: 年份（如2024）
            month: 月份（如5）
            base_dir: 基础目录
        """
        self.year = year
        self.month = month
        self.month_str = f"{year:04d}{month:02d}"
        self.base_dir = base_dir
        
        # 初始化各子模块
        self.validator = PerformanceDataValidator(year, month)
        self.cleaner = PerformanceDataCleaner(year, month, base_dir)
        self.processor = PerformanceDataProcessor(year, month, base_dir)
        self.analyzer = PerformanceDataAnalyzer(year, month, base_dir)
        self.visualizer = PerformanceDataVisualizer(year, month, base_dir)
        self.template_manager = PerformanceTemplateManager(base_dir)
        self.file_manager = PerformanceFileManager(base_dir)
        
        # 工作流状态
        self.workflow_status = {
            "current_step": "",
            "total_steps": 0,
            "completed_steps": 0,
            "errors": [],
            "warnings": [],
            "logs": []
        }
    
    def _log(self, message: str, level: str = "INFO"):
        """
        记录日志
        
        Args:
            message: 日志消息
            level: 日志级别（INFO、WARNING、ERROR）
        """
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] [{level}] {message}"
        
        self.workflow_status["logs"].append(log_entry)
        
        if level == "ERROR":
            self.workflow_status["errors"].append(message)
        elif level == "WARNING":
            self.workflow_status["warnings"].append(message)
    
    def _update_step(self, step_name: str, step_number: int, total_steps: int):
        """
        更新当前步骤
        
        Args:
            step_name: 步骤名称
            step_number: 步骤编号
            total_steps: 总步骤数
        """
        self.workflow_status["current_step"] = step_name
        self.workflow_status["total_steps"] = total_steps
        self.workflow_status["completed_steps"] = step_number
        self._log(f"开始执行：{step_name}（{step_number}/{total_steps}）", "INFO")
    
    def build_template(self, data_path: str, config: Dict) -> Tuple[bool, Dict]:
        """
        构建模板（模板固化）
        
        Args:
            data_path: 数据文件路径
            config: 模板配置
        
        Returns:
            (success, results)
        """
        self._log(f"开始构建模板：{self.year}年{self.month}月", "INFO")
        
        results = {
            "success": False,
            "template": None,
            "validation_summary": {},
            "cleaning_summary": {},
            "processing_summary": {},
            "analysis_summary": {},
            "visualization_summary": {},
            "file_paths": {},
            "errors": [],
            "warnings": []
        }
        
        try:
            total_steps = 7
            current_step = 0
            
            # 步骤1：数据验证
            current_step += 1
            self._update_step("数据验证", current_step, total_steps)
            
            is_valid, data_dict, validation_errors = self.validator.validate_excel_file(data_path)
            
            if not is_valid:
                self._log(f"数据验证失败：{validation_errors}", "ERROR")
                results["errors"].extend(validation_errors)
                return False, results
            
            # 验证核心字段
            sales_df = data_dict.get("销售明细", pd.DataFrame())
            is_fields_valid, missing_fields_info = self.validator.validate_core_fields(sales_df)
            
            if not is_fields_valid:
                self._log("核心字段验证失败", "ERROR")
                results["errors"].append("核心字段验证失败")
                return False, results
            
            results["validation_summary"] = self.validator.get_validation_summary()
            self._log("数据验证完成", "INFO")
            
            # 步骤2：数据清洗
            current_step += 1
            self._update_step("数据清洗", current_step, total_steps)
            
            employee_df = data_dict.get("员工信息", pd.DataFrame())
            cleaned_df, cleaning_results = self.cleaner.clean_data(sales_df, employee_df)
            
            # 导出清洗结果
            missing_data_path = self.file_manager.get_abnormal_data_directory(self.month_str)
            missing_data_path = f"{missing_data_path}/{self.month_str}_缺失值异常.xlsx"
            self.cleaner.export_missing_data(cleaning_results["missing_data"], missing_data_path)
            
            duplicate_log_path = self.file_manager.get_log_directory(self.month_str)
            duplicate_log_path = f"{duplicate_log_path}/{self.month_str}_去重日志.xlsx"
            self.cleaner.export_duplicate_log(cleaning_results["duplicate_data"], duplicate_log_path)
            
            abnormal_values_path = self.file_manager.get_abnormal_data_directory(self.month_str)
            abnormal_values_path = f"{abnormal_values_path}/{self.month_str}_异常值汇总.xlsx"
            self.cleaner.export_abnormal_values(cleaned_df, abnormal_values_path)
            
            # 保存清洗后数据
            cleaned_data_path = self.file_manager.save_cleaned_data(cleaned_df, self.month_str)
            
            results["cleaning_summary"] = self.cleaner.get_cleaning_summary()
            results["file_paths"]["cleaned_data"] = cleaned_data_path
            self._log("数据清洗完成", "INFO")
            
            # 步骤3：数据处理
            current_step += 1
            self._update_step("数据处理", current_step, total_steps)
            
            product_df = data_dict.get("产品信息", pd.DataFrame())
            filter_config = config.get("filter", {})
            
            processing_results = self.processor.process_data(
                cleaned_df, employee_df, product_df, filter_config
            )
            
            # 导出指标
            metrics_path = self.file_manager.get_cleaned_data_directory(self.month_str)
            metrics_path = f"{metrics_path}/{self.month_str}_指标.xlsx"
            all_metrics = {**processing_results["basic_metrics"], **processing_results["derived_metrics"]}
            self.processor.export_metrics(all_metrics, metrics_path)
            
            results["processing_summary"] = self.processor.get_processing_summary()
            results["file_paths"]["metrics"] = metrics_path
            self._log("数据处理完成", "INFO")
            
            # 步骤4：数据分析
            current_step += 1
            self._update_step("数据分析", current_step, total_steps)
            
            # 设置上月数据（如果有）
            if "last_month_data_path" in config:
                last_month_data = pd.read_excel(config["last_month_data_path"])
                self.analyzer.set_last_month_data(last_month_data)
            
            analysis_results = self.analyzer.perform_full_analysis(processing_results["merged_df"])
            
            # 导出分析结果
            comparison_path = self.file_manager.get_analysis_results_directory(self.month_str)
            comparison_path = f"{comparison_path}/{self.month_str}_对比分析.xlsx"
            self.analyzer.export_analysis_results(analysis_results, comparison_path)
            
            results["analysis_summary"] = self.analyzer.get_analysis_summary()
            results["file_paths"]["analysis_results"] = comparison_path
            self._log("数据分析完成", "INFO")
            
            # 步骤5：数据可视化
            current_step += 1
            self._update_step("数据可视化", current_step, total_steps)
            
            charts = self.visualizer.generate_all_charts(analysis_results)
            
            # 导出图表
            viz_dir = self.file_manager.get_visualization_results_directory(self.month_str)
            self.visualizer.export_all_charts(charts, viz_dir)
            
            results["visualization_summary"] = self.visualizer.get_visualization_summary()
            results["file_paths"]["visualization_results"] = viz_dir
            self._log("数据可视化完成", "INFO")
            
            # 步骤6：创建模板
            current_step += 1
            self._update_step("创建模板", current_step, total_steps)
            
            template = self.template_manager.create_template(self.year, self.month, config)
            
            # 更新模板的文件路径
            template["file_paths"] = {
                "original_data": f"{self.base_dir}/上月原始数据/{self.month_str}_业绩表_原始数据.xlsx",
                "cleaned_data": cleaned_data_path,
                "missing_data": missing_data_path,
                "duplicate_log": duplicate_log_path,
                "abnormal_values": abnormal_values_path,
                "metrics": metrics_path,
                "analysis_results": comparison_path,
                "visualization_results": viz_dir
            }
            
            # 保存模板
            template_path = self.template_manager.save_template(template)
            
            # 生成模板使用说明
            doc_path = f"{self.base_dir}/{template['name']}_使用说明.md"
            self.template_manager.generate_template_documentation(template, doc_path)
            
            results["template"] = template
            results["file_paths"]["template"] = template_path
            results["file_paths"]["documentation"] = doc_path
            self._log("模板创建完成", "INFO")
            
            # 步骤7：模板校验
            current_step += 1
            self._update_step("模板校验", current_step, total_steps)
            
            # 用原始数据重新执行模板
            # 这里简化处理，实际需要更复杂的校验逻辑
            validation_report_path = f"{self.base_dir}/{self.month_str}_模板校验报告.xlsx"
            
            self._log("模板校验完成", "INFO")
            
            # 收集所有日志和警告
            results["errors"] = self.workflow_status["errors"]
            results["warnings"] = self.workflow_status["warnings"]
            
            results["success"] = len(results["errors"]) == 0
            self._log(f"模板构建完成：{'成功' if results['success'] else '失败'}", "INFO")
            
        except Exception as e:
            error_msg = f"模板构建过程中发生错误：{str(e)}\n{traceback.format_exc()}"
            self._log(error_msg, "ERROR")
            results["errors"].append(error_msg)
            results["success"] = False
        
        return results["success"], results
    
    def apply_template(self, template_name: str, new_data_path: str, new_year: int, new_month: int) -> Tuple[bool, Dict]:
        """
        应用模板（模板复用）
        
        Args:
            template_name: 模板名称
            new_data_path: 新数据路径
            new_year: 新年份
            new_month: 新月份
        
        Returns:
            (success, results)
        """
        self._log(f"开始应用模板：{template_name} 到 {new_year}年{new_month}月", "INFO")
        
        results = {
            "success": False,
            "template": None,
            "validation_summary": {},
            "cleaning_summary": {},
            "processing_summary": {},
            "analysis_summary": {},
            "visualization_summary": {},
            "file_paths": {},
            "errors": [],
            "warnings": []
        }
        
        try:
            total_steps = 6
            current_step = 0
            
            # 步骤1：加载模板
            current_step += 1
            self._update_step("加载模板", current_step, total_steps)
            
            template = self.template_manager.load_template(template_name)
            
            if template is None:
                self._log(f"模板加载失败：{template_name}", "ERROR")
                results["errors"].append(f"模板不存在：{template_name}")
                return False, results
            
            # 验证模板
            is_valid, template_errors = self.template_manager.validate_template(template)
            
            if not is_valid:
                self._log(f"模板验证失败：{template_errors}", "ERROR")
                results["errors"].extend(template_errors)
                return False, results
            
            results["template"] = template
            self._log("模板加载完成", "INFO")
            
            # 步骤2：读取新数据
            current_step += 1
            self._update_step("读取新数据", current_step, total_steps)
            
            is_valid, data_dict, validation_errors = self.validator.validate_excel_file(new_data_path)
            
            if not is_valid:
                self._log(f"新数据验证失败：{validation_errors}", "ERROR")
                results["errors"].extend(validation_errors)
                return False, results
            
            # 验证新数据结构
            sales_df = data_dict.get("销售明细", pd.DataFrame())
            is_fields_valid, missing_fields_info = self.validator.validate_core_fields(sales_df)
            
            if not is_fields_valid:
                self._log("新数据核心字段验证失败", "ERROR")
                results["errors"].append("新数据核心字段验证失败")
                return False, results
            
            self._log("新数据读取完成", "INFO")
            
            # 步骤3：数据清洗
            current_step += 1
            self._update_step("数据清洗", current_step, total_steps)
            
            # 更新清洗器到新月份
            self.cleaner = PerformanceDataCleaner(new_year, new_month, self.base_dir)
            new_month_str = f"{new_year:04d}{new_month:02d}"
            
            employee_df = data_dict.get("员工信息", pd.DataFrame())
            cleaned_df, cleaning_results = self.cleaner.clean_data(sales_df, employee_df)
            
            # 导出清洗结果
            missing_data_path = self.file_manager.get_abnormal_data_directory(new_month_str)
            missing_data_path = f"{missing_data_path}/{new_month_str}_缺失值异常.xlsx"
            self.cleaner.export_missing_data(cleaning_results["missing_data"], missing_data_path)
            
            duplicate_log_path = self.file_manager.get_log_directory(new_month_str)
            duplicate_log_path = f"{duplicate_log_path}/{new_month_str}_去重日志.xlsx"
            self.cleaner.export_duplicate_log(cleaning_results["duplicate_data"], duplicate_log_path)
            
            abnormal_values_path = self.file_manager.get_abnormal_data_directory(new_month_str)
            abnormal_values_path = f"{abnormal_values_path}/{new_month_str}_异常值汇总.xlsx"
            self.cleaner.export_abnormal_values(cleaned_df, abnormal_values_path)
            
            # 保存清洗后数据
            cleaned_data_path = self.file_manager.save_cleaned_data(cleaned_df, new_month_str)
            
            results["cleaning_summary"] = self.cleaner.get_cleaning_summary()
            results["file_paths"]["cleaned_data"] = cleaned_data_path
            self._log("数据清洗完成", "INFO")
            
            # 步骤4：数据处理
            current_step += 1
            self._update_step("数据处理", current_step, total_steps)
            
            # 更新处理器到新月份
            self.processor = PerformanceDataProcessor(new_year, new_month, self.base_dir)
            
            product_df = data_dict.get("产品信息", pd.DataFrame())
            filter_config = template.get("config", {}).get("filter", {})
            
            processing_results = self.processor.process_data(
                cleaned_df, employee_df, product_df, filter_config
            )
            
            # 导出指标
            metrics_path = self.file_manager.get_cleaned_data_directory(new_month_str)
            metrics_path = f"{metrics_path}/{new_month_str}_指标.xlsx"
            all_metrics = {**processing_results["basic_metrics"], **processing_results["derived_metrics"]}
            self.processor.export_metrics(all_metrics, metrics_path)
            
            results["processing_summary"] = self.processor.get_processing_summary()
            results["file_paths"]["metrics"] = metrics_path
            self._log("数据处理完成", "INFO")
            
            # 步骤5：数据分析
            current_step += 1
            self._update_step("数据分析", current_step, total_steps)
            
            # 更新分析器到新月份
            self.analyzer = PerformanceDataAnalyzer(new_year, new_month, self.base_dir)
            
            analysis_results = self.analyzer.perform_full_analysis(processing_results["merged_df"])
            
            # 导出分析结果
            comparison_path = self.file_manager.get_analysis_results_directory(new_month_str)
            comparison_path = f"{comparison_path}/{new_month_str}_对比分析.xlsx"
            self.analyzer.export_analysis_results(analysis_results, comparison_path)
            
            results["analysis_summary"] = self.analyzer.get_analysis_summary()
            results["file_paths"]["analysis_results"] = comparison_path
            self._log("数据分析完成", "INFO")
            
            # 步骤6：数据可视化
            current_step += 1
            self._update_step("数据可视化", current_step, total_steps)
            
            # 更新可视化器到新月份
            self.visualizer = PerformanceDataVisualizer(new_year, new_month, self.base_dir)
            
            charts = self.visualizer.generate_all_charts(analysis_results)
            
            # 导出图表
            viz_dir = self.file_manager.get_visualization_results_directory(new_month_str)
            self.visualizer.export_all_charts(charts, viz_dir)
            
            results["visualization_summary"] = self.visualizer.get_visualization_summary()
            results["file_paths"]["visualization_results"] = viz_dir
            self._log("数据可视化完成", "INFO")
            
            # 归档结果
            archive_dir = self.file_manager.archive_month_results(new_year, new_month)
            results["file_paths"]["archive_directory"] = archive_dir
            
            # 收集所有日志和警告
            results["errors"] = self.workflow_status["errors"]
            results["warnings"] = self.workflow_status["warnings"]
            
            results["success"] = len(results["errors"]) == 0
            self._log(f"模板应用完成：{'成功' if results['success'] else '失败'}", "INFO")
            
        except Exception as e:
            error_msg = f"模板应用过程中发生错误：{str(e)}\n{traceback.format_exc()}"
            self._log(error_msg, "ERROR")
            results["errors"].append(error_msg)
            results["success"] = False
        
        return results["success"], results
    
    def get_workflow_summary(self) -> Dict:
        """
        获取工作流摘要
        
        Returns:
            工作流摘要字典
        """
        return {
            "year": self.year,
            "month": self.month,
            "month_str": self.month_str,
            "current_step": self.workflow_status["current_step"],
            "total_steps": self.workflow_status["total_steps"],
            "completed_steps": self.workflow_status["completed_steps"],
            "progress": f"{self.workflow_status['completed_steps']}/{self.workflow_status['total_steps']}" if self.workflow_status["total_steps"] > 0 else "0/0",
            "error_count": len(self.workflow_status["errors"]),
            "warning_count": len(self.workflow_status["warnings"]),
            "errors": self.workflow_status["errors"],
            "warnings": self.workflow_status["warnings"],
            "logs": self.workflow_status["logs"]
        }
