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
    nama_matkul="Pengujian PNG",
    kode_kelas="A",
    nomor_tugas=1,
)

# Tes 1: jawaban pendek harus menghasilkan PNG
short_answer = """
## Pendahuluan

Ini adalah pengujian PNG satu halaman.

## Pembahasan

Generator harus menghasilkan gambar PNG biasa.
"""

short_path = app.generate_png_tugas(
    req, short_answer, [], None
)

print("\nTes PNG pendek:", short_path)
assert short_path.endswith(".png"), "Jawaban pendek seharusnya PNG"

with Image.open(short_path) as img:
    assert img.size == (1240, 1754), img.size
    print("Ukuran PNG pendek:", img.size)

# Tes 2: jawaban panjang harus menghasilkan ZIP multi-halaman
long_answer = "\n\n".join(
    f"## Bagian {i}\n\n" +
    "\n".join(
        f"Ini adalah isi paragraf ke-{j} pada bagian {i}. "
        "Kalimat ini digunakan untuk menguji pemotongan halaman "
        "dan memastikan teks tidak hilang."
        for j in range(1, 9)
    )
    for i in range(1, 31)
)

long_path = app.generate_png_tugas(
    req, long_answer, [], None
)

print("\nTes PNG panjang:", long_path)
assert long_path.endswith(".zip"), (
    "Jawaban panjang seharusnya menghasilkan ZIP"
)

with zipfile.ZipFile(long_path) as z:
    names = z.namelist()

    print("Jumlah halaman:", len(names))
    print("Nama halaman pertama:", names[:3])
    print("Nama halaman terakhir:", names[-1])

    expected = [
        f"Tugas_{i:02d}.png"
        for i in range(1, len(names) + 1)
    ]

    assert names == expected, "Urutan/nama halaman tidak sesuai"

    for name in names:
        with z.open(name) as file:
            with Image.open(file) as img:
                assert img.size == (1240, 1754), (
                    name, img.size
                )

print("\nSEMUA TES PNG MULTI-HALAMAN BERHASIL")
