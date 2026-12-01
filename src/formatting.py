"""Format angka gaya Indonesia (titik ribuan, koma desimal)."""
import pandas as pd


def fmt_id(angka, desimal: int = 0) -> str:
    if angka is None or pd.isna(angka):
        return "-"
    s = f"{angka:,.{desimal}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")
