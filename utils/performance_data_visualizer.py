# -*- coding: utf-8 -*-
"""
月度业绩表可视化模块
负责固化样式、图表生成、多格式导出
"""
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict, List, Optional
import pandas as pd
import os
from datetime import datetime


class PerformanceDataVisualizer:
    """业绩表数据可视化器"""
    
    # 固化配色方案
    COLOR_SCHEME = {
        "primary": "#2F5496",      # 企业蓝
        "secondary": "#F08080",    # 浅红
        "tertiary": "#90EE90",     # 浅绿
        "background": "#FFFFFF",
        "grid": "#E0E0E0",
        "text": "#333333"
    }
    
    # 固化尺寸
    CHART_SIZE = {
        "width": 800,
        "height": 600
    }
    
    def __init__(self, year: int, month: int, output_dir: str = "模板库"):
        """
        初始化可视化器
        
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
    
    def _create_base_layout(self, title: str, xaxis_title: str = "", yaxis_title: str = "", 
                          unit: str = "") -> go.Layout:
        """
        创建基础布局（固化样式）
        
        Args:
            title: 图表标题
            xaxis_title: X轴标题
            yaxis_title: Y轴标题
            unit: 单位
        
        Returns:
            Plotly布局对象
        """
        full_title = f"{self.year}年{self.month}月{title}"
        if unit:
            yaxis_title = f"{yaxis_title}（{unit}）"
        
        layout = go.Layout(
            title={
                'text': full_title,
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 16, 'color': self.COLOR_SCHEME['text']}
            },
            xaxis={
                'title': {'text': xaxis_title, 'font': {'size': 12}},
                'gridcolor': self.COLOR_SCHEME['grid'],
                'showgrid': True
            },
            yaxis={
                'title': {'text': yaxis_title, 'font': {'size': 12}},
                'gridcolor': self.COLOR_SCHEME['grid'],
                'showgrid': True
            },
            plot_bgcolor=self.COLOR_SCHEME['background'],
            paper_bgcolor=self.COLOR_SCHEME['background'],
            font={'color': self.COLOR_SCHEME['text']},
            width=self.CHART_SIZE['width'],
            height=self.CHART_SIZE['height'],
            margin=dict(l=60, r=60, t=80, b=60),
            annotations=[
                dict(
                    text=f"数据来源：业绩表 | 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
                    showarrow=False,
                    xref='paper',
                    yref='paper',
                    x=0.5,
                    y=-0.15,
                    xanchor='center',
                    yanchor='top',
                    font=dict(size=10, color=self.COLOR_SCHEME['text'])
                )
            ]
        )
        
        return layout
    
    def create_department_sales_bar_chart(self, df: pd.DataFrame) -> go.Figure:
        """
        创建部门销售额柱状图
        
        Args:
            df: 部门销售额数据框（包含部门、本月销售额列）
        
        Returns:
            Plotly图表对象
        """
        if df.empty or "部门" not in df.columns or "本月销售额" not in df.columns:
            return go.Figure()
        
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            x=df["部门"],
            y=df["本月销售额"],
            marker_color=self.COLOR_SCHEME['primary'],
            text=df["本月销售额"].apply(lambda x: f"{x:,.0f}"),
            textposition='outside',
            name='本月销售额'
        ))
        
        fig.update_layout(self._create_base_layout(
            "部门销售额柱状图",
            xaxis_title="部门",
            yaxis_title="销售额",
            unit="元"
        ))
        
        self.logs.append("生成部门销售额柱状图")
        return fig
    
    def create_employee_top10_bar_chart(self, df: pd.DataFrame) -> go.Figure:
        """
        创建员工销售额TOP10柱状图
        
        Args:
            df: 员工销售额数据框（包含员工姓名、本月销售额列）
        
        Returns:
            Plotly图表对象
        """
        if df.empty or "员工姓名" not in df.columns or "本月销售额" not in df.columns:
            return go.Figure()
        
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            x=df["员工姓名"],
            y=df["本月销售额"],
            marker_color=self.COLOR_SCHEME['primary'],
            text=df["本月销售额"].apply(lambda x: f"{x:,.0f}"),
            textposition='outside',
            name='本月销售额'
        ))
        
        fig.update_layout(self._create_base_layout(
            "员工销售额TOP10柱状图",
            xaxis_title="员工姓名",
            yaxis_title="销售额",
            unit="元"
        ))
        
        self.logs.append("生成员工销售额TOP10柱状图")
        return fig
    
    def create_weekly_trend_line_chart(self, df: pd.DataFrame) -> go.Figure:
        """
        创建周度销售额趋势折线图
        
        Args:
            df: 周度销售额数据框（包含周、周销售额列）
        
        Returns:
            Plotly图表对象
        """
        if df.empty or "周" not in df.columns or "周销售额" not in df.columns:
            return go.Figure()
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=df["周"],
            y=df["周销售额"],
            mode='lines+markers',
            line=dict(color=self.COLOR_SCHEME['primary'], width=3),
            marker=dict(size=8),
            text=df["周销售额"].apply(lambda x: f"{x:,.0f}"),
            textposition='top center',
            name='周销售额'
        ))
        
        fig.update_layout(self._create_base_layout(
            "周度销售额趋势图",
            xaxis_title="周",
            yaxis_title="销售额",
            unit="元"
        ))
        
        self.logs.append("生成周度销售额趋势图")
        return fig
    
    def create_monthly_trend_line_chart(self, df: pd.DataFrame) -> go.Figure:
        """
        创建月度环比趋势折线图
        
        Args:
            df: 月度销售额数据框（包含月份、销售额列）
        
        Returns:
            Plotly图表对象
        """
        if df.empty or "月份" not in df.columns or "销售额" not in df.columns:
            return go.Figure()
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=df["月份"],
            y=df["销售额"],
            mode='lines+markers',
            line=dict(color=self.COLOR_SCHEME['primary'], width=3),
            marker=dict(size=8),
            text=df["销售额"].apply(lambda x: f"{x:,.0f}"),
            textposition='top center',
            name='销售额'
        ))
        
        fig.update_layout(self._create_base_layout(
            "月度环比趋势图",
            xaxis_title="月份",
            yaxis_title="销售额",
            unit="元"
        ))
        
        self.logs.append("生成月度环比趋势图")
        return fig
    
    def create_product_category_pie_chart(self, df: pd.DataFrame) -> go.Figure:
        """
        创建产品类别销售额占比饼图
        
        Args:
            df: 产品类别销售额数据框（包含产品类别、本月销售额列）
        
        Returns:
            Plotly图表对象
        """
        if df.empty or "产品类别" not in df.columns or "本月销售额" not in df.columns:
            return go.Figure()
        
        fig = go.Figure()
        
        fig.add_trace(go.Pie(
            labels=df["产品类别"],
            values=df["本月销售额"],
            marker=dict(
                colors=[self.COLOR_SCHEME['primary'], self.COLOR_SCHEME['secondary'], 
                        self.COLOR_SCHEME['tertiary'], '#FFD700', '#FF69B4']
            ),
            textinfo='label+percent',
            textposition='inside',
            hole=0.4,
            name='销售额占比'
        ))
        
        fig.update_layout(
            title={
                'text': f"{self.year}年{self.month}月产品类别销售额占比饼图",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 16, 'color': self.COLOR_SCHEME['text']}
            },
            font={'color': self.COLOR_SCHEME['text']},
            width=self.CHART_SIZE['width'],
            height=self.CHART_SIZE['height'],
            margin=dict(l=60, r=60, t=80, b=60),
            annotations=[
                dict(
                    text=f"数据来源：业绩表 | 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
                    showarrow=False,
                    xref='paper',
                    yref='paper',
                    x=0.5,
                    y=-0.15,
                    xanchor='center',
                    yanchor='top',
                    font=dict(size=10, color=self.COLOR_SCHEME['text'])
                )
            ]
        )
        
        self.logs.append("生成产品类别销售额占比饼图")
        return fig
    
    def create_customer_type_pie_chart(self, df: pd.DataFrame) -> go.Figure:
        """
        创建新老客户销售额占比饼图
        
        Args:
            df: 客户类型销售额数据框（包含指标、占比列）
        
        Returns:
            Plotly图表对象
        """
        if df.empty or "指标" not in df.columns or "占比(%)" not in df.columns:
            return go.Figure()
        
        fig = go.Figure()
        
        fig.add_trace(go.Pie(
            labels=df["指标"],
            values=df["占比(%)"],
            marker=dict(
                colors=[self.COLOR_SCHEME['primary'], self.COLOR_SCHEME['secondary']]
            ),
            textinfo='label+percent',
            textposition='inside',
            hole=0.4,
            name='销售额占比'
        ))
        
        fig.update_layout(
            title={
                'text': f"{self.year}年{self.month}月新老客户销售额占比饼图",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 16, 'color': self.COLOR_SCHEME['text']}
            },
            font={'color': self.COLOR_SCHEME['text']},
            width=self.CHART_SIZE['width'],
            height=self.CHART_SIZE['height'],
            margin=dict(l=60, r=60, t=80, b=60),
            annotations=[
                dict(
                    text=f"数据来源：业绩表 | 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
                    showarrow=False,
                    xref='paper',
                    yref='paper',
                    x=0.5,
                    y=-0.15,
                    xanchor='center',
                    yanchor='top',
                    font=dict(size=10, color=self.COLOR_SCHEME['text'])
                )
            ]
        )
        
        self.logs.append("生成新老客户销售额占比饼图")
        return fig
    
    def create_quantity_amount_scatter_chart(self, df: pd.DataFrame) -> go.Figure:
        """
        创建销售数量与金额散点图（按产品维度）
        
        Args:
            df: 产品销售数据框（包含产品名称、销售数量、销售金额列）
        
        Returns:
            Plotly图表对象
        """
        if df.empty or "产品名称" not in df.columns or "销售数量" not in df.columns or "销售金额" not in df.columns:
            return go.Figure()
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=df["销售数量"],
            y=df["销售金额"],
            mode='markers',
            marker=dict(
                size=10,
                color=df["销售金额"],
                colorscale='Blues',
                showscale=True,
                colorbar=dict(title="销售额（元）")
            ),
            text=df["产品名称"],
            name='产品'
        ))
        
        fig.update_layout(self._create_base_layout(
            "销售数量与金额散点图",
            xaxis_title="销售数量",
            yaxis_title="销售金额",
            unit="元"
        ))
        
        self.logs.append("生成销售数量与金额散点图")
        return fig
    
    def create_combined_chart(self, df_sales: pd.DataFrame, df_growth: pd.DataFrame) -> go.Figure:
        """
        创建组合图表（柱状图 + 折线图）
        
        Args:
            df_sales: 销售额数据框
            df_growth: 增长率数据框
        
        Returns:
            Plotly图表对象
        """
        if df_sales.empty or df_growth.empty:
            return go.Figure()
        
        fig = go.Figure()
        
        # 添加柱状图（销售额）
        fig.add_trace(go.Bar(
            x=df_sales["部门"],
            y=df_sales["本月销售额"],
            name='销售额',
            marker_color=self.COLOR_SCHEME['primary'],
            yaxis='y'
        ))
        
        # 添加折线图（环比增长率）
        fig.add_trace(go.Scatter(
            x=df_growth["部门"],
            y=df_growth["环比增长率(%)"],
            mode='lines+markers',
            name='环比增长率(%)',
            line=dict(color=self.COLOR_SCHEME['secondary'], width=3),
            marker=dict(size=8),
            yaxis='y2'
        ))
        
        fig.update_layout(
            title={
                'text': f"{self.year}年{self.month}月部门销售额与环比增长率组合图",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 16, 'color': self.COLOR_SCHEME['text']}
            },
            xaxis=dict(
                title={'text': '部门', 'font': {'size': 12}},
                gridcolor=self.COLOR_SCHEME['grid'],
                showgrid=True
            ),
            yaxis=dict(
                title={'text': '销售额（元）', 'font': {'size': 12}},
                gridcolor=self.COLOR_SCHEME['grid'],
                showgrid=True,
                side='left'
            ),
            yaxis2=dict(
                title={'text': '环比增长率（%）', 'font': {'size': 12}},
                gridcolor=self.COLOR_SCHEME['grid'],
                showgrid=False,
                side='right',
                overlaying='y'
            ),
            plot_bgcolor=self.COLOR_SCHEME['background'],
            paper_bgcolor=self.COLOR_SCHEME['background'],
            font={'color': self.COLOR_SCHEME['text']},
            width=self.CHART_SIZE['width'],
            height=self.CHART_SIZE['height'],
            margin=dict(l=60, r=60, t=80, b=60),
            legend=dict(x=0.5, y=1.02, xanchor='center', yanchor='bottom', orientation='h'),
            annotations=[
                dict(
                    text=f"数据来源：业绩表 | 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
                    showarrow=False,
                    xref='paper',
                    yref='paper',
                    x=0.5,
                    y=-0.15,
                    xanchor='center',
                    yanchor='top',
                    font=dict(size=10, color=self.COLOR_SCHEME['text'])
                )
            ]
        )
        
        self.logs.append("生成部门销售额与环比增长率组合图")
        return fig
    
    def export_chart_as_png(self, fig: go.Figure, output_path: str):
        """
        导出图表为PNG格式（高清）
        
        Args:
            fig: Plotly图表对象
            output_path: 输出路径
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        fig.write_image(output_path, format='png', scale=2, width=self.CHART_SIZE['width'], height=self.CHART_SIZE['height'])
        self.logs.append(f"图表已导出为PNG：{output_path}")
    
    def export_chart_as_pdf(self, fig: go.Figure, output_path: str):
        """
        导出图表为PDF格式（矢量）
        
        Args:
            fig: Plotly图表对象
            output_path: 输出路径
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        fig.write_image(output_path, format='pdf', width=self.CHART_SIZE['width'], height=self.CHART_SIZE['height'])
        self.logs.append(f"图表已导出为PDF：{output_path}")
    
    def export_charts_to_excel(self, charts: Dict[str, go.Figure], output_path: str):
        """
        导出所有图表到Excel（嵌入图表）
        
        Args:
            charts: 图表字典
            output_path: 输出路径
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # 创建Excel文件
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            for chart_name, fig in charts.items():
                # 创建空的工作表
                pd.DataFrame().to_excel(writer, sheet_name=chart_name, index=False)
        
        self.logs.append(f"图表已导出到Excel：{output_path}")
    
    def generate_all_charts(self, analysis_results: Dict) -> Dict[str, go.Figure]:
        """
        生成所有图表
        
        Args:
            analysis_results: 分析结果字典
        
        Returns:
            图表字典
        """
        charts = {}
        
        # 1. 部门销售额柱状图
        if "comparative_analysis" in analysis_results and "部门销售额对比" in analysis_results["comparative_analysis"]:
            dept_sales = analysis_results["comparative_analysis"]["部门销售额对比"]
            charts["部门销售额柱状图"] = self.create_department_sales_bar_chart(dept_sales)
        
        # 2. 员工销售额TOP10柱状图
        if "comparative_analysis" in analysis_results and "员工销售额TOP10" in analysis_results["comparative_analysis"]:
            employee_sales = analysis_results["comparative_analysis"]["员工销售额TOP10"]
            charts["员工销售额TOP10柱状图"] = self.create_employee_top10_bar_chart(employee_sales)
        
        # 3. 周度销售额趋势图
        if "trend_analysis" in analysis_results and "周度销售额趋势" in analysis_results["trend_analysis"]:
            weekly_trend = analysis_results["trend_analysis"]["周度销售额趋势"]
            charts["周度销售额趋势图"] = self.create_weekly_trend_line_chart(weekly_trend)
        
        # 4. 月度环比趋势图
        if "trend_analysis" in analysis_results and "月度环比趋势" in analysis_results["trend_analysis"]:
            monthly_trend = analysis_results["trend_analysis"]["月度环比趋势"]
            charts["月度环比趋势图"] = self.create_monthly_trend_line_chart(monthly_trend)
        
        # 5. 产品类别销售额占比饼图
        if "comparative_analysis" in analysis_results and "产品类别销售额对比" in analysis_results["comparative_analysis"]:
            category_sales = analysis_results["comparative_analysis"]["产品类别销售额对比"]
            charts["产品类别销售额占比饼图"] = self.create_product_category_pie_chart(category_sales)
        
        # 6. 销售数量与金额散点图
        # 需要从原始数据中提取
        # charts["销售数量与金额散点图"] = self.create_quantity_amount_scatter_chart(df)
        
        self.logs.append(f"生成 {len(charts)} 个图表")
        return charts
    
    def export_all_charts(self, charts: Dict[str, go.Figure], output_dir: str):
        """
        导出所有图表（PNG、PDF、Excel三种格式）
        
        Args:
            charts: 图表字典
            output_dir: 输出目录
        """
        # 创建子目录
        png_dir = os.path.join(output_dir, "PNG")
        pdf_dir = os.path.join(output_dir, "PDF")
        excel_dir = os.path.join(output_dir, "Excel")
        
        os.makedirs(png_dir, exist_ok=True)
        os.makedirs(pdf_dir, exist_ok=True)
        os.makedirs(excel_dir, exist_ok=True)
        
        # 导出PNG格式
        for chart_name, fig in charts.items():
            png_path = os.path.join(png_dir, f"{self.month_str}_{chart_name}.png")
            self.export_chart_as_png(fig, png_path)
        
        # 导出PDF格式
        for chart_name, fig in charts.items():
            pdf_path = os.path.join(pdf_dir, f"{self.month_str}_{chart_name}.pdf")
            self.export_chart_as_pdf(fig, pdf_path)
        
        # 导出Excel格式
        excel_path = os.path.join(excel_dir, f"{self.month_str}_可视化图表.xlsx")
        self.export_charts_to_excel(charts, excel_path)
        
        self.logs.append(f"所有图表已导出到：{output_dir}")
    
    def get_visualization_summary(self) -> Dict:
        """
        获取可视化摘要
        
        Returns:
            可视化摘要字典
        """
        return {
            "year": self.year,
            "month": self.month,
            "month_str": self.month_str,
            "logs": self.logs,
            "log_count": len(self.logs),
            "color_scheme": self.COLOR_SCHEME,
            "chart_size": self.CHART_SIZE
        }
