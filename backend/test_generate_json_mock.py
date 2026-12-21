import base64
import json
import os
import tempfile

import app
app.cek_kuota = lambda authorization: None
from fastapi import HTTPException

req = app.TugasRequest.model_construct(
    nama="Pengguna Tes",
    nim="TEST-001",
    prodi="Sistem Informasi",
    fakultas="Fakultas Sains dan Teknologi",
    upbjj="Jakarta Barat",
    kode_matkul="EKMA4116",
    nama_matkul="Pengantar Manajemen",
    kode_kelas="42",
    nomor_tugas=1,
    soal="Jelaskan fungsi perencanaan",
    format="pdf",
    with_explanation=True,
    telegram_id=None,
)

app.cari_semua_referensi = lambda soal, kode_matkul, nama_matkul: [
    {"type": "BMP", "title": "BMP Tes", "link": "https://example.com", "snippet": ""}
]
app.tanya_groq = lambda *args, **kwargs: ("Jawaban tes pratinjau", None)


def fake_generator(*args):
    fd, path = tempfile.mkstemp(suffix=".pdf")
    with os.fdopen(fd, "wb") as f:
        f.write(b"%PDF-tes")
    return path


app.generate_pdf_tugas = fake_generator

# Mode JSON: teks jawaban + file base64 untuk pratinjau/riwayat di frontend.
response = app.generate_tugas(req, response="json")
payload = json.loads(response.body)
assert payload["jawaban"] == "Jawaban tes pratinjau"
assert payload["filename"] == "Tugas_TEST-001_1.pdf"
assert payload["content_type"] == "application/pdf"
assert base64.b64decode(payload["file_base64"]) == b"%PDF-tes"
assert payload["referensi"][0]["title"] == "BMP Tes"
print("[OK] generate response=json")

# Mode default tetap mengembalikan file (backward compatible).
file_response = app.generate_tugas(req)
assert os.path.isfile(file_response.path)
os.remove(file_response.path)
print("[OK] generate response=file (default)")

# Mode tidak dikenal ditolak.
try:
    app.generate_tugas(req, response="xml")
    raise AssertionError("response=xml seharusnya ditolak")
except HTTPException as exc:
    assert exc.status_code == 422
print("[OK] generate response tidak valid ditolak")
