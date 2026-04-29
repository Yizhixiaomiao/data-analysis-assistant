import pandas as pd
from typing import List, Dict, Any


class AlertEngine:
    def __init__(self, rules: list):
        self.rules = rules

    def evaluate(self, df: pd.DataFrame) -> list:
        alerts = []
        stats = self._calc_stats(df)

        for rule in self.rules:
            mask = self._evaluate_condition(df, rule["condition"], stats)
            if mask.any():
                affected = df[mask]
                alerts.append({
                    "rule_id": rule.get("id", ""),
                    "rule_name": rule["name"],
                    "level": rule["level"],
                    "message": rule["message"],
                    "count": len(affected),
                    "details": self._build_alert_detail(affected, rule)
                })

        return alerts

    def _calc_stats(self, df: pd.DataFrame) -> Dict[str, Dict[str, float]]:
        stats = {}
        for col in df.select_dtypes(include='number').columns:
            stats[col] = {
                "mean": df[col].mean(),
                "median": df[col].median(),
                "std": df[col].std(),
                "sum": df[col].sum(),
                "max": df[col].max(),
                "min": df[col].min(),
            }
        return stats

    def _evaluate_condition(self, df, condition, stats) -> pd.Series:
        if condition.get("type") == "composite":
            masks = [self._evaluate_condition(df, sub, stats) for sub in condition["sub_conditions"]]
            if condition["logic"] == "and":
                result = masks[0]
                for m in masks[1:]:
                    result = result & m
                return result
            else:
                result = masks[0]
                for m in masks[1:]:
                    result = result | m
                return result

        col = condition["column"]
        op = condition["operator"]
        val = condition["value"]

        if condition.get("value_type") == "expression":
            val = self._eval_expression(val, df[col])

        op_map = {
            ">": "gt", "<": "lt", ">=": "ge",
            "<=": "le", "==": "eq", "!=": "ne"
        }

        if col not in df.columns:
            return pd.Series(False, index=df.index)

        if op in op_map:
            return getattr(df[col], op_map[op])(val)
        elif op == "in":
            return df[col].isin(val if isinstance(val, list) else [val])

        return pd.Series(False, index=df.index)

    def _eval_expression(self, expr: str, series: pd.Series) -> float:
        stats_map = {
            "mean": series.mean(),
            "median": series.median(),
            "std": series.std(),
            "sum": series.sum(),
            "max": series.max(),
            "min": series.min(),
        }
        for name, value in stats_map.items():
            expr = expr.replace(name, str(value))
        try:
            return float(eval(expr))
        except Exception:
            return 0.0

    def _build_alert_detail(self, affected: pd.DataFrame, rule: dict) -> list:
        details = []
        for _, row in affected.head(10).iterrows():
            detail = ", ".join([f"{col}: {row[col]}" for col in affected.columns if col in row])
            details.append(detail)
        return details
