# -*- coding: utf-8 -*-
from datetime import datetime
from dataclasses import dataclass, field
from typing import Dict, Optional
import difflib
import pandas as pd

PAGE_CONFIG = {
    "page_title": "FinDash Pro v2.3",
    "page_icon": "🎯",
    "layout": "wide",
    "initial_sidebar_state": "expanded"
}

APP_TITLE = "🎯 FinDash Pro v2.3"
APP_SUBTITLE = "百万行 · 模板一键还原 · 多图表 · 完美透视表"
COPYRIGHT = f"FinDash Pro v2.3 | 更新时间：{datetime.now().strftime('%Y.%m')}"

def suggest_column_mapping(main_cols, aux_cols, cutoff=0.6, top_n=3):
    suggestions = {}
    for m_col in main_cols:
        matches = difflib.get_close_matches(m_col, aux_cols, n=top_n, cutoff=cutoff)
        if matches:
            suggestions[m_col] = matches
    return suggestions

@dataclass
class DataState:
    main_df: Optional[pd.DataFrame] = None
    aux_dfs: Dict[str, pd.DataFrame] = field(default_factory=dict)
    cleaned_df: Optional[pd.DataFrame] = None
    merged_df: Optional[pd.DataFrame] = None
    matched_df: Optional[pd.DataFrame] = None
    pivot_dfs: Dict[str, pd.DataFrame] = field(default_factory=dict)
    pivot_configs: Dict[str, dict] = field(default_factory=dict)
    charts: list = field(default_factory=list)   # 统一图表管理
    cleaning_config: dict = field(default_factory=lambda: {"date_col": "无", "amount_col": "无", "remove_dup": True})
    log: str = ""
    
    def get_memory_usage(self) -> dict:
        """获取内存使用情况"""
        memory_usage = {}
        
        if self.main_df is not None:
            memory_usage["main_df"] = f"{self.main_df.memory_usage(deep=True).sum() / 1024**2:.2f} MB"
        
        for name, df in self.aux_dfs.items():
            memory_usage[f"aux_df_{name}"] = f"{df.memory_usage(deep=True).sum() / 1024**2:.2f} MB"
        
        if self.cleaned_df is not None:
            memory_usage["cleaned_df"] = f"{self.cleaned_df.memory_usage(deep=True).sum() / 1024**2:.2f} MB"
        
        if self.merged_df is not None:
            memory_usage["merged_df"] = f"{self.merged_df.memory_usage(deep=True).sum() / 1024**2:.2f} MB"
        
        if self.matched_df is not None:
            memory_usage["matched_df"] = f"{self.matched_df.memory_usage(deep=True).sum() / 1024**2:.2f} MB"
        
        for name, df in self.pivot_dfs.items():
            memory_usage[f"pivot_df_{name}"] = f"{df.memory_usage(deep=True).sum() / 1024**2:.2f} MB"
        
        return memory_usage
    
    def clear_unused_data(self):
        """清理未使用的数据，释放内存"""
        # 清理临时数据
        self.merged_df = None
        self.matched_df = None
        
        # 清理大的透视表结果，只保留最近的5个
        if len(self.pivot_dfs) > 5:
            # 保留最近创建的5个透视表
            pivot_names = list(self.pivot_dfs.keys())[-5:]
            self.pivot_dfs = {name: self.pivot_dfs[name] for name in pivot_names}
            self.pivot_configs = {name: self.pivot_configs[name] for name in pivot_names}
    
    def optimize_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """优化数据类型，减少内存使用。

        注意：此处避免从 utils 导入以防循环依赖，
        仅在本模块内实现一份轻量逻辑。
        """
        if df is None or df.empty:
            return df

        # 优化数值类型
        for col in df.select_dtypes(include=["int64"]).columns:
            df[col] = pd.to_numeric(df[col], downcast="integer")

        for col in df.select_dtypes(include=["float64"]).columns:
            df[col] = pd.to_numeric(df[col], downcast="float")

        # 优化字符串类型：仅对唯一值数量相对较少的列做 category 转换
        row_count = len(df)
        if row_count == 0:
            return df

        for col in df.select_dtypes(include=["object"]).columns:
            nunique = df[col].nunique(dropna=True)
            if nunique > 0 and nunique <= 5000 and nunique / row_count < 0.5:
                df[col] = df[col].astype("category")

        return df

MERGE_HOW_MAP = {
    "左连接（主表保留全部）": "left",
    "内连接（仅保留匹配行）": "inner",
    "右连接（辅助表保留全部）": "right"
}
MATCH_MODE = ["精确匹配", "模糊匹配（包含）"]
PLOT_THEME = "plotly_white"
ANOMALY_COLOR_MAP = {True: "#FF4B4B", False: "#2ECC71"}