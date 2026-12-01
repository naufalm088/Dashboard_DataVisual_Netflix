# Dashboard Data Interaktif (Netflix + Mode Generik)

Dashboard Streamlit dengan tema gelap ala Netflix untuk dataset Netflix Titles, plus mode generik yang bisa membaca CSV/Excel/JSON/Parquet apa pun dengan deteksi kolom otomatis.

## Cara menjalankan

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Buka `http://localhost:8501`. Tekan F5 di VS Code (konfigurasi `.vscode/launch.json`).

## Struktur proyek

```
app.py            # tata letak, filter, tab, ekspor
src/config.py     # warna, tema, plot config
src/data.py       # loader multi-format, pembersihan, filter, agregasi
src/schema.py     # inferensi tipe kolom & deteksi skema Netflix
src/charts.py     # grafik Netflix + generik
src/insights.py   # insight otomatis
src/export.py     # ekspor CSV/Excel/HTML/PNG/ZIP/JSON
src/formatting.py # format angka gaya Indonesia
data/             # dataset bawaan (Netflix)
```

## Fitur

- Dataset bawaan: Netflix Titles (dengan pembersihan rating/durasi, parse tanggal, pecah multi-nilai).
- Upload dataset apa pun: auto-detect kolom tanggal/numerik/kategorikal/teks, filter otomatis.
- Filter, KPI, tab Overview/Tren/Kategori/Distribusi/Relasi/Data/Insight/Ekspor.
- Ekspor data (CSV/Excel), chart (HTML, PNG on-demand), insight, state filter (JSON), semua chart (ZIP).
- Bookmark filter via state; multi-file upload (concat/join).

## Catatan

- PNG membutuhkan `kaleido` (sudah di requirements).
- Excel membutuhkan `openpyxl` (sudah di requirements).
