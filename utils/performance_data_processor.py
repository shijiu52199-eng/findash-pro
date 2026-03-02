# -*- coding: utf-8 -*-
"""
月度业绩表数据处理模块
负责多表关联、指标计算、数据筛选
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
import os
from datetime import datetime


class PerformanceDataProcessor:
    """业绩表数据处理器"""
    
    def __init__(self, year: int, month: int, output_dir: str = "模板库"):
        """
        初始化处理器
        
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
        self.last_month_sales = None  # 上月销售额（用于环比计算）
    
    def merge_employee_info(self, sales_df: pd.DataFrame, employee_df: pd.DataFrame) -> pd.DataFrame:
        """
        关联员工信息
        
        Args:
            sales_df: 销售明细数据框
            employee_df: 员工信息数据框
        
        Returns:
            关联后的数据框
        """
        df_merged = sales_df.copy()
        
        if "员工ID" not in df_merged.columns or "员工ID" not in employee_df.columns:
            self.logs.append("警告：无法关联员工信息，缺少员工ID字段")
            return df_merged
        
        # 关联员工信息
        before_cols = set(df_merged.columns)
        df_merged = pd.merge(
            df_merged,
            employee_df[["员工ID", "部门", "部门层级"]],
            on="员工ID",
            how="left",
            suffixes=('', '_员工')
        )
        
        # 合并部门字段（如果存在重复）
        if "部门_员工" in df_merged.columns:
            df_merged["部门"] = df_merged["部门"].fillna(df_merged["部门_员工"])
            df_merged = df_merged.drop(columns=["部门_员工"])
        
        after_cols = set(df_merged.columns)
        new_cols = after_cols - before_cols
        
        if new_cols:
            self.logs.append(f"关联员工信息：新增字段 {', '.join(new_cols)}")
        
        return df_merged
    
    def merge_product_info(self, sales_df: pd.DataFrame, product_df: pd.DataFrame) -> pd.DataFrame:
        """
        关联产品信息
        
        Args:
            sales_df: 销售明细数据框
            product_df: 产品信息数据框
        
        Returns:
            关联后的数据框
        """
        df_merged = sales_df.copy()
        
        if "产品ID" not in df_merged.columns or "产品ID" not in product_df.columns:
            self.logs.append("警告：无法关联产品信息，缺少产品ID字段")
            return df_merged
        
        # 关联产品信息
        before_cols = set(df_merged.columns)
        df_merged = pd.merge(
            df_merged,
            product_df[["产品ID", "产品类别"]],
            on="产品ID",
            how="left",
            suffixes=('', '_产品')
        )
        
        # 合并产品类别字段（如果存在重复）
        if "产品类别_产品" in df_merged.columns:
            df_merged["产品类别"] = df_merged["产品类别"].fillna(df_merged["产品类别_产品"])
            df_merged = df_merged.drop(columns=["产品类别_产品"])
        
        after_cols = set(df_merged.columns)
        new_cols = after_cols - before_cols
        
        if new_cols:
            self.logs.append(f"关联产品信息：新增字段 {', '.join(new_cols)}")
        
        return df_merged
    
    def calculate_basic_metrics(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        计算基础指标
        
        Args:
            df: 数据框
        
        Returns:
            基础指标字典
        """
        metrics = {}
        
        # 人均销售额 = 部门销售总额 / 部门人数
        if "部门" in df.columns and "销售金额" in df.columns:
            dept_sales = df.groupby("部门")["销售金额"].sum().reset_index()
            dept_count = df.groupby("部门")["员工ID"].nunique().reset_index()
            dept_count.columns = ["部门", "部门人数"]
            
            avg_sales = pd.merge(dept_sales, dept_count, on="部门")
            avg_sales["人均销售额"] = (avg_sales["销售金额"] / avg_sales["部门人数"]).round(2)
            metrics["人均销售额"] = avg_sales
            self.logs.append("计算基础指标：人均销售额")
        
        # 单品销售额 = 按产品ID汇总销售金额
        if "产品ID" in df.columns and "销售金额" in df.columns:
            product_sales = df.groupby("产品ID")["销售金额"].sum().reset_index()
            product_sales.columns = ["产品ID", "单品销售额"]
            metrics["单品销售额"] = product_sales
            self.logs.append("计算基础指标：单品销售额")
        
        # 部门销售额 = 按部门汇总销售金额
        if "部门" in df.columns and "销售金额" in df.columns:
            dept_total_sales = df.groupby("部门")["销售金额"].sum().reset_index()
            dept_total_sales.columns = ["部门", "部门销售额"]
            metrics["部门销售额"] = dept_total_sales
            self.logs.append("计算基础指标：部门销售额")
        
        # 月度环比 = (本月销售额 - 上月销售额) / 上月销售额
        if self.last_month_sales is not None and "销售金额" in df.columns:
            current_month_sales = df["销售金额"].sum()
            mom = ((current_month_sales - self.last_month_sales) / self.last_month_sales * 100).round(2)
            metrics["月度环比"] = pd.DataFrame({
                "指标": ["月度环比"],
                "本月销售额": [current_month_sales],
                "上月销售额": [self.last_month_sales],
                "环比增长率(%)": [mom]
            })
            self.logs.append(f"计算基础指标：月度环比 {mom}%")
        
        return metrics
    
    def calculate_derived_metrics(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        计算衍生指标
        
        Args:
            df: 数据框
        
        Returns:
            衍生指标字典
        """
        metrics = {}
        
        # 高价值订单占比 = (金额≥5万订单数 / 总订单数) × 100%
        if "销售金额" in df.columns:
            high_value_orders = df[df["销售金额"] >= 50000]
            total_orders = len(df)
            high_value_ratio = (len(high_value_orders) / total_orders * 100).round(2) if total_orders > 0 else 0
            
            metrics["高价值订单占比"] = pd.DataFrame({
                "指标": ["高价值订单占比"],
                "高价值订单数": [len(high_value_orders)],
                "总订单数": [total_orders],
                "占比(%)": [high_value_ratio]
            })
            self.logs.append(f"计算衍生指标：高价值订单占比 {high_value_ratio}%")
        
        # 新客户销售额占比 = (新客户订单金额 / 总销售额) × 100%
        if "客户ID" in df.columns and "销售金额" in df.columns:
            # 假设客户ID为空或包含特定标识为新客户
            new_customer_mask = df["客户ID"].isna() | df["客户ID"].astype(str).str.startswith("NEW")
            new_customer_sales = df[new_customer_mask]["销售金额"].sum()
            total_sales = df["销售金额"].sum()
            new_customer_ratio = (new_customer_sales / total_sales * 100).round(2) if total_sales > 0 else 0
            
            metrics["新客户销售额占比"] = pd.DataFrame({
                "指标": ["新客户销售额占比"],
                "新客户销售额": [new_customer_sales],
                "总销售额": [total_sales],
                "占比(%)": [new_customer_ratio]
            })
            self.logs.append(f"计算衍生指标：新客户销售额占比 {new_customer_ratio}%")
        
        return metrics
    
    def apply_filter(self, df: pd.DataFrame, filter_config: Dict) -> pd.DataFrame:
        """
        应用筛选条件
        
        Args:
            df: 数据框
            filter_config: 筛选配置字典
        
        Returns:
            筛选后的数据框
        """
        df_filtered = df.copy()
        filter_count = 0
        
        # 区域筛选
        if "region" in filter_config and "部门" in df_filtered.columns:
            region_keywords = filter_config["region"]
            if isinstance(region_keywords, str):
                region_keywords = [region_keywords]
            
            mask = df_filtered["部门"].str.contains('|'.join(region_keywords), na=False)
            df_filtered = df_filtered[mask]
            filter_count += 1
            self.logs.append(f"应用筛选：区域 {', '.join(region_keywords)}")
        
        # 产品类别筛选
        if "product_category" in filter_config and "产品类别" in df_filtered.columns:
            category = filter_config["product_category"]
            df_filtered = df_filtered[df_filtered["产品类别"] == category]
            filter_count += 1
            self.logs.append(f"应用筛选：产品类别 {category}")
        
        # 日期范围筛选
        if "date_range" in filter_config and "成交日期" in df_filtered.columns:
            start_date, end_date = filter_config["date_range"]
            df_filtered["成交日期"] = pd.to_datetime(df_filtered["成交日期"])
            df_filtered = df_filtered[
                (df_filtered["成交日期"] >= pd.to_datetime(start_date)) &
                (df_filtered["成交日期"] <= pd.to_datetime(end_date))
            ]
            filter_count += 1
            self.logs.append(f"应用筛选：日期范围 {start_date} - {end_date}")
        
        if filter_count > 0:
            self.logs.append(f"筛选完成：从 {len(df)} 行筛选到 {len(df_filtered)} 行")
        
        return df_filtered
    
    def calculate_weekly_sales(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算周度销售额趋势
        
        Args:
            df: 数据框
        
        Returns:
            周度销售额数据框
        """
        if "成交日期" not in df.columns or "销售金额" not in df.columns:
            return pd.DataFrame()
        
        df_weekly = df.copy()
        df_weekly["成交日期"] = pd.to_datetime(df_weekly["成交日期"])
        
        # 按周汇总（ISO周）
        df_weekly["周"] = df_weekly["成交日期"].dt.isocalendar().week
        weekly_sales = df_weekly.groupby("周")["销售金额"].sum().reset_index()
        weekly_sales.columns = ["周", "周销售额"]
        
        self.logs.append("计算周度销售额趋势")
        return weekly_sales
    
    def process_data(self, sales_df: pd.DataFrame, employee_df: Optional[pd.DataFrame] = None, 
                   product_df: Optional[pd.DataFrame] = None, filter_config: Optional[Dict] = None) -> Dict:
        """
        执行完整的数据处理流程
        
        Args:
            sales_df: 销售明细数据框
            employee_df: 员工信息数据框
            product_df: 产品信息数据框
            filter_config: 筛选配置
        
        Returns:
            处理结果字典
        """
        self.logs = []
        results = {
            "merged_df": None,
            "basic_metrics": {},
            "derived_metrics": {},
            "weekly_sales": pd.DataFrame()
        }
        
        df_processed = sales_df.copy()
        
        # 1. 关联员工信息
        if employee_df is not None:
            df_processed = self.merge_employee_info(df_processed, employee_df)
        
        # 2. 关联产品信息
        if product_df is not None:
            df_processed = self.merge_product_info(df_processed, product_df)
        
        results["merged_df"] = df_processed
        
        # 3. 应用筛选条件
        if filter_config is not None:
            df_processed = self.apply_filter(df_processed, filter_config)
        
        # 4. 计算基础指标
        results["basic_metrics"] = self.calculate_basic_metrics(df_processed)
        
        # 5. 计算衍生指标
        results["derived_metrics"] = self.calculate_derived_metrics(df_processed)
        
        # 6. 计算周度销售额趋势
        results["weekly_sales"] = self.calculate_weekly_sales(df_processed)
        
        return results
    
    def set_last_month_sales(self, last_month_sales: float):
        """
        设置上月销售额（用于环比计算）
        
        Args:
            last_month_sales: 上月销售额
        """
        self.last_month_sales = last_month_sales
        self.logs.append(f"设置上月销售额：{last_month_sales}")
    
    def export_metrics(self, metrics: Dict[str, pd.DataFrame], output_path: str):
        """
        导出指标到Excel
        
        Args:
            metrics: 指标字典
            output_path: 输出路径
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            for sheet_name, df in metrics.items():
                if not df.empty:
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        self.logs.append(f"指标已导出：{output_path}")
    
    def get_processing_summary(self) -> Dict:
        """
        获取处理摘要
        
        Returns:
            处理摘要字典
        """
        return {
            "year": self.year,
            "month": self.month,
            "month_str": self.month_str,
            "logs": self.logs,
            "log_count": len(self.logs),
            "last_month_sales": self.last_month_sales
        }
