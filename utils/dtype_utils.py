import pandas as pd


def optimize_dtypes(df: pd.DataFrame) -> pd.DataFrame:
    """
    优化 DataFrame 的数据类型以减少内存使用。

    策略：
    - 整型 / 浮点型列：使用 downcast 压缩到最小合适类型
    - 字符串列：仅在唯一值数量不太多时转换为 category，避免长文本占用更多内存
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
        # 唯一值数量限制，避免长文本被错误转换为 category
        if nunique > 0 and nunique <= 5000 and nunique / row_count < 0.5:
            df[col] = df[col].astype("category")

    return df

