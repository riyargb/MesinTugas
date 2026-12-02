from types import SimpleNamespace
from pathlib import Path
import os
import csv

import app
import openpyxl
from docx import Document
from PIL import Image

req = SimpleNamespace(
    nomor_tugas=1,
    nama="Mahasiswa Tes",
    nim="000000000",
    prodi="Sistem Informasi",
    fakultas="Sains dan Teknologi",
    upbjj="Jakarta Barat",
    nama_matkul="Pengantar Sistem Informasi",
    kode_matkul="MK0001",
    kode_kelas="01",
)

jawaban = """# Contoh Jawaban

Ini paragraf pertama untuk pengujian export.

| A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|
| 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| 8 | 9 | 10 | 11 | 12 | 13 | 14 |

## Kesimpulan

- Poin pertama
- Poin kedua

**Teks tebal** dan *teks miring*.
"""

refs = [
    {
        "type": "BMP",
        "title": "Referensi Pengujian",
        "link": "https://example.com"
    }
]

results = {}
failures = []

def run_test(name, function):
    try:
        path = function()
        if not path or not os.path.exists(path):
            raise RuntimeError("File tidak ditemukan")

        size = os.path.getsize(path)
        if size <= 0:
            raise RuntimeError("File kosong")

        results[name] = path
        print(f"[OK] {name}: {size:,} bytes")

    except Exception as exc:
        failures.append((name, exc))
        print(f"[GAGAL] {name}: {type(exc).__name__}: {exc")

run_test(
    "PDF",
    lambda: app.generate_pdf_tugas(req, jawaban, refs, None)
)

run_test(
    "DOCX",
    lambda: app.generate_docx_tugas(req, jawaban, refs, None)
)

run_test(
    "TXT",
    lambda: app.generate_txt_tugas(req, jawaban, refs)
)

run_test(
    "CSV",
    lambda: app.generate_csv_tugas(req, jawaban, refs)
)

run_test(
    "XLSX",
    lambda: app.generate_excel_tugas(req, jawaban, refs)
)

run_test(
    "PNG",
    lambda: app.generate_png_tugas(req, jawaban, refs, None)
)

print("\n--- Pemeriksaan isi file ---")

if "DOCX" in results:
    doc = Document(results["DOCX"])
    print("DOCX tabel:", len(doc.tables))
    print("DOCX paragraf:", len(doc.paragraphs))

if "CSV" in results:
    with open(results["CSV"], encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    print("CSV baris:", len(rows))

if "XLSX" in results:
    wb = openpyxl.load_workbook(results["XLSX"], read_only=True)
    ws = wb["Jawaban"]
    print("XLSX kolom sheet Jawaban:", ws.max_column)
    print("XLSX baris sheet Jawaban:", ws.max_row)
    wb.close()

if "PNG" in results:
    with Image.open(results["PNG"]) as image:
        print("PNG dimensi:", image.size)

print("\nFile hasil tes disimpan sementara di:")
for name, path in results.items():
    print(name, "=>", path)

if failures:
    names = ", ".join(name for name, _ in failures)
    raise SystemExit(f"Export smoke test failed: {names}")

print("\nSemua format ekspor smoke test berhasil.")
