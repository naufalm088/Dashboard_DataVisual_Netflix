"""Utilitas ekspor data, chart, dan state."""
from __future__ import annotations

import io
import json
import zipfile

import pandas as pd
import plotly.graph_objects as go

try:
    import openpyxl  # noqa: F401
    XLSX_OK = True
except Exception:
    XLSX_OK = False

try:
    import kaleido  # noqa: F401
    PNG_OK = True
except Exception:
    PNG_OK = False


def df_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


def df_to_xlsx_bytes(df: pd.DataFrame) -> bytes | None:
    if not XLSX_OK:
        return None
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df.to_excel(w, index=False, sheet_name="data")
    return buf.getvalue()


def fig_to_html_bytes(fig: go.Figure) -> bytes:
    return fig.to_html(include_plotlyjs="cdn").encode("utf-8")


def fig_to_png_bytes(fig: go.Figure) -> bytes | None:
    if not PNG_OK:
        return None
    try:
        return fig.to_image(format="png")
    except Exception:
        return None


def charts_to_zip(chart_map: dict[str, go.Figure]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, fig in chart_map.items():
            z.writestr(f"{name}.html", fig.to_html(include_plotlyjs="cdn"))
    return buf.getvalue()


def state_to_json_bytes(state: dict) -> bytes:
    return json.dumps(state, default=str, indent=2, ensure_ascii=False).encode("utf-8")
