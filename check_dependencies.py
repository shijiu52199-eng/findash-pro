#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
依赖项检查脚本
"""
import subprocess
import sys

def check_dependency(package):
    """检查单个依赖项是否安装"""
    try:
        __import__(package)
        return True
    except ImportError:
        return False

def check_all_dependencies():
    """检查所有必要的依赖项"""
    dependencies = [
        "streamlit",
        "pandas",
        "numpy",
        "plotly",
        "openpyxl",
        "pyarrow"
    ]
    
    missing = []
    for dep in dependencies:
        if not check_dependency(dep):
            missing.append(dep)
    
    if missing:
        print(f"缺少以下依赖项: {', '.join(missing)}")
        print("请运行: pip install " + " ".join(missing))
        return False
    else:
        print("所有依赖项已安装")
        return True

if __name__ == "__main__":
    check_all_dependencies()