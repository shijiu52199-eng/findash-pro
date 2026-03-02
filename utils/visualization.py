# -*- coding: utf-8 -*-
"""
可视化模块：所有图表封装，统一主题与样式
"""
import plotly.express as px
import pandas as pd
from config.settings import PLOT_THEME, ANOMALY_COLOR_MAP


def _optimize_data(df, max_rows=10000):
    """
    优化数据大小，对大型数据集进行采样
    :param df: 输入DataFrame
    :param max_rows: 最大行数阈值
    :return: 优化后的DataFrame
    """
    if len(df) > max_rows:
        # 对大型数据集进行随机采样
        sample_ratio = min(1.0, max_rows / len(df))
        df = df.sample(frac=sample_ratio, random_state=42)
    return df


def plot_trend_line(df, x_col, y_col, color_col=None, title="趋势图"):
    """趋势线图"""
    # 优化数据大小
    df_opt = _optimize_data(df)
    
    fig = px.line(
        df_opt, x=x_col, y=y_col,
        color=color_col,
        title=title,
        template=PLOT_THEME,
        # 优化渲染性能
        render_mode="svg"  # 使用SVG渲染模式，适合大型数据集
    )
    return fig


def plot_pie_chart(df, names_col, values_col, title="饼图", hole=0.4):
    """饼图/环形图"""
    # 饼图通常需要聚合数据，先按分类字段分组求和
    df_grouped = df.groupby(names_col, as_index=False)[values_col].sum()
    
    # 限制分类数量，只显示前10个，其余归为"其他"
    if len(df_grouped) > 10:
        top_10 = df_grouped.nlargest(10, values_col)
        other_sum = df_grouped[~df_grouped[names_col].isin(top_10[names_col])][values_col].sum()
        if other_sum > 0:
            other_row = pd.DataFrame({names_col: ["其他"], values_col: [other_sum]})
            df_grouped = pd.concat([top_10, other_row], ignore_index=True)
    
    fig = px.pie(
        df_grouped, names=names_col, values=values_col,
        title=title,
        template=PLOT_THEME,
        hole=hole
    )
    return fig


def plot_bar_chart(df, x_col, y_col, color_col=None, title="柱状图"):
    """柱状图"""
    # 优化数据大小
    df_opt = _optimize_data(df)
    
    fig = px.bar(
        df_opt, x=x_col, y=y_col,
        color=color_col,
        title=title,
        template=PLOT_THEME,
        # 优化渲染性能
        render_mode="svg"  # 使用SVG渲染模式，适合大型数据集
    )
    return fig


def plot_anomaly_scatter(df, x_col, y_col, color_col=None, title="异常值散点图"):
    """
    散点图（若color_col为None则绘制普通散点图，否则按颜色分类着色）
    """
    # 优化数据大小
    df_opt = _optimize_data(df, max_rows=5000)  # 散点图对数据量更敏感，设置更小的阈值
    
    render_mode = "webgl"
    if color_col is None:
        fig = px.scatter(
            df_opt,
            x=x_col,
            y=y_col,
            title=title,
            template=PLOT_THEME,
            # 使用 WebGL 渲染，提升大规模散点图性能
            render_mode=render_mode,
        )
    else:
        fig = px.scatter(
            df_opt,
            x=x_col,
            y=y_col,
            color=color_col,
            title=title,
            template=PLOT_THEME,
            # 使用 WebGL 渲染，提升大规模散点图性能
            render_mode=render_mode,
        )
    return fig