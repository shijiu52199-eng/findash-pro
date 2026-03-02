# -*- coding: utf-8 -*-
"""
月度业绩表文件路径管理和备份机制
负责文件路径管理、备份、归档
"""
import os
import shutil
from typing import Dict, Optional
from datetime import datetime
import pandas as pd


class PerformanceFileManager:
    """业绩表文件管理器"""
    
    def __init__(self, base_dir: str = "模板库"):
        """
        初始化文件管理器
        
        Args:
            base_dir: 基础目录
        """
        self.base_dir = base_dir
        self.logs = []
    
    def ensure_directory(self, directory: str):
        """
        确保目录存在
        
        Args:
            directory: 目录路径
        """
        if not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
            self.logs.append(f"创建目录：{directory}")
    
    def get_template_directory(self) -> str:
        """获取模板目录"""
        template_dir = os.path.join(self.base_dir, "模板")
        self.ensure_directory(template_dir)
        return template_dir
    
    def get_original_data_directory(self, month_str: str) -> str:
        """
        获取原始数据目录
        
        Args:
            month_str: 月份字符串（如202405）
        
        Returns:
            原始数据目录路径
        """
        original_dir = os.path.join(self.base_dir, "上月原始数据")
        self.ensure_directory(original_dir)
        return original_dir
    
    def get_cleaned_data_directory(self, month_str: str) -> str:
        """
        获取清洗后数据目录
        
        Args:
            month_str: 月份字符串（如202405）
        
        Returns:
            清洗后数据目录路径
        """
        cleaned_dir = os.path.join(self.base_dir, "处理后数据")
        self.ensure_directory(cleaned_dir)
        return cleaned_dir
    
    def get_abnormal_data_directory(self, month_str: str) -> str:
        """
        获取异常数据目录
        
        Args:
            month_str: 月份字符串（如202405）
        
        Returns:
            异常数据目录路径
        """
        abnormal_dir = os.path.join(self.base_dir, "异常数据")
        self.ensure_directory(abnormal_dir)
        return abnormal_dir
    
    def get_log_directory(self, month_str: str) -> str:
        """
        获取日志目录
        
        Args:
            month_str: 月份字符串（如202405）
        
        Returns:
            日志目录路径
        """
        log_dir = os.path.join(self.base_dir, "日志")
        self.ensure_directory(log_dir)
        return log_dir
    
    def get_analysis_results_directory(self, month_str: str) -> str:
        """
        获取分析结果目录
        
        Args:
            month_str: 月份字符串（如202405）
        
        Returns:
            分析结果目录路径
        """
        analysis_dir = os.path.join(self.base_dir, "分析结果")
        self.ensure_directory(analysis_dir)
        return analysis_dir
    
    def get_visualization_results_directory(self, month_str: str) -> str:
        """
        获取可视化结果目录
        
        Args:
            month_str: 月份字符串（如202405）
        
        Returns:
            可视化结果目录路径
        """
        viz_dir = os.path.join(self.base_dir, "可视化结果")
        self.ensure_directory(viz_dir)
        return viz_dir
    
    def get_current_month_results_directory(self, year: int, month: int) -> str:
        """
        获取本月业绩表处理结果目录
        
        Args:
            year: 年份（如2024）
            month: 月份（如6）
        
        Returns:
            本月结果目录路径
        """
        month_str = f"{year:04d}{month:02d}"
        results_dir = os.path.join(self.base_dir, "本月业绩表处理结果", f"{month_str}")
        self.ensure_directory(results_dir)
        return results_dir
    
    def backup_original_data(self, source_path: str, month_str: str) -> str:
        """
        备份原始数据
        
        Args:
            source_path: 源文件路径
            month_str: 月份字符串（如202405）
        
        Returns:
            备份文件路径
        """
        original_dir = self.get_original_data_directory(month_str)
        backup_filename = f"{month_str}_业绩表_原始数据.xlsx"
        backup_path = os.path.join(original_dir, backup_filename)
        
        # 检查源文件是否存在
        if not os.path.exists(source_path):
            raise FileNotFoundError(f"源文件不存在：{source_path}")
        
        # 复制文件（保留原文件属性）
        shutil.copy2(source_path, backup_path)
        
        # 设置备份文件为只读
        os.chmod(backup_path, 0o444)
        
        self.logs.append(f"备份原始数据：{source_path} -> {backup_path}")
        return backup_path
    
    def save_cleaned_data(self, df: pd.DataFrame, month_str: str) -> str:
        """
        保存清洗后数据
        
        Args:
            df: 数据框
            month_str: 月份字符串（如202405）
        
        Returns:
            保存文件路径
        """
        cleaned_dir = self.get_cleaned_data_directory(month_str)
        filename = f"{month_str}_业绩表_清洗后数据.xlsx"
        filepath = os.path.join(cleaned_dir, filename)
        
        df.to_excel(filepath, index=False, engine='openpyxl')
        
        self.logs.append(f"保存清洗后数据：{filepath}")
        return filepath
    
    def save_abnormal_data(self, df: pd.DataFrame, abnormal_type: str, month_str: str) -> str:
        """
        保存异常数据
        
        Args:
            df: 数据框
            abnormal_type: 异常类型（如"缺失值异常"、"异常值汇总"）
            month_str: 月份字符串（如202405）
        
        Returns:
            保存文件路径
        """
        abnormal_dir = self.get_abnormal_data_directory(month_str)
        filename = f"{month_str}_{abnormal_type}.xlsx"
        filepath = os.path.join(abnormal_dir, filename)
        
        df.to_excel(filepath, index=False, engine='openpyxl')
        
        self.logs.append(f"保存异常数据：{filepath}")
        return filepath
    
    def save_log_data(self, df: pd.DataFrame, log_type: str, month_str: str) -> str:
        """
        保存日志数据
        
        Args:
            df: 数据框
            log_type: 日志类型（如"去重日志"）
            month_str: 月份字符串（如202405）
        
        Returns:
            保存文件路径
        """
        log_dir = self.get_log_directory(month_str)
        filename = f"{month_str}_{log_type}.xlsx"
        filepath = os.path.join(log_dir, filename)
        
        df.to_excel(filepath, index=False, engine='openpyxl')
        
        self.logs.append(f"保存日志数据：{filepath}")
        return filepath
    
    def save_analysis_results(self, results: Dict, analysis_type: str, month_str: str) -> str:
        """
        保存分析结果
        
        Args:
            results: 分析结果字典
            analysis_type: 分析类型（如"对比分析"、"趋势分析"、"归因分析"）
            month_str: 月份字符串（如202405）
        
        Returns:
            保存文件路径
        """
        analysis_dir = self.get_analysis_results_directory(month_str)
        filename = f"{month_str}_{analysis_type}.xlsx"
        filepath = os.path.join(analysis_dir, filename)
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            for sheet_name, df in results.items():
                if not df.empty:
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        self.logs.append(f"保存分析结果：{filepath}")
        return filepath
    
    def save_visualization_results(self, charts: Dict, month_str: str) -> Dict[str, str]:
        """
        保存可视化结果
        
        Args:
            charts: 图表字典
            month_str: 月份字符串（如202405）
        
        Returns:
            保存的文件路径字典
        """
        viz_dir = self.get_visualization_results_directory(month_str)
        saved_paths = {}
        
        # 创建子目录
        png_dir = os.path.join(viz_dir, "PNG")
        pdf_dir = os.path.join(viz_dir, "PDF")
        excel_dir = os.path.join(viz_dir, "Excel")
        
        self.ensure_directory(png_dir)
        self.ensure_directory(pdf_dir)
        self.ensure_directory(excel_dir)
        
        # 保存PNG格式
        for chart_name, fig in charts.items():
            png_path = os.path.join(png_dir, f"{month_str}_{chart_name}.png")
            fig.write_image(png_path, format='png', scale=2, width=800, height=600)
            saved_paths[f"{chart_name}_png"] = png_path
        
        # 保存PDF格式
        for chart_name, fig in charts.items():
            pdf_path = os.path.join(pdf_dir, f"{month_str}_{chart_name}.pdf")
            fig.write_image(pdf_path, format='pdf', width=800, height=600)
            saved_paths[f"{chart_name}_pdf"] = pdf_path
        
        # 保存Excel格式
        excel_path = os.path.join(excel_dir, f"{month_str}_可视化图表.xlsx")
        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
            for chart_name in charts.keys():
                pd.DataFrame().to_excel(writer, sheet_name=chart_name, index=False)
        saved_paths["excel"] = excel_path
        
        self.logs.append(f"保存可视化结果：{viz_dir}")
        return saved_paths
    
    def archive_month_results(self, year: int, month: int) -> str:
        """
        归档本月结果
        
        Args:
            year: 年份（如2024）
            month: 月份（如6）
        
        Returns:
            归档目录路径
        """
        month_str = f"{year:04d}{month:02d}"
        archive_dir = self.get_current_month_results_directory(year, month)
        
        # 创建子目录结构
        subdirs = [
            "原始数据备份",
            "清洗后数据",
            "异常数据日志",
            "分析结果",
            "可视化图表"
        ]
        
        for subdir in subdirs:
            self.ensure_directory(os.path.join(archive_dir, subdir))
        
        self.logs.append(f"创建归档目录：{archive_dir}")
        return archive_dir
    
    def copy_to_archive(self, source_path: str, archive_dir: str, subdir: str, new_filename: str) -> str:
        """
        复制文件到归档目录
        
        Args:
            source_path: 源文件路径
            archive_dir: 归档目录
            subdir: 子目录
            new_filename: 新文件名
        
        Returns:
            目标文件路径
        """
        target_dir = os.path.join(archive_dir, subdir)
        self.ensure_directory(target_dir)
        
        target_path = os.path.join(target_dir, new_filename)
        
        if os.path.exists(source_path):
            shutil.copy2(source_path, target_path)
            self.logs.append(f"复制到归档：{source_path} -> {target_path}")
        else:
            self.logs.append(f"源文件不存在，跳过复制：{source_path}")
        
        return target_path
    
    def generate_file_manifest(self, year: int, month: int, files: Dict[str, str]) -> str:
        """
        生成文件清单
        
        Args:
            year: 年份（如2024）
            month: 月份（如6）
            files: 文件字典（文件类型 -> 文件路径）
        
        Returns:
            清单文件路径
        """
        month_str = f"{year:04d}{month:02d}"
        archive_dir = self.get_current_month_results_directory(year, month)
        
        manifest_data = []
        for file_type, filepath in files.items():
            if os.path.exists(filepath):
                file_size = os.path.getsize(filepath)
                file_size_mb = file_size / (1024 * 1024)
                manifest_data.append({
                    "文件类型": file_type,
                    "文件路径": filepath,
                    "文件大小(MB)": round(file_size_mb, 2),
                    "创建时间": datetime.fromtimestamp(os.path.getmtime(filepath)).strftime('%Y-%m-%d %H:%M:%S')
                })
        
        df_manifest = pd.DataFrame(manifest_data)
        manifest_path = os.path.join(archive_dir, f"{month_str}_文件清单.xlsx")
        
        df_manifest.to_excel(manifest_path, index=False, engine='openpyxl')
        
        self.logs.append(f"生成文件清单：{manifest_path}")
        return manifest_path
    
    def get_directory_size(self, directory: str) -> float:
        """
        获取目录大小
        
        Args:
            directory: 目录路径
        
        Returns:
            目录大小（MB）
        """
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(directory):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                if os.path.exists(filepath):
                    total_size += os.path.getsize(filepath)
        
        return total_size / (1024 * 1024)
    
    def get_file_summary(self, year: int, month: int) -> Dict:
        """
        获取文件摘要
        
        Args:
            year: 年份（如2024）
            month: 月份（如6）
        
        Returns:
            文件摘要字典
        """
        month_str = f"{year:04d}{month:02d}"
        archive_dir = self.get_current_month_results_directory(year, month)
        
        summary = {
            "year": year,
            "month": month,
            "month_str": month_str,
            "archive_directory": archive_dir,
            "directories": {},
            "total_size_mb": 0
        }
        
        if os.path.exists(archive_dir):
            # 统计各子目录大小
            subdirs = ["原始数据备份", "清洗后数据", "异常数据日志", "分析结果", "可视化图表"]
            for subdir in subdirs:
                subdir_path = os.path.join(archive_dir, subdir)
                if os.path.exists(subdir_path):
                    size_mb = self.get_directory_size(subdir_path)
                    summary["directories"][subdir] = {
                        "path": subdir_path,
                        "size_mb": round(size_mb, 2)
                    }
                    summary["total_size_mb"] += size_mb
            
            summary["total_size_mb"] = round(summary["total_size_mb"], 2)
        
        return summary
    
    def get_file_manager_summary(self) -> Dict:
        """
        获取文件管理摘要
        
        Returns:
            文件管理摘要字典
        """
        return {
            "base_dir": self.base_dir,
            "logs": self.logs,
            "log_count": len(self.logs)
        }
