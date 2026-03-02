# -*- coding: utf-8 -*-
"""
月度业绩表数据分析模块
负责对比分析、趋势分析、归因分析
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
import os
from datetime import datetime


class PerformanceDataAnalyzer:
    """业绩表数据分析器"""
    
    def __init__(self, year: int, month: int, output_dir: str = "模板库"):
        """
        初始化分析器
        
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
        self.last_month_data = None  # 上月数据（用于对比分析）
    
    def set_last_month_data(self, last_month_df: pd.DataFrame):
        """
        设置上月数据（用于对比分析）
        
        Args:
            last_month_df: 上月数据框
        """
        self.last_month_data = last_month_df
        self.logs.append("设置上月数据用于对比分析")
    
    def compare_department_sales(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        部门销售额对比分析
        
        Args:
            df: 数据框
        
        Returns:
            部门销售额对比表
        """
        if "部门" not in df.columns or "销售金额" not in df.columns:
            return pd.DataFrame()
        
        # 本月部门销售额
        current_dept_sales = df.groupby("部门")["销售金额"].sum().reset_index()
        current_dept_sales.columns = ["部门", "本月销售额"]
        
        # 如果有上月数据，计算环比
        if self.last_month_data is not None and "部门" in self.last_month_data.columns and "销售金额" in self.last_month_data.columns:
            last_dept_sales = self.last_month_data.groupby("部门")["销售金额"].sum().reset_index()
            last_dept_sales.columns = ["部门", "上月销售额"]
            
            # 合并数据
            comparison = pd.merge(current_dept_sales, last_dept_sales, on="部门", how="left")
            comparison["上月销售额"] = comparison["上月销售额"].fillna(0)
            
            # 计算环比增长率
            comparison["环比增长率(%)"] = (
                (comparison["本月销售额"] - comparison["上月销售额"]) / 
                comparison["上月销售额"] * 100
            ).round(2)
            comparison["环比增长率(%)"] = comparison["环比增长率(%)"].replace([np.inf, -np.inf], 0)
        else:
            comparison = current_dept_sales
            comparison["上月销售额"] = 0
            comparison["环比增长率(%)"] = 0
        
        # 按本月销售额降序排列
        comparison = comparison.sort_values("本月销售额", ascending=False)
        
        self.logs.append("完成部门销售额对比分析")
        return comparison
    
    def compare_employee_sales(self, df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
        """
        员工销售额TOP10分析
        
        Args:
            df: 数据框
            top_n: TOP数量
        
        Returns:
            员工销售额TOP10表
        """
        if "员工ID" not in df.columns or "员工姓名" not in df.columns or "销售金额" not in df.columns:
            return pd.DataFrame()
        
        # 员工销售额汇总
        employee_sales = df.groupby(["员工ID", "员工姓名"])["销售金额"].sum().reset_index()
        employee_sales.columns = ["员工ID", "员工姓名", "本月销售额"]
        
        # 如果有上月数据，计算环比
        if self.last_month_data is not None and "员工ID" in self.last_month_data.columns and "销售金额" in self.last_month_data.columns:
            last_employee_sales = self.last_month_data.groupby(["员工ID", "员工姓名"])["销售金额"].sum().reset_index()
            last_employee_sales.columns = ["员工ID", "员工姓名", "上月销售额"]
            
            # 合并数据
            comparison = pd.merge(employee_sales, last_employee_sales, on=["员工ID", "员工姓名"], how="left")
            comparison["上月销售额"] = comparison["上月销售额"].fillna(0)
            
            # 计算环比增长率
            comparison["环比增长率(%)"] = (
                (comparison["本月销售额"] - comparison["上月销售额"]) / 
                comparison["上月销售额"] * 100
            ).round(2)
            comparison["环比增长率(%)"] = comparison["环比增长率(%)"].replace([np.inf, -np.inf], 0)
        else:
            comparison = employee_sales
            comparison["上月销售额"] = 0
            comparison["环比增长率(%)"] = 0
        
        # 按本月销售额降序排列，取TOP N
        comparison = comparison.sort_values("本月销售额", ascending=False).head(top_n)
        comparison["排名"] = range(1, len(comparison) + 1)
        
        # 调整列顺序
        comparison = comparison[["排名", "员工ID", "员工姓名", "本月销售额", "上月销售额", "环比增长率(%)"]]
        
        self.logs.append(f"完成员工销售额TOP{top_n}分析")
        return comparison
    
    def compare_product_category_sales(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        产品类别销售额对比分析
        
        Args:
            df: 数据框
        
        Returns:
            产品类别销售额对比表
        """
        if "产品类别" not in df.columns or "销售金额" not in df.columns:
            return pd.DataFrame()
        
        # 本月产品类别销售额
        current_category_sales = df.groupby("产品类别")["销售金额"].sum().reset_index()
        current_category_sales.columns = ["产品类别", "本月销售额"]
        
        # 如果有上月数据，计算环比
        if self.last_month_data is not None and "产品类别" in self.last_month_data.columns and "销售金额" in self.last_month_data.columns:
            last_category_sales = self.last_month_data.groupby("产品类别")["销售金额"].sum().reset_index()
            last_category_sales.columns = ["产品类别", "上月销售额"]
            
            # 合并数据
            comparison = pd.merge(current_category_sales, last_category_sales, on="产品类别", how="left")
            comparison["上月销售额"] = comparison["上月销售额"].fillna(0)
            
            # 计算环比增长率
            comparison["环比增长率(%)"] = (
                (comparison["本月销售额"] - comparison["上月销售额"]) / 
                comparison["上月销售额"] * 100
            ).round(2)
            comparison["环比增长率(%)"] = comparison["环比增长率(%)"].replace([np.inf, -np.inf], 0)
        else:
            comparison = current_category_sales
            comparison["上月销售额"] = 0
            comparison["环比增长率(%)"] = 0
        
        # 按本月销售额降序排列
        comparison = comparison.sort_values("本月销售额", ascending=False)
        
        self.logs.append("完成产品类别销售额对比分析")
        return comparison
    
    def analyze_weekly_trend(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        周度销售额趋势分析
        
        Args:
            df: 数据框
        
        Returns:
            周度销售额趋势数据
        """
        if "成交日期" not in df.columns or "销售金额" not in df.columns:
            return pd.DataFrame()
        
        df_weekly = df.copy()
        df_weekly["成交日期"] = pd.to_datetime(df_weekly["成交日期"])
        
        # 按周汇总
        df_weekly["周"] = df_weekly["成交日期"].dt.isocalendar().week
        df_weekly["年"] = df_weekly["成交日期"].dt.year
        
        # 计算每周的日期范围
        weekly_range = df_weekly.groupby(["年", "周"]).agg({
            "成交日期": ["min", "max"],
            "销售金额": "sum"
        }).reset_index()
        
        weekly_range.columns = ["年", "周", "开始日期", "结束日期", "周销售额"]
        weekly_range["日期范围"] = weekly_range["开始日期"].dt.strftime("%m.%d") + "-" + weekly_range["结束日期"].dt.strftime("%m.%d")
        
        # 如果有上月数据，计算同比
        if self.last_month_data is not None and "成交日期" in self.last_month_data.columns and "销售金额" in self.last_month_data.columns:
            last_weekly = self.last_month_data.copy()
            last_weekly["成交日期"] = pd.to_datetime(last_weekly["成交日期"])
            last_weekly["周"] = last_weekly["成交日期"].dt.isocalendar().week
            last_weekly["年"] = last_weekly["成交日期"].dt.year
            
            last_weekly_sales = last_weekly.groupby(["年", "周"])["销售金额"].sum().reset_index()
            last_weekly_sales.columns = ["年", "周", "上月周销售额"]
            
            # 合并数据
            comparison = pd.merge(weekly_range, last_weekly_sales, on=["年", "周"], how="left")
            comparison["上月周销售额"] = comparison["上月周销售额"].fillna(0)
            
            # 计算同比
            comparison["同比(%)"] = (
                (comparison["周销售额"] - comparison["上月周销售额"]) / 
                comparison["上月周销售额"] * 100
            ).round(2)
            comparison["同比(%)"] = comparison["同比(%)"].replace([np.inf, -np.inf], 0)
        else:
            comparison = weekly_range
            comparison["上月周销售额"] = 0
            comparison["同比(%)"] = 0
        
        # 选择需要的列
        comparison = comparison[["周", "日期范围", "周销售额", "上月周销售额", "同比(%)"]]
        
        self.logs.append("完成周度销售额趋势分析")
        return comparison
    
    def analyze_monthly_trend(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        月度环比趋势分析
        
        Args:
            df: 数据框
        
        Returns:
            月度环比趋势数据
        """
        if "销售金额" not in df.columns:
            return pd.DataFrame()
        
        current_month_sales = df["销售金额"].sum()
        
        if self.last_month_data is None or "销售金额" not in self.last_month_data.columns:
            return pd.DataFrame({
                "月份": [f"{self.year}年{self.month}月"],
                "销售额": [current_month_sales],
                "环比增长率(%)": [0]
            })
        
        last_month_sales = self.last_month_data["销售金额"].sum()
        mom_growth = ((current_month_sales - last_month_sales) / last_month_sales * 100).round(2)
        
        trend_df = pd.DataFrame({
            "月份": [f"{self.year-1}年{self.month}月", f"{self.year}年{self.month}月"],
            "销售额": [last_month_sales, current_month_sales],
            "环比增长率(%)": [0, mom_growth]
        })
        
        self.logs.append("完成月度环比趋势分析")
        return trend_df
    
    def analyze_abnormal_departments(self, df: pd.DataFrame, growth_threshold_up: float = 30, 
                                  decline_threshold_down: float = 20) -> pd.DataFrame:
        """
        归因分析：标记销售额异动部门
        
        Args:
            df: 数据框
            growth_threshold_up: 增长阈值（%）
            decline_threshold_down: 下降阈值（%）
        
        Returns:
            异动部门分析表
        """
        if self.last_month_data is None:
            return pd.DataFrame()
        
        if "部门" not in df.columns or "销售金额" not in df.columns:
            return pd.DataFrame()
        
        if "部门" not in self.last_month_data.columns or "销售金额" not in self.last_month_data.columns:
            return pd.DataFrame()
        
        # 本月部门销售额
        current_dept_sales = df.groupby("部门")["销售金额"].sum().reset_index()
        current_dept_sales.columns = ["部门", "本月销售额"]
        
        # 上月部门销售额
        last_dept_sales = self.last_month_data.groupby("部门")["销售金额"].sum().reset_index()
        last_dept_sales.columns = ["部门", "上月销售额"]
        
        # 合并数据
        comparison = pd.merge(current_dept_sales, last_dept_sales, on="部门", how="left")
        comparison["上月销售额"] = comparison["上月销售额"].fillna(0)
        
        # 计算环比增长率
        comparison["环比增长率(%)"] = (
            (comparison["本月销售额"] - comparison["上月销售额"]) / 
            comparison["上月销售额"] * 100
        ).round(2)
        comparison["环比增长率(%)"] = comparison["环比增长率(%)"].replace([np.inf, -np.inf], 0)
        
        # 标记异动部门
        comparison["异动类型"] = ""
        comparison.loc[comparison["环比增长率(%)"] > growth_threshold_up, "异动类型"] = "大幅增长"
        comparison.loc[comparison["环比增长率(%)"] < -decline_threshold_down, "异动类型"] = "大幅下降"
        
        # 筛选异动部门
        abnormal_df = comparison[comparison["异动类型"] != ""].copy()
        abnormal_df["异动原因备注"] = ""  # 预留手动填写字段
        
        if not abnormal_df.empty:
            self.logs.append(f"发现 {len(abnormal_df)} 个异动部门（环比增长>{growth_threshold_up}%或下降>{decline_threshold_down}%)")
        else:
            self.logs.append("未发现异动部门")
        
        return abnormal_df
    
    def perform_comparative_analysis(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        执行对比分析
        
        Args:
            df: 数据框
        
        Returns:
            对比分析结果字典
        """
        results = {}
        
        results["部门销售额对比"] = self.compare_department_sales(df)
        results["员工销售额TOP10"] = self.compare_employee_sales(df, top_n=10)
        results["产品类别销售额对比"] = self.compare_product_category_sales(df)
        
        return results
    
    def perform_trend_analysis(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        执行趋势分析
        
        Args:
            df: 数据框
        
        Returns:
            趋势分析结果字典
        """
        results = {}
        
        results["周度销售额趋势"] = self.analyze_weekly_trend(df)
        results["月度环比趋势"] = self.analyze_monthly_trend(df)
        
        return results
    
    def perform_attribution_analysis(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        执行归因分析
        
        Args:
            df: 数据框
        
        Returns:
            归因分析结果字典
        """
        results = {}
        
        results["异动部门分析"] = self.analyze_abnormal_departments(df)
        
        return results
    
    def perform_full_analysis(self, df: pd.DataFrame) -> Dict:
        """
        执行完整的数据分析流程
        
        Args:
            df: 数据框
        
        Returns:
            完整分析结果字典
        """
        self.logs = []
        
        results = {
            "comparative_analysis": {},
            "trend_analysis": {},
            "attribution_analysis": {}
        }
        
        # 1. 对比分析
        results["comparative_analysis"] = self.perform_comparative_analysis(df)
        
        # 2. 趋势分析
        results["trend_analysis"] = self.perform_trend_analysis(df)
        
        # 3. 归因分析
        results["attribution_analysis"] = self.perform_attribution_analysis(df)
        
        return results
    
    def export_analysis_results(self, analysis_results: Dict, output_path: str):
        """
        导出分析结果到Excel
        
        Args:
            analysis_results: 分析结果字典
            output_path: 输出路径
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # 对比分析
            for sheet_name, df in analysis_results["comparative_analysis"].items():
                if not df.empty:
                    df.to_excel(writer, sheet_name=f"对比-{sheet_name}", index=False)
            
            # 趋势分析
            for sheet_name, df in analysis_results["trend_analysis"].items():
                if not df.empty:
                    df.to_excel(writer, sheet_name=f"趋势-{sheet_name}", index=False)
            
            # 归因分析
            for sheet_name, df in analysis_results["attribution_analysis"].items():
                if not df.empty:
                    df.to_excel(writer, sheet_name=f"归因-{sheet_name}", index=False)
        
        self.logs.append(f"分析结果已导出：{output_path}")
    
    def get_analysis_summary(self) -> Dict:
        """
        获取分析摘要
        
        Returns:
            分析摘要字典
        """
        return {
            "year": self.year,
            "month": self.month,
            "month_str": self.month_str,
            "logs": self.logs,
            "log_count": len(self.logs),
            "has_last_month_data": self.last_month_data is not None
        }
