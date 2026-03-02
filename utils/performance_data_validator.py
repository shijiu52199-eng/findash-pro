# -*- coding: utf-8 -*-
"""
月度业绩表数据验证模块
负责字段校验、缺失值检测、数据完整性验证
"""
import pandas as pd
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import os


class PerformanceDataValidator:
    """业绩表数据验证器"""
    
    # 核心字段清单
    CORE_FIELDS = [
        "员工ID", "员工姓名", "部门", 
        "产品ID", "产品名称", "销售金额", "销售数量", 
        "成交日期", "客户ID"
    ]
    
    # 必须包含的Sheet
    REQUIRED_SHEETS = ["销售明细", "员工信息", "产品信息"]
    
    # 部门名称标准化映射
    DEPARTMENT_MAPPING = {
        "销售一部": "销售1部",
        "销售二部": "销售2部",
        "销售三部": "销售3部",
        "市场部": "营销部",
        "市场一部": "营销1部",
        "市场二部": "营销2部"
    }
    
    def __init__(self, year: int, month: int):
        """
        初始化验证器
        
        Args:
            year: 年份（如2024）
            month: 月份（如5）
        """
        self.year = year
        self.month = month
        self.month_str = f"{year:04d}{month:02d}"
        self.errors = []
        self.warnings = []
    
    def validate_excel_file(self, file_path: str) -> Tuple[bool, Dict[str, pd.DataFrame], List[str]]:
        """
        验证Excel文件并读取所有Sheet
        
        Args:
            file_path: Excel文件路径
        
        Returns:
            (is_valid, data_dict, error_messages)
        """
        if not os.path.exists(file_path):
            return False, {}, [f"文件不存在：{file_path}"]
        
        try:
            data_dict = pd.read_excel(file_path, sheet_name=None)
        except Exception as e:
            return False, {}, [f"读取Excel文件失败：{str(e)}"]
        
        # 验证必须包含的Sheet
        missing_sheets = []
        for sheet in self.REQUIRED_SHEETS:
            if sheet not in data_dict:
                missing_sheets.append(sheet)
        
        if missing_sheets:
            self.errors.append(f"缺失Sheet：{', '.join(missing_sheets)}")
            return False, data_dict, self.errors
        
        return True, data_dict, []
    
    def validate_core_fields(self, df: pd.DataFrame, sheet_name: str = "销售明细") -> Tuple[bool, Dict[str, List[int]]]:
        """
        验证核心字段完整性
        
        Args:
            df: 数据框
            sheet_name: Sheet名称
        
        Returns:
            (is_valid, missing_fields_info)
        """
        missing_fields_info = {}
        
        for field in self.CORE_FIELDS:
            if field not in df.columns:
                missing_fields_info[field] = []
                self.errors.append(f"Sheet「{sheet_name}」缺失字段：{field}")
        
        is_valid = len(missing_fields_info) == 0
        return is_valid, missing_fields_info
    
    def check_missing_values(self, df: pd.DataFrame, sheet_name: str = "销售明细") -> Dict[str, pd.DataFrame]:
        """
        检查缺失值
        
        Args:
            df: 数据框
            sheet_name: Sheet名称
        
        Returns:
            缺失值信息字典
        """
        missing_info = {
            "missing_core_data": pd.DataFrame(),
            "missing_employee_info": pd.DataFrame(),
            "missing_other": pd.DataFrame()
        }
        
        # 检查核心业务数据缺失
        core_data_missing = df[(df["销售金额"].isna()) | (df["销售数量"].isna())]
        if not core_data_missing.empty:
            core_data_missing["缺失原因"] = "缺失核心业务数据"
            missing_info["missing_core_data"] = core_data_missing
            self.warnings.append(f"发现 {len(core_data_missing)} 行缺失核心业务数据（销售金额/销售数量）")
        
        # 检查员工信息缺失
        employee_missing = df[(df["员工ID"].isna()) | (df["员工姓名"].isna())]
        if not employee_missing.empty:
            employee_missing["缺失原因"] = "员工信息匹配失败"
            missing_info["missing_employee_info"] = employee_missing
            self.warnings.append(f"发现 {len(employee_missing)} 行缺失员工信息（员工ID/姓名）")
        
        # 检查其他字段缺失
        other_missing = df[df.isna().any(axis=1)]
        if not other_missing.empty:
            missing_info["missing_other"] = other_missing
        
        return missing_info
    
    def check_duplicates(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
        """
        检查重复值（按"员工ID + 产品ID + 成交日期"维度）
        
        Args:
            df: 数据框
        
        Returns:
            (duplicate_df, duplicate_count)
        """
        duplicate_mask = df.duplicated(subset=["员工ID", "产品ID", "成交日期"], keep=False)
        duplicate_df = df[duplicate_mask].copy()
        duplicate_count = duplicate_df.duplicated(subset=["员工ID", "产品ID", "成交日期"], keep='first').sum()
        
        if duplicate_count > 0:
            self.warnings.append(f"发现 {duplicate_count} 条重复记录（员工ID + 产品ID + 成交日期）")
        
        return duplicate_df, duplicate_count
    
    def validate_date_format(self, df: pd.DataFrame, date_column: str = "成交日期") -> Tuple[bool, List[int]]:
        """
        验证日期格式
        
        Args:
            df: 数据框
            date_column: 日期列名
        
        Returns:
            (is_valid, invalid_row_indices)
        """
        if date_column not in df.columns:
            return False, []
        
        invalid_rows = []
        for idx, value in df[date_column].items():
            try:
                pd.to_datetime(value, errors='raise')
            except:
                invalid_rows.append(idx)
        
        is_valid = len(invalid_rows) == 0
        if not is_valid:
            self.warnings.append(f"发现 {len(invalid_rows)} 行日期格式不正确")
        
        return is_valid, invalid_rows
    
    def validate_amount_format(self, df: pd.DataFrame, amount_column: str = "销售金额") -> Tuple[bool, List[int]]:
        """
        验证金额格式
        
        Args:
            df: 数据框
            amount_column: 金额列名
        
        Returns:
            (is_valid, invalid_row_indices)
        """
        if amount_column not in df.columns:
            return False, []
        
        invalid_rows = []
        for idx, value in df[amount_column].items():
            try:
                float(value)
            except:
                invalid_rows.append(idx)
        
        is_valid = len(invalid_rows) == 0
        if not is_valid:
            self.warnings.append(f"发现 {len(invalid_rows)} 行金额格式不正确")
        
        return is_valid, invalid_rows
    
    def check_abnormal_values(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        检查异常值
        
        Args:
            df: 数据框
        
        Returns:
            异常值信息字典
        """
        abnormal_info = {
            "large_amount": pd.DataFrame(),
            "large_quantity": pd.DataFrame(),
            "negative_amount": pd.DataFrame(),
            "negative_quantity": pd.DataFrame()
        }
        
        # 大额订单（销售金额 > 100万）
        if "销售金额" in df.columns:
            large_amount = df[df["销售金额"] > 1000000].copy()
            if not large_amount.empty:
                large_amount["异常类型"] = "大额订单"
                abnormal_info["large_amount"] = large_amount
                self.warnings.append(f"发现 {len(large_amount)} 条大额订单（销售金额 > 100万）")
        
        # 大量订单（销售数量 > 1000）
        if "销售数量" in df.columns:
            large_quantity = df[df["销售数量"] > 1000].copy()
            if not large_quantity.empty:
                large_quantity["异常类型"] = "大量订单"
                abnormal_info["large_quantity"] = large_quantity
                self.warnings.append(f"发现 {len(large_quantity)} 条大量订单（销售数量 > 1000）")
        
        # 负数金额
        if "销售金额" in df.columns:
            negative_amount = df[df["销售金额"] < 0].copy()
            if not negative_amount.empty:
                negative_amount["异常类型"] = "金额异常"
                abnormal_info["negative_amount"] = negative_amount
                self.warnings.append(f"发现 {len(negative_amount)} 条负数金额记录")
        
        # 负数数量
        if "销售数量" in df.columns:
            negative_quantity = df[df["销售数量"] < 0].copy()
            if not negative_quantity.empty:
                negative_quantity["异常类型"] = "数量异常"
                abnormal_info["negative_quantity"] = negative_quantity
                self.warnings.append(f"发现 {len(negative_quantity)} 条负数数量记录")
        
        return abnormal_info
    
    def generate_field_missing_report(self, missing_fields_info: Dict[str, List[int]], output_path: str):
        """
        生成字段缺失报告
        
        Args:
            missing_fields_info: 缺失字段信息
            output_path: 输出路径
        """
        report_data = []
        for field, rows in missing_fields_info.items():
            report_data.append({
                "缺失字段": field,
                "所在Sheet": "销售明细",
                "影响行数": len(rows) if rows else 0,
                "缺失行索引": str(rows) if rows else "N/A"
            })
        
        if report_data:
            df_report = pd.DataFrame(report_data)
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            df_report.to_excel(output_path, index=False)
            self.warnings.append(f"字段缺失报告已生成：{output_path}")
    
    def get_validation_summary(self) -> Dict:
        """
        获取验证摘要
        
        Returns:
            验证摘要字典
        """
        return {
            "year": self.year,
            "month": self.month,
            "month_str": self.month_str,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "errors": self.errors,
            "warnings": self.warnings,
            "is_valid": len(self.errors) == 0
        }
