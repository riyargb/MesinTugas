from types import SimpleNamespace
from pathlib import Path
from PIL import Image
import zipfile
import app

req = SimpleNamespace(
    nama="Salman Andreas",
    nim="000000000",
    prodi="Sistem Informasi",
    fakultas="Sains dan Teknologi",
    upbjj="Jakarta Barat",
    kode_matkul="MK000",
    nama_matkul="Pengujian Tabel Multi-Halaman",
    kode_kelas="A",
    nomor_tugas=1,
)

# Tabel panjang untuk menguji pemisahan halaman
table = [
    "| No | Nama Kegiatan | Keterangan |",
    "|---:|---|---|",
]

for i in range(1, 101):
    table.append(
        f"| {i} | Kegiatan pengujian {i} | "
        f"Penjelasan isi baris tabel nomor {i} "
        f"untuk menguji pagination tabel. |"
    )

answer = """
## Pengujian Pagination Tabel

Tabel berikut digunakan untuk menguji apakah tabel panjang
dapat dibagi ke beberapa halaman.

""" + "\n".join(table) + """

## Kesimpulan

Tabel berhasil dibuat untuk pengujian multi-halaman.
"""

path = app.generate_png_tugas(req, answer, [], None)

print("Output:", path)

assert path.endswith(".zip"), (
    "Tabel panjang seharusnya menghasilkan ZIP multi-halaman"
)

output_dir = Path.home() / "MesinTugasUt" / "test_png_table_pages"
output_dir.mkdir(parents=True, exist_ok=True)

with zipfile.ZipFile(path) as z:
    names = z.namelist()

    print("Jumlah halaman:", len(names))
    print("Daftar halaman:", names)

    expected = [
        f"Tugas_{i:02d}.png"
        for i in range(1, len(names) + 1)
    ]

    assert names == expected, "Nama atau urutan halaman salah"

    for name in names:
        destination = output_dir / name

        with z.open(name) as source:
            destination.write_bytes(source.read())

        with Image.open(destination) as img:
            assert img.size == (1240, 1754), (
                name, img.size
            )

print("Halaman diekstrak ke:", output_dir)
print("TES TABEL MULTI-HALAMAN BERHASIL")

# Re-trigger backend sync after HF_TOKEN secret refresh (2026-12-17)
