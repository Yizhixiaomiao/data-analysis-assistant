import pandas as pd
from typing import Optional


class Aggregator:
    def aggregate(
        self,
        df: pd.DataFrame,
        x_col: str,
        y_cols: list,
        group_col: Optional[str] = None,
        method: str = "sum"
    ) -> pd.DataFrame:
        group_cols = [x_col]
        if group_col:
            group_cols.append(group_col)

        agg_funcs = {
            "sum": "sum",
            "mean": "mean",
            "count": "count",
            "max": "max",
            "min": "min",
            "median": "median",
        }

        agg_method = agg_funcs.get(method, "sum")
        result = df.groupby(group_cols, observed=True)[y_cols].agg(agg_method).reset_index()

        if not group_col and len(y_cols) == 1:
            total = result[y_cols[0]].sum()
            if total != 0:
                result["占比"] = result[y_cols[0]] / total

        return result
