"""Konfigurasi & konstanta dashboard (warna, nama file, tema)."""
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
NAMA_CSV_NETFLIX = "netflix_titles.csv"
KANDIDAT_CSV = [BASE_DIR / "data" / NAMA_CSV_NETFLIX, BASE_DIR / NAMA_CSV_NETFLIX]

KOLOM_NETFLIX_WAJIB = {"type", "title", "listed_in"}

WARNA = {
    "aksen": "#E50914",
    "aksen2": "#B20710",
    "konfirmasi": "#E50914",
    "sekunder": "#F5F5F1",
    "netral": "#808080",
    "highlight": "#FFD700",
    "sukses": "#2ECC71",
    "info": "#3498DB",
    "movie": "#E50914",
    "tvshow": "#F5C518",
    "bulan_biasa": "#2A2A2A",
}

PALET_KATEGORI = ["#E50914", "#F5C518", "#2ECC71", "#3498DB", "#9B59B6",
                  "#E67E22", "#1ABC9C", "#E91E63", "#00BCD4", "#FF9800"]

PLOT_CONFIG = {
    "displaylogo": False,
    "scrollZoom": True,
    "modeBarButtonsToAdd": ["toImage", "drawrect", "eraseshape"],
}

LAYOUT_PLOT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#F5F5F1"),
    margin=dict(t=50, b=40, l=40, r=20),
)
