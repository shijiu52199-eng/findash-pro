import pandas as pd
from io import BytesIO
from datetime import datetime

def get_excel_buffer(df, sheet_name="财务数据"):
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    buffer.seek(0)
    return buffer

def generate_finance_report(kpi, df, date_col):
    # 可后续补充KPI，此处保留框架
    return "# FinDash Pro 财务报告\n生成时间：" + datetime.now().strftime('%Y-%m-%d %H:%M')