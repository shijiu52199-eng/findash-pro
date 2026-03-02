# -*- coding: utf-8 -*-
"""
性能测试脚本：测试优化后的代码处理百万行数据的能力
"""
import pandas as pd
import numpy as np
import time
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.data_processor import create_pivot_table
from config.settings import DataState


def generate_large_data(num_rows=1000000):
    """
    生成百万行测试数据
    :param num_rows: 数据行数
    :return: 测试DataFrame
    """
    print(f"生成 {num_rows} 行测试数据...")
    start_time = time.time()
    
    # 生成日期数据
    dates = pd.date_range('2023-01-01', periods=365, freq='D')
    date_col = np.random.choice(dates, size=num_rows)
    
    # 生成分类数据
    categories = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J']
    cat_col = np.random.choice(categories, size=num_rows)
    
    # 生成数值数据
    value1 = np.random.randn(num_rows) * 1000
    value2 = np.random.randint(100, 10000, size=num_rows)
    value3 = np.random.uniform(0, 1, size=num_rows)
    
    # 创建DataFrame
    df = pd.DataFrame({
        'date': date_col,
        'category': cat_col,
        'value1': value1,
        'value2': value2,
        'value3': value3
    })
    
    end_time = time.time()
    print(f"数据生成完成，耗时: {end_time - start_time:.2f} 秒")
    print(f"数据大小: {df.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")
    return df


def test_pivot_table_performance(df):
    """
    测试透视表性能
    """
    print("\n测试透视表性能...")
    start_time = time.time()
    
    try:
        # 测试创建透视表
        pivot_df = create_pivot_table(
            df=df,
            index_cols=['category'],
            values_cols=['value1', 'value2'],
            aggfunc=['sum', 'mean']
        )
        end_time = time.time()
        print(f"透视表创建完成，耗时: {end_time - start_time:.2f} 秒")
        print(f"透视表形状: {pivot_df.shape}")
    except Exception as e:
        print(f"测试失败: {e}")


def test_memory_management():
    """
    测试内存管理功能
    """
    print("\n测试内存管理功能...")
    data_state = DataState()
    
    # 生成测试数据
    df1 = generate_large_data(500000)
    df2 = generate_large_data(500000)
    
    # 存储数据
    data_state.main_df = df1
    data_state.cleaned_df = df2
    
    # 测试内存使用情况
    print("\n初始内存使用:")
    memory_usage = data_state.get_memory_usage()
    for key, value in memory_usage.items():
        if isinstance(value, (int, float)):
            print(f"{key}: {value:.2f} MB")
        else:
            print(f"{key}: {value}")
    
    # 测试数据类型优化
    print("\n优化数据类型...")
    start_time = time.time()
    # 分别优化每个DataFrame
    if data_state.main_df is not None:
        data_state.main_df = data_state.optimize_data_types(data_state.main_df)
    if data_state.cleaned_df is not None:
        data_state.cleaned_df = data_state.optimize_data_types(data_state.cleaned_df)
    end_time = time.time()
    print(f"数据类型优化完成，耗时: {end_time - start_time:.2f} 秒")
    
    # 测试优化后的内存使用
    print("\n优化后内存使用:")
    memory_usage_opt = data_state.get_memory_usage()
    for key, value in memory_usage_opt.items():
        if isinstance(value, (int, float)):
            print(f"{key}: {value:.2f} MB")
        else:
            print(f"{key}: {value}")
    
    # 测试清理未使用数据
    print("\n清理未使用数据...")
    data_state.clear_unused_data()
    
    # 测试清理后的内存使用
    print("\n清理后内存使用:")
    memory_usage_clean = data_state.get_memory_usage()
    for key, value in memory_usage_clean.items():
        if isinstance(value, (int, float)):
            print(f"{key}: {value:.2f} MB")
        else:
            print(f"{key}: {value}")


def test_data_loading():
    """
    测试数据加载性能（跳过，因为需要streamlit环境）
    """
    print("\n跳过数据加载测试（需要streamlit环境）")


if __name__ == "__main__":
    # 重定向输出到文件
    with open('performance_test_results.txt', 'w', encoding='utf-8') as f:
        # 保存原始stdout
        original_stdout = sys.stdout
        sys.stdout = f
        
        print("开始性能测试...")
        
        # 测试数据生成
        df = generate_large_data(1000000)
        
        # 测试透视表性能
        test_pivot_table_performance(df)
        
        # 测试内存管理
        test_memory_management()
        
        # 测试数据加载
        test_data_loading()
        
        print("\n性能测试完成！")
        
        # 恢复原始stdout
        sys.stdout = original_stdout
    
    print("测试结果已保存到 performance_test_results.txt")