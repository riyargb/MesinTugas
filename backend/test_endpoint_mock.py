import os
import tempfile
import app
app.cek_kuota = lambda authorization: None
from fastapi import HTTPException

# Buat request tanpa menjalankan validasi eksternal.
req = app.TugasRequest.model_construct(
    nama="Pengguna Tes",
    nim="TEST-001",
    prodi="Sistem Informasi",
    fakultas="Fakultas Sains dan Teknologi",
    upbjj="Jakarta Barat",
    kode_matkul="MK-TEST",
    nama_matkul="Mata Kuliah Tes",
    kode_kelas="KELAS-TEST",
    nomor_tugas=1,
    soal="Soal tes endpoint",
    format="pdf",
    with_explanation=True,
    telegram_id=None,
)

# Mock pencarian referensi dan AI.
app.cari_semua_referensi = lambda soal, kode_matkul, nama_matkul: []
app.tanya_groq = lambda *args, **kwargs: (
    "Jawaban tes endpoint",
    None,
)

# Mock generator agar setiap format menghasilkan file tes.
def fake_generator(*args):
    fd, path = tempfile.mkstemp(suffix=".test")
    with os.fdopen(fd, "wb") as f:
        f.write(b"file tes endpoint")
    return path

app.generate_pdf_tugas = fake_generator
app.generate_docx_tugas = fake_generator
app.generate_txt_tugas = fake_generator
app.generate_csv_tugas = fake_generator
app.generate_excel_tugas = fake_generator
app.generate_png_tugas = fake_generator

# Tes semua format yang didukung.
for fmt in ["pdf", "docx", "txt", "csv", "excel", "png"]:
    req.format = fmt
    response = app.generate_tugas(req)

    assert os.path.isfile(response.path), f"{fmt}: file tidak ada"
    assert os.path.getsize(response.path) > 0, f"{fmt}: file kosong"

    print(f"[OK] Endpoint {fmt.upper()}")

# Format tidak valid harus ditolak sebelum AI dipanggil.
called = {"ai": False}

def fake_ai(*args, **kwargs):
    called["ai"] = True
    return "jawaban", None

app.tanya_groq = fake_ai
req.format = "format-tidak-valid"

try:
    app.generate_tugas(req)
    raise AssertionError("Format tidak valid seharusnya ditolak")
except HTTPException as e:
    assert e.status_code == 422
    assert called["ai"] is False
    print("[OK] Format tidak valid ditolak sebelum AI")

print("\nSemua tes endpoint mock berhasil.")
