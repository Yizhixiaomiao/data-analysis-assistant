import os
import pandas as pd
from typing import Dict, Tuple, Optional


COLUMN_KEYWORDS = {
    "time":     ["月份", "日期", "时间", "年月", "month", "date", "period"],
    "region":   ["区域", "地区", "大区", "省份", "region", "area"],
    "customer": ["客户", "客户名", "客户名称", "customer", "client"],
    "amount":   ["销售额", "金额", "营收", "收入", "amount", "revenue", "sales"],
    "quantity": ["销量", "数量", "台数", "件数", "quantity", "volume"],
    "profit":   ["利润", "毛利", "净利", "profit"],
    "yoy":      ["同比", "同比增长", "yoy", "year_over_year"],
    "mom":      ["环比", "环比增长", "mom", "month_over_month"],
    "product":  ["产品", "产品型号", "产品名称", "product", "model"],
    "person":   ["负责人", "销售", "业务员", "salesperson"],
}


class DataLoader:
    def __init__(self):
        self.df: Optional[pd.DataFrame] = None
        self.column_meta: Dict[str, dict] = {}

    def load_excel(self, file_path: str) -> Tuple[pd.DataFrame, Dict[str, dict]]:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        if ext == '.xlsx':
            self.df = pd.read_excel(file_path, engine='openpyxl')
        elif ext == '.xls':
            self.df = pd.read_excel(file_path, engine='xlrd')
        else:
            raise ValueError(f"不支持的文件格式: {ext}")

        self._analyze_columns()
        return self.df, self.column_meta

    def _analyze_columns(self):
        if self.df is None:
            return
        self.column_meta = {}
        columns = list(self.df.columns)
        for col in columns:
            dtype = self._infer_column_type(col)
            category = self._categorize_column(col)
            self.column_meta[col] = {
                "dtype": dtype,
                "category": category,
                "non_null_count": int(self.df[col].notna().sum()),
                "null_count": int(self.df[col].isna().sum()),
            }

    def _infer_column_type(self, col: str) -> str:
        if self.df is None or col not in self.df.columns:
            return "unknown"
        series = self.df[col].dropna()
        if len(series) == 0:
            return "unknown"

        if pd.api.types.is_numeric_dtype(self.df[col]):
            return "numeric"
        if pd.api.types.is_datetime64_any_dtype(self.df[col]):
            return "date"

        numeric_count = 0
        date_count = 0
        total = min(len(series), 100)

        for val in series.head(total):
            if isinstance(val, (int, float)):
                numeric_count += 1
            elif isinstance(val, str):
                try:
                    float(val)
                    numeric_count += 1
                except ValueError:
                    pass
                try:
                    pd.to_datetime(val)
                    date_count += 1
                except (ValueError, TypeError):
                    pass
            elif hasattr(val, 'item'):
                try:
                    float(val.item())
                    numeric_count += 1
                except (ValueError, TypeError):
                    pass

        if numeric_count / total > 0.8:
            return "numeric"
        if date_count / total > 0.8:
            return "date"
        return "text"

    def _categorize_column(self, col: str) -> str:
        col_lower = col.lower()
        for category, keywords in COLUMN_KEYWORDS.items():
            for keyword in keywords:
                if keyword.lower() in col_lower:
                    return category
        return "other"

    def get_numeric_columns(self) -> list:
        return [col for col, meta in self.column_meta.items() if meta["dtype"] == "numeric"]

    def get_text_columns(self) -> list:
        return [col for col, meta in self.column_meta.items() if meta["dtype"] == "text"]

    def get_date_columns(self) -> list:
        return [col for col, meta in self.column_meta.items() if meta["dtype"] == "date"]

    def get_all_columns(self) -> list:
        return list(self.df.columns) if self.df is not None else []
