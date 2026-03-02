# -*- coding: utf-8 -*-
"""
月度业绩表数据清洗模块
负责缺失值处理、重复值处理、格式标准化、异常值处理
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional
import os
from datetime import datetime


class PerformanceDataCleaner:
    """业绩表数据清洗器"""
    
    # 部门名称标准化映射
    DEPARTMENT_MAPPING = {
        "销售一部": "销售1部",
        "销售二部": "销售2部",
        "销售三部": "销售3部",
        "市场部": "营销部",
        "市场一部": "营销1部",
        "市场二部": "营销2部"
    }
    
    def __init__(self, year: int, month: int, output_dir: str = "模板库"):
        """
        初始化清洗器
        
        Args:
            year: 年份（如2024）
            month: 月份（如5）
            output_dir: 输出目录
        """
        self.year = year
        self.month = month
        self.month_str = f"{year:04d}{month:02d}"
        self.output_dir = output_dir
        self.logs = []
    
    def clean_missing_values(self, df: pd.DataFrame, employee_info_df: Optional[pd.DataFrame] = None) -> Tuple[pd.DataFrame, Dict[str, pd.DataFrame]]:
        """
        处理缺失值
        
        Args:
            df: 数据框
            employee_info_df: 员工信息数据框（用于补全员工信息）
        
        Returns:
            (cleaned_df, missing_data_dict)
        """
        df_clean = df.copy()
        missing_data_dict = {
            "missing_core_data": pd.DataFrame(),
            "missing_employee_info": pd.DataFrame()
        }
        
        # 标记缺失核心业务数据的行
        missing_core_mask = (df_clean["销售金额"].isna()) | (df_clean["销售数量"].isna())
        missing_core_data = df_clean[missing_core_mask].copy()
        if not missing_core_data.empty:
            missing_core_data["缺失原因"] = "缺失核心业务数据"
            missing_data_dict["missing_core_data"] = missing_core_data
            self.logs.append(f"标记 {len(missing_core_data)} 行缺失核心业务数据")
        
        # 尝试补全员工信息
        if employee_info_df is not None and "员工ID" in df_clean.columns and "员工ID" in employee_info_df.columns:
            # 创建员工信息映射字典
            employee_map = dict(zip(employee_info_df["员工ID"], employee_info_df["员工姓名"]))
            
            # 补全员工姓名
            mask_missing_name = df_clean["员工姓名"].isna() & df_clean["员工ID"].notna()
            df_clean.loc[mask_missing_name, "员工姓名"] = df_clean.loc[mask_missing_name, "员工ID"].map(employee_map)
            
            # 标记无法补全的员工信息
            still_missing = df_clean[(df_clean["员工ID"].isna()) | (df_clean["员工姓名"].isna())]
            if not still_missing.empty:
                still_missing["缺失原因"] = "员工信息匹配失败"
                missing_data_dict["missing_employee_info"] = still_missing
                self.logs.append(f"标记 {len(still_missing)} 行员工信息匹配失败")
        
        return df_clean, missing_data_dict
    
    def remove_duplicates(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        去除重复值（按"员工ID + 产品ID + 成交日期"维度）
        
        Args:
            df: 数据框
        
        Returns:
            (cleaned_df, duplicate_df)
        """
        df_clean = df.copy()
        
        # 识别重复行
        duplicate_mask = df_clean.duplicated(subset=["员工ID", "产品ID", "成交日期"], keep=False)
        duplicate_df = df_clean[duplicate_mask].copy()
        
        # 去重（保留第一条）
        before_count = len(df_clean)
        df_clean = df_clean.drop_duplicates(subset=["员工ID", "产品ID", "成交日期"], keep='first')
        after_count = len(df_clean)
        removed_count = before_count - after_count
        
        if removed_count > 0:
            self.logs.append(f"去除 {removed_count} 条重复记录（员工ID + 产品ID + 成交日期）")
        
        return df_clean, duplicate_df
    
    def standardize_date_format(self, df: pd.DataFrame, date_column: str = "成交日期") -> pd.DataFrame:
        """
        标准化日期格式为 YYYY-MM-DD
        
        Args:
            df: 数据框
            date_column: 日期列名
        
        Returns:
            标准化后的数据框
        """
        df_clean = df.copy()
        
        if date_column not in df_clean.columns:
            return df_clean
        
        # 转换日期格式
        df_clean[date_column] = pd.to_datetime(df_clean[date_column], errors='coerce')
        df_clean[date_column] = df_clean[date_column].dt.strftime('%Y-%m-%d')
        
        # 统计转换失败的记录
        failed_count = df_clean[date_column].isna().sum()
        if failed_count > 0:
            self.logs.append(f"日期格式标准化：{failed_count} 条记录转换失败")
        
        return df_clean
    
    def standardize_amount_format(self, df: pd.DataFrame, amount_column: str = "销售金额") -> pd.DataFrame:
        """
        标准化金额格式（保留2位小数）
        
        Args:
            df: 数据框
            amount_column: 金额列名
        
        Returns:
            标准化后的数据框
        """
        df_clean = df.copy()
        
        if amount_column not in df_clean.columns:
            return df_clean
        
        # 转换为数值并保留2位小数
        df_clean[amount_column] = pd.to_numeric(df_clean[amount_column], errors='coerce')
        df_clean[amount_column] = df_clean[amount_column].round(2)
        
        # 标记负数金额
        negative_mask = df_clean[amount_column] < 0
        if negative_mask.any():
            self.logs.append(f"发现 {negative_mask.sum()} 条负数金额记录")
        
        return df_clean
    
    def standardize_department_names(self, df: pd.DataFrame, department_column: str = "部门") -> pd.DataFrame:
        """
        标准化部门名称
        
        Args:
            df: 数据框
            department_column: 部门列名
        
        Returns:
            标准化后的数据框
        """
        df_clean = df.copy()
        
        if department_column not in df_clean.columns:
            return df_clean
        
        # 应用部门名称映射
        before_values = df_clean[department_column].unique()
        df_clean[department_column] = df_clean[department_column].map(self.DEPARTMENT_MAPPING).fillna(df_clean[department_column])
        after_values = df_clean[department_column].unique()
        
        # 统计标准化情况
        changed_count = len(set(before_values) - set(after_values))
        if changed_count > 0:
            self.logs.append(f"部门名称标准化：{changed_count} 个部门名称已标准化")
        
        return df_clean
    
    def mark_abnormal_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        标记异常值
        
        Args:
            df: 数据框
        
        Returns:
            标记异常值后的数据框
        """
        df_clean = df.copy()
        
        # 创建异常标记列
        df_clean["异常标记"] = ""
        
        # 标记大额订单（销售金额 > 100万）
        if "销售金额" in df_clean.columns:
            large_amount_mask = df_clean["销售金额"] > 1000000
            df_clean.loc[large_amount_mask, "异常标记"] += "大额订单;"
            if large_amount_mask.any():
                self.logs.append(f"标记 {large_amount_mask.sum()} 条大额订单（销售金额 > 100万）")
        
        # 标记大量订单（销售数量 > 1000）
        if "销售数量" in df_clean.columns:
            large_quantity_mask = df_clean["销售数量"] > 1000
            df_clean.loc[large_quantity_mask, "异常标记"] += "大量订单;"
            if large_quantity_mask.any():
                self.logs.append(f"标记 {large_quantity_mask.sum()} 条大量订单（销售数量 > 1000）")
        
        # 标记负数金额
        if "销售金额" in df_clean.columns:
            negative_amount_mask = df_clean["销售金额"] < 0
            df_clean.loc[negative_amount_mask, "异常标记"] += "金额异常;"
            if negative_amount_mask.any():
                self.logs.append(f"标记 {negative_amount_mask.sum()} 条负数金额记录")
        
        # 标记负数数量
        if "销售数量" in df_clean.columns:
            negative_quantity_mask = df_clean["销售数量"] < 0
            df_clean.loc[negative_quantity_mask, "异常标记"] += "数量异常;"
            if negative_quantity_mask.any():
                self.logs.append(f"标记 {negative_quantity_mask.sum()} 条负数数量记录")
        
        # 去除末尾的分号
        df_clean["异常标记"] = df_clean["异常标记"].str.rstrip(';').replace('', np.nan)
        
        return df_clean
    
    def export_missing_data(self, missing_data_dict: Dict[str, pd.DataFrame], output_path: str):
        """
        导出缺失数据
        
        Args:
            missing_data_dict: 缺失数据字典
            output_path: 输出路径
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # 合并所有缺失数据
        all_missing = pd.concat([df for df in missing_data_dict.values() if not df.empty], ignore_index=True)
        
        if not all_missing.empty:
            all_missing.to_excel(output_path, index=False)
            self.logs.append(f"缺失数据已导出：{output_path}")
    
    def export_duplicate_log(self, duplicate_df: pd.DataFrame, output_path: str):
        """
        导出去重日志
        
        Args:
            duplicate_df: 重复数据框
            output_path: 输出路径
        """
        if duplicate_df.empty:
            return
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        duplicate_df.to_excel(output_path, index=False)
        self.logs.append(f"去重日志已导出：{output_path}")
    
    def export_abnormal_values(self, df: pd.DataFrame, output_path: str):
        """
        导出异常值汇总
        
        Args:
            df: 数据框
            output_path: 输出路径
        """
        if "异常标记" not in df.columns:
            return
        
        abnormal_df = df[df["异常标记"].notna()].copy()
        
        if abnormal_df.empty:
            return
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        abnormal_df.to_excel(output_path, index=False)
        self.logs.append(f"异常值汇总已导出：{output_path}")
    
    def clean_data(self, df: pd.DataFrame, employee_info_df: Optional[pd.DataFrame] = None) -> Tuple[pd.DataFrame, Dict]:
        """
        执行完整的数据清洗流程
        
        Args:
            df: 原始数据框
            employee_info_df: 员工信息数据框
        
        Returns:
            (cleaned_df, cleaning_results)
        """
        self.logs = []
        cleaning_results = {
            "missing_data": {},
            "duplicate_data": pd.DataFrame(),
            "abnormal_data": pd.DataFrame()
        }
        
        # 1. 处理缺失值
        df_clean, missing_data_dict = self.clean_missing_values(df, employee_info_df)
        cleaning_results["missing_data"] = missing_data_dict
        
        # 2. 去除重复值
        df_clean, duplicate_df = self.remove_duplicates(df_clean)
        cleaning_results["duplicate_data"] = duplicate_df
        
        # 3. 标准化日期格式
        df_clean = self.standardize_date_format(df_clean)
        
        # 4. 标准化金额格式
        df_clean = self.standardize_amount_format(df_clean)
        
        # 5. 标准化部门名称
        df_clean = self.standardize_department_names(df_clean)
        
        # 6. 标记异常值
        df_clean = self.mark_abnormal_values(df_clean)
        cleaning_results["abnormal_data"] = df_clean[df_clean["异常标记"].notna()].copy()
        
        return df_clean, cleaning_results
    
    def get_cleaning_summary(self) -> Dict:
        """
        获取清洗摘要
        
        Returns:
            清洗摘要字典
        """
        return {
            "year": self.year,
            "month": self.month,
            "month_str": self.month_str,
            "logs": self.logs,
            "log_count": len(self.logs)
        }
