"""k-anonymity / l-diversity helpers for structured (CSV) data."""
import pandas as pd


def k_anonymity(df: pd.DataFrame, quasi_cols: list[str]) -> dict:
    cols = [c for c in quasi_cols if c in df.columns]
    if not cols or df.empty:
        return {"k": None, "unique_rows": 0, "rows": len(df)}
    sizes = df.groupby(cols, dropna=False).size()
    return {"k": int(sizes.min()), "unique_rows": int((sizes == 1).sum()),
            "rows": len(df), "quasi_identifiers": cols}


def l_diversity(df: pd.DataFrame, quasi_cols: list[str], sensitive_col: str):
    cols = [c for c in quasi_cols if c in df.columns]
    if not cols or sensitive_col not in df.columns:
        return None
    return int(df.groupby(cols, dropna=False)[sensitive_col].nunique().min())


def generalize_numeric(series: pd.Series, bin_size: int) -> pd.Series:
    lo = (series // bin_size) * bin_size
    return lo.astype(int).astype(str) + "-" + (lo + bin_size - 1).astype(int).astype(str)
