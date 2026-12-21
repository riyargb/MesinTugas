import zipfile
from formatting import parse_markdown, markdown_to_plain, markdown_to_reportlab
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.background import BackgroundTask
from pydantic import BaseModel
from typing import Optional
import tempfile, os, re, requests, json, csv, base64
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

PDF_FONT_REGULAR = "Helvetica"
PDF_FONT_BOLD = "Helvetica-Bold"
PDF_FONT_ITALIC = "Helvetica-Oblique"
PDF_FONT_BOLD_ITALIC = "Helvetica-BoldOblique"
PDF_FONT_MONO = "Courier"


def register_unicode_pdf_fonts():
    """Gunakan font TrueType dengan dukungan Unicode bila tersedia."""
    global PDF_FONT_REGULAR, PDF_FONT_BOLD
    global PDF_FONT_ITALIC, PDF_FONT_BOLD_ITALIC, PDF_FONT_MONO

    font_dir_candidates = [
        "/usr/share/fonts/truetype/dejavu",
        "/data/data/com.termux/files/usr/share/fonts/TTF",
    ]

    for font_dir in font_dir_candidates:
        regular = os.path.join(font_dir, "DejaVuSans.ttf")
        bold = os.path.join(font_dir, "DejaVuSans-Bold.ttf")
        italic = os.path.join(font_dir, "DejaVuSans-Oblique.ttf")
        bold_italic = os.path.join(font_dir, "DejaVuSans-BoldOblique.ttf")
        mono = os.path.join(font_dir, "DejaVuSansMono.ttf")

        if not all(os.path.isfile(path) for path in (
            regular, bold, italic, bold_italic, mono
        )):
            continue

        try:
            pdfmetrics.registerFont(TTFont("MesinTugas-DejaVu", regular))
            pdfmetrics.registerFont(TTFont("MesinTugas-DejaVu-Bold", bold))
            pdfmetrics.registerFont(TTFont("MesinTugas-DejaVu-Oblique", italic))
            pdfmetrics.registerFont(
                TTFont("MesinTugas-DejaVu-BoldOblique", bold_italic)
            )
            pdfmetrics.registerFont(TTFont("MesinTugas-DejaVu-Mono", mono))
            pdfmetrics.registerFontFamily(
                "MesinTugas-DejaVu",
                normal="MesinTugas-DejaVu",
                bold="MesinTugas-DejaVu-Bold",
                italic="MesinTugas-DejaVu-Oblique",
                boldItalic="MesinTugas-DejaVu-BoldOblique",
            )

            PDF_FONT_REGULAR = "MesinTugas-DejaVu"
            PDF_FONT_BOLD = "MesinTugas-DejaVu-Bold"
            PDF_FONT_ITALIC = "MesinTugas-DejaVu-Oblique"
            PDF_FONT_BOLD_ITALIC = "MesinTugas-DejaVu-BoldOblique"
            PDF_FONT_MONO = "MesinTugas-DejaVu-Mono"
            return True
        except Exception:
            continue

    return False


PDF_UNICODE_FONT_READY = register_unicode_pdf_fonts()
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Image, Table, TableStyle, HRFlowable
)
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PIL import Image as PILImage, ImageDraw, ImageFont
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

LOGO_URL = "https://ptvprecxvebtudmohwbj.supabase.co/storage/v1/object/public/upload/318236c5e3aace722693690af415cd51.jpg"
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
SERPER_API_KEY = os.environ.get("SERPER_API_KEY", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
BIRU_UT = colors.HexColor("#003087")
PAGE_W, PAGE_H = A4
MARGIN = 20 * mm

def download_logo():
    try:
        r = requests.get(LOGO_URL, timeout=10)
        r.raise_for_status()
        if not r.content:
            return None
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
        tmp.write(r.content)
        tmp.close()
        return tmp.name
    except:
        return None

def serper_search(query: str, num: int = 3) -> list:
    try:
        r = requests.post(
            "https://google.serper.dev/search",
            headers={
                "X-API-KEY": SERPER_API_KEY,
                "Content-Type": "application/json",
            },
            json={"q": query, "num": num},
            timeout=10,
        )
        return r.json().get("organic", [])
    except:
        return []

def cari_bmp(kode_matkul: str, nama_matkul: str) -> list:
    skip_domains = ["youtube.com", "tiktok.com", "instagram.com",
                   "twitter.com", "facebook.com", "brainly.co.id", "scribd.com"]
    queries = [
        kode_matkul + " BMP site:repository.ut.ac.id",
        kode_matkul + " " + nama_matkul + " buku materi pokok universitas terbuka",
        nama_matkul + " modul UT pustaka.ut.ac.id",
        kode_matkul + " " + nama_matkul + " BMP pdf",
    ]
    for query in queries:
        results = serper_search(query, 3)
        for item in results:
            link = item.get("link", "")
            if not any(d in link for d in skip_domains):
                return [{
                    "type": "BMP",
                    "title": item.get("title", ""),
                    "link": link,
                    "snippet": item.get("snippet", ""),
                }]
    return []

def cari_jurnal(soal: str, nama_matkul: str) -> list:
    skip_domains = ["youtube.com", "tiktok.com", "instagram.com",
                   "twitter.com", "facebook.com", "brainly.co.id", "scribd.com"]
    queries = [
        soal[:60] + " " + nama_matkul + " jurnal akademik",
        soal[:60] + " site:scholar.google.com OR site:sinta.kemdikbud.go.id",
        nama_matkul + " " + soal[:40] + " repository OR jurnal OR penelitian",
    ]
    refs = []
    seen_links = set()
    for query in queries:
        results = serper_search(query, 5)
        for item in results:
            link = item.get("link", "")
            if link not in seen_links and not any(d in link for d in skip_domains):
                refs.append({
                    "type": "Jurnal/Buku",
                    "title": item.get("title", ""),
                    "link": link,
                    "snippet": item.get("snippet", ""),
                })
                seen_links.add(link)
            if len(refs) >= 3:
                return refs
    return refs

def cari_video(soal: str, nama_matkul: str) -> list:
    query = soal[:60] + " " + nama_matkul + " site:youtube.com"
    results = serper_search(query, 3)
    for item in results[:1]:
        link = item.get("link", "")
        if "youtube.com" in link:
            return [{
                "type": "Video",
                "title": item.get("title", ""),
                "link": link,
                "snippet": item.get("snippet", ""),
            }]
    return []

def cari_semua_referensi(soal: str, kode_matkul: str, nama_matkul: str) -> list:
    refs = []
    refs += cari_bmp(kode_matkul, nama_matkul)
    refs += cari_jurnal(soal, nama_matkul)[:1]
    refs += cari_video(soal, nama_matkul)[:1]
    return refs

def deteksi_jenis_chart(soal: str) -> str:
    """
    Deteksi jenis grafik berdasarkan permintaan grafik yang jelas.
    Tidak memicu grafik hanya karena soal mengandung kata
    'fungsi', 'persamaan', atau 'linear'.
    """
    teks = str(soal or "").lower()
    teks = re.sub(r"\s+", " ", teks).strip()

    # Diagram lingkaran / pie chart
    pie_keywords = (
        "diagram lingkaran",
        "diagram pie",
        "grafik pie",
        "pie chart",
        "buat pie",
        "buat diagram lingkaran",
    )

    if any(keyword in teks for keyword in pie_keywords):
        return "pie"

    # Diagram batang / bar chart
    bar_keywords = (
        "diagram batang",
        "grafik batang",
        "diagram bar",
        "grafik bar",
        "bar chart",
        "histogram",
        "buat diagram batang",
    )

    if any(keyword in teks for keyword in bar_keywords):
        return "bar"

    # Grafik garis
    line_keywords = (
        "grafik garis",
        "diagram garis",
        "line chart",
        "grafik fungsi",
        "grafik persamaan",
        "gambar grafik",
        "buat grafik garis",
        "plot grafik",
    )

    if any(keyword in teks for keyword in line_keywords):
        return "line"

    # Persamaan atau koordinat hanya memicu grafik
    # jika soal juga secara eksplisit meminta grafik.
    meminta_grafik = any(
        keyword in teks
        for keyword in (
            "buat grafik",
            "gambarkan grafik",
            "gambar grafik",
            "plot grafik",
            "plot fungsi",
        )
    )

    if meminta_grafik:
        if re.search(r"\by\s*=", teks) or re.search(r"f\s*\(\s*x\s*\)\s*=", teks):
            return "line"

        if re.search(r"\(\s*-?\d+(?:[.,]\d+)?\s*,\s*-?\d+(?:[.,]\d+)?\s*\)", teks):
            return "line"

    return "none"

def buat_pie_chart(judul: str, data_dict: dict) -> str:
    try:
        fig, ax = plt.subplots(figsize=(6, 6), facecolor="white")
        labels = list(data_dict.keys())
        values = list(data_dict.values())
        chart_colors = ["#003087", "#FFD700", "#1A9BAA", "#E8A020", "#27AE60", "#D94040", "#9B59B6"]
        wedges, texts, autotexts = ax.pie(
            values, labels=labels,
            colors=chart_colors[:len(labels)],
            autopct="%1.1f%%", startangle=90,
            wedgeprops=dict(edgecolor="white", linewidth=2),
            textprops={"fontsize": 10},
        )
        for at in autotexts:
            at.set_fontsize(9)
            at.set_color("white")
            at.set_fontweight("bold")
        ax.set_title(judul, fontsize=12, fontweight="bold", color="#003087", pad=15)
        plt.tight_layout()
        buf = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        fig.savefig(buf.name, dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        return buf.name
    except:
        return None

def buat_bar_chart(judul: str, data_dict: dict) -> str:
    try:
        fig, ax = plt.subplots(figsize=(7, 4.5), facecolor="white")
        labels = list(data_dict.keys())
        values = list(data_dict.values())
        chart_colors = ["#003087", "#FFD700", "#1A9BAA", "#E8A020", "#27AE60"]
        bars = ax.bar(labels, values, color=chart_colors[:len(labels)],
                      edgecolor="white", linewidth=1.5, width=0.6)
        for bar, val in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                   str(val), ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax.set_title(judul, fontsize=12, fontweight="bold", color="#003087", pad=12)
        ax.set_facecolor("#F8F9FA")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        plt.tight_layout()
        buf = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        fig.savefig(buf.name, dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        return buf.name
    except:
        return None

def buat_line_chart(judul: str, data_dict: dict) -> str:
    try:
        fig, ax = plt.subplots(figsize=(7, 5), facecolor="white")
        chart_colors = ["#003087", "#E8A020", "#27AE60", "#D94040"]
        for i, (label, points) in enumerate(data_dict.items()):
            if isinstance(points, list) and len(points) >= 2:
                xs = [p[0] for p in points]
                ys = [p[1] for p in points]
                ax.plot(xs, ys, color=chart_colors[i % len(chart_colors)],
                       linewidth=2.5, label=label, marker="o", markersize=5)
        ax.axhline(y=0, color="black", linewidth=0.8)
        ax.axvline(x=0, color="black", linewidth=0.8)
        ax.grid(True, alpha=0.3, linestyle="--")
        ax.set_facecolor("#F8F9FA")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.set_title(judul, fontsize=12, fontweight="bold", color="#003087", pad=12)
        ax.legend(fontsize=9)
        plt.tight_layout()
        buf = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        fig.savefig(buf.name, dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        return buf.name
    except:
        return None

def clean_latex(text: str) -> str:
    """Konversi simbol LaTeX umum menjadi Unicode yang mudah dibaca."""
    import re

    if not text:
        return ""

    # Hilangkan pembungkus matematika
    text = re.sub(r"\\\((.*?)\\\)", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"\\\[(.*?)\\\]", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"\$\$(.*?)\$\$", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"(?<!\\)\$(.+?)(?<!\\)\$", r"\1", text, flags=re.DOTALL)

    # Konversi struktur matematika umum agar DOCX/TXT/CSV/Excel/PNG
    # tetap terbaca, bukan menampilkan command LaTeX mentah.
    def overline_content(match):
        content = match.group(1)
        return "".join(
            char + "\u0305" if char.isalnum() else char
            for char in content
        )

    text = re.sub(
        r"\\(?:bar|overline)\s*\{([^{}]+)\}",
        overline_content,
        text,
    )

    for _ in range(8):
        updated = re.sub(
            r"\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}",
            r"(\1)/(\2)",
            text,
        )
        if updated == text:
            break
        text = updated

    text = re.sub(
        r"\\sqrt\s*\{([^{}]+)\}",
        r"√(\1)",
        text,
    )

    replacements = {
        "rightarrow": "→",
        "leftarrow": "←",
        "leftrightarrow": "↔",
        "Rightarrow": "⇒",
        "Leftarrow": "⇐",
        "Leftrightarrow": "⇔",
        "land": "∧",
        "wedge": "∧",
        "lor": "∨",
        "vee": "∨",
        "neg": "¬",
        "lnot": "¬",
        "forall": "∀",
        "exists": "∃",
        "therefore": "∴",
        "because": "∵",
        "neq": "≠",
        "ne": "≠",
        "leq": "≤",
        "le": "≤",
        "geq": "≥",
        "ge": "≥",
        "in": "∈",
        "notin": "∉",
        "subset": "⊂",
        "subseteq": "⊆",
        "supset": "⊃",
        "supseteq": "⊇",
        "cup": "∪",
        "cap": "∩",
        "times": "×",
        "cdot": "·",
        "pm": "±",
        "approx": "≈",
        "equiv": "≡",
        "sum": "Σ",
        "prod": "Π",
        "int": "∫",
        "emptyset": "∅",
        "infty": "∞",
        "alpha": "α",
        "beta": "β",
        "gamma": "γ",
        "Delta": "Δ",
        "theta": "θ",
        "lambda": "λ",
        "mu": "μ",
        "pi": "π",
        "sigma": "σ",
        "omega": "ω",
    }

    # Perintah yang lebih panjang diganti lebih dahulu
    for command in sorted(replacements, key=len, reverse=True):
        pattern = r"\\" + re.escape(command) + r"(?![A-Za-z])"
        text = re.sub(pattern, replacements[command], text)

    # Perintah teks sederhana: \text{kata}
    text = re.sub(r"\\text\s*\{([^{}]*)\}", r"\1", text)

    # Bersihkan delimiter dan code fence
    text = re.sub(r"\\\(|\\\)|\\\[|\\\]", "", text)
    text = re.sub(r"```[a-zA-Z]*\n?", "", text)
    text = text.replace("```", "")

    # DOCX/XML dan XLSX tidak menerima karakter kontrol ASCII.
    # Pertahankan tab, newline, dan carriage return yang valid.
    text = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F]", "", text)

    return text.strip()

def pilih_model(soal: str) -> str:
    teks = soal.lower()
    panjang = len(soal)
    # Soal panjang (>3000 karakter) -> pakai model cepat biar gak kena TPM limit
    if panjang > 3000:
        return "openai/gpt-oss-20b"
    # Matematika & logika kompleks -> GPT-OSS 120B
    if any(k in teks for k in [
        "determinan", "matriks", "integral", "turunan", "limit",
        "persamaan", "pertidaksamaan", "aljabar", "vektor", "spl",
        "probabilitas", "statistika", "hitung", "det ", "kofaktor",
        "eliminasi", "substitusi", "fungsi", "grafik", "akar",
        "logaritma", "trigonometri", "geometri", "buktikan",
        "pembuktian", "teorema", "kalkulus", "diferensial"
    ]):
        return "openai/gpt-oss-120b"
    # Tugas umum -> GPT-OSS 120B
    if any(k in teks for k in [
        "jelaskan", "uraikan", "analisis", "essay", "makalah",
        "diskusi", "pendapat", "definisi", "pengertian", "sejarah",
        "manfaat", "dampak", "pengaruh", "hubungan", "perbedaan"
    ]):
        return "openai/gpt-oss-120b"
    # Default -> GPT-OSS 120B
    return "openai/gpt-oss-120b"


def normalisasi_karakter(text: str) -> str:
    """Membersihkan karakter rusak sebelum jawaban masuk ke format ekspor."""
    import unicodedata

    if not isinstance(text, str):
        return str(text)

    text = unicodedata.normalize("NFKC", text)

    # Normalisasi spasi dan tanda kutip.
    text = text.replace("\u00A0", " ")
    text = text.replace("\u200B", "")
    text = text.replace("\u200C", "")
    text = text.replace("\u200D", "")
    text = text.replace("\uFEFF", "")
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    text = text.replace("\u201C", '"').replace("\u201D", '"')

    # Samakan tanda hubung yang sering bermasalah pada font PDF.
    for dash in ("\u2010", "\u2011", "\u2012", "\u2013", "\u2014", "\u2212"):
        text = text.replace(dash, "-")

    # Kotak di antara huruf/angka dianggap pemisah kata.
    text = re.sub(
        r"(?<=[A-Za-z0-9])[\u25A0\u25A1\u25AA\u25AB](?=[A-Za-z0-9])",
        "/",
        text,
    )

    # Hilangkan kotak placeholder yang tersisa.
    for bad_char in ("\u25A0", "\u25A1", "\u25AA", "\u25AB", "\uFFFD"):
        text = text.replace(bad_char, " ")

    # Hapus control character yang tidak diperlukan, pertahankan tab dan newline.
    text = "".join(
        ch for ch in text
        if ch in "\n\t" or unicodedata.category(ch) not in ("Cc", "Cf")
    )

    # Rapikan spasi tanpa menghapus struktur paragraf.
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def tanya_groq(soal: str, matkul: str, refs: list, with_explanation: bool) -> tuple:
    import math

    ref_text = ""
    if refs:
        ref_text = "\n\nReferensi:\n"
        for i, ref in enumerate(refs[:3]):
            if not isinstance(ref, dict):
                continue
            ref_text += (
                str(i + 1)
                + ". ["
                + str(ref.get("type", "Referensi"))
                + "] "
                + str(ref.get("snippet", ""))[:500]
                + "\n"
            )

    jenis_chart = deteksi_jenis_chart(soal)
    chart_instruction = ""

    if jenis_chart in ("pie", "bar"):
        chart_instruction = f"""
Jika soal meminta atau membutuhkan grafik {jenis_chart}, buat metadata grafik
di bagian PALING AKHIR jawaban hanya jika data numerik yang relevan tersedia.
Gunakan data dari soal atau hasil perhitungan jawaban. Jangan mengarang data.
Maksimal 7 kategori untuk pie dan 5 kategori untuk bar.
Format metadata harus berupa JSON valid satu baris:
CHART_TYPE: {jenis_chart}
CHART_TITLE: judul grafik
CHART_DATA: {{"kategori 1": 10, "kategori 2": 20}}
Jika data tidak cukup, jangan keluarkan metadata grafik.
"""

    elif jenis_chart == "line":
        chart_instruction = """
Jika soal meminta grafik garis atau grafik persamaan, buat metadata grafik
di bagian PALING AKHIR jawaban hanya jika persamaan atau data tersedia.
Jangan menggunakan persamaan contoh yang tidak terdapat dalam soal.
Gunakan titik koordinat hasil perhitungan yang benar.
Format metadata harus berupa JSON valid satu baris:
CHART_TYPE: line
CHART_TITLE: judul grafik
CHART_DATA: {"nama garis": [[0, 0], [1, 2], [2, 4]]}
Setiap garis harus memiliki minimal dua titik [x, y].
Jika data tidak cukup, jangan keluarkan metadata grafik.
"""

    if with_explanation:
        explanation_instruction = (
            "Berikan penjelasan yang cukup, langkah pengerjaan, "
            "rumus yang relevan, dan kesimpulan jika diperlukan."
        )
    else:
        explanation_instruction = (
            "Berikan jawaban langsung, padat, dan tepat. "
            "Jangan menambahkan uraian panjang atau penjelasan yang tidak diperlukan."
        )

    prompt = (
        "Kerjakan semua soal berikut dengan teliti.\n"
        "Mata kuliah: " + str(matkul) + "\n"
        "Bahasa: ikuti instruksi bahasa yang diminta dalam soal. "
        "Jika mata kuliah atau soal menggunakan Bahasa Inggris, jawab dalam "
        "Bahasa Inggris kecuali soal secara jelas meminta bahasa lain. "
        "Untuk mata kuliah bahasa asing, gunakan bahasa yang sedang dipelajari "
        "sesuai instruksi soal. Jika soal berbahasa Indonesia, jawab dalam "
        "Bahasa Indonesia. Jangan menerjemahkan istilah teknis tanpa alasan.\n"
        "Format: gunakan heading Jawaban Soal 1:, Jawaban Soal 2:, dan seterusnya "
        "untuk setiap soal. Jangan mengulang judul atau frasa soal setelah heading. "
        "Jangan menggabungkan jawaban dari nomor soal yang berbeda.\n"
        + explanation_instruction
        + "\nGunakan informasi yang tersedia. Jangan mengarang fakta, data, "
        "referensi, atau hasil perhitungan. Jika informasi tidak cukup, "
        "jelaskan bagian yang belum dapat dipastikan.\n"
        + chart_instruction
        + ref_text
        + "\n\nSoal:\n"
        + str(soal)
    )

    try:
        model = pilih_model(soal)
        max_tokens = 8192 if model == "openai/gpt-oss-20b" else 16384

        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": "Bearer " + GROQ_API_KEY,
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "max_tokens": max_tokens,
                "temperature": 0.5,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=90,
        )

        try:
            data = response.json()
        except ValueError:
            return (
                "Gagal API: server mengembalikan respons yang bukan JSON "
                "(HTTP " + str(response.status_code) + ").",
                None,
            )

        if response.status_code >= 400 or "error" in data:
            error_data = data.get("error", {})
            if isinstance(error_data, dict):
                error_message = error_data.get("message", str(error_data))
            else:
                error_message = str(error_data)

            return "Gagal API: " + error_message, None

        choices = data.get("choices")
        if not choices:
            return "Gagal: respons AI tidak memiliki choices.", None

        message = choices[0].get("message", {})
        full = message.get("content")

        if not isinstance(full, str) or not full.strip():
            return "Gagal: AI mengembalikan jawaban kosong.", None

        chart_path = None

        match_type = re.search(
            r"(?m)^\s*CHART_TYPE:\s*(pie|bar|line)\s*$",
            full,
            re.IGNORECASE,
        )
        match_title = re.search(
            r"(?m)^\s*CHART_TITLE:\s*(.*?)\s*$",
            full,
        )
        data_marker = re.search(
            r"(?m)^\s*CHART_DATA:\s*",
            full,
        )

        if match_type and data_marker:
            try:
                chart_type = match_type.group(1).lower()
                chart_title = (
                    match_title.group(1).strip()
                    if match_title and match_title.group(1).strip()
                    else "Diagram"
                )

                data_start = data_marker.end()
                raw_data = full[data_start:].lstrip()
                leading_space = len(full[data_start:]) - len(raw_data)

                decoder = json.JSONDecoder()
                chart_data, json_length = decoder.raw_decode(raw_data)

                valid_chart = (
                    isinstance(chart_data, dict)
                    and bool(chart_data)
                    and all(
                        isinstance(label, str) and label.strip()
                        for label in chart_data.keys()
                    )
                )

                if chart_type in ("pie", "bar"):
                    max_categories = 7 if chart_type == "pie" else 5

                    valid_chart = (
                        valid_chart
                        and len(chart_data) <= max_categories
                        and all(
                            isinstance(value, (int, float))
                            and not isinstance(value, bool)
                            and math.isfinite(value)
                            and value >= 0
                            for value in chart_data.values()
                        )
                    )

                    if chart_type == "pie" and valid_chart:
                        total = sum(chart_data.values())
                        valid_chart = (
                            math.isfinite(total)
                            and total > 0
                        )

                elif chart_type == "line":
                    valid_chart = (
                        valid_chart
                        and len(chart_data) <= 5
                        and all(
                            isinstance(points, list)
                            and 2 <= len(points) <= 100
                            and all(
                                isinstance(point, (list, tuple))
                                and len(point) == 2
                                and all(
                                    isinstance(value, (int, float))
                                    and not isinstance(value, bool)
                                    and math.isfinite(value)
                                    for value in point
                                )
                                for point in points
                            )
                            for points in chart_data.values()
                        )
                    )

                if valid_chart:
                    try:
                        if chart_type == "pie":
                            chart_path = buat_pie_chart(
                                chart_title, chart_data
                            )
                        elif chart_type == "bar":
                            chart_path = buat_bar_chart(
                                chart_title, chart_data
                            )
                        elif chart_type == "line":
                            chart_path = buat_line_chart(
                                chart_title, chart_data
                            )
                    except Exception:
                        # Grafik gagal dibuat; jawaban teks tetap digunakan.
                        chart_path = None

                # Hapus metadata grafik dari teks jawaban.
                data_end = data_start + leading_space + json_length
                full = full[:data_marker.start()] + full[data_end:]

            except (ValueError, TypeError, KeyError, IndexError):
                # Grafik gagal dibuat; jawaban teks tetap dipertahankan.
                chart_path = None

        full = re.sub(
            r"(?m)^\s*CHART_TYPE:\s*.*$",
            "",
            full,
        )
        full = re.sub(
            r"(?m)^\s*CHART_TITLE:\s*.*$",
            "",
            full,
        )
        full = re.sub(
            r"(?m)^\s*CHART_DATA:\s*.*$",
            "",
            full,
        )

        clean = normalisasi_karakter(clean_latex(full))
        return clean.strip(), chart_path

    except requests.exceptions.Timeout:
        return "Gagal generate: permintaan ke AI mengalami timeout.", None
    except requests.exceptions.RequestException as e:
        return "Gagal generate: koneksi API bermasalah: " + str(e), None
    except Exception as e:
        return "Gagal generate: " + str(e), None

def kirim_telegram(chat_id: str, text: str, file_path: str, filename: str):
    try:
        msg = "📄 *Hasil Tugas UT*\n\n" + text[:300] + "..."
        requests.post(
            "https://api.telegram.org/bot" + TELEGRAM_BOT_TOKEN + "/sendMessage",
            json={"chat_id": chat_id, "text": msg, "parse_mode": "Markdown"},
            timeout=10,
        )
        with open(file_path, "rb") as f:
            requests.post(
                "https://api.telegram.org/bot" + TELEGRAM_BOT_TOKEN + "/sendDocument",
                data={"chat_id": chat_id, "caption": filename},
                files={"document": (filename, f)},
                timeout=30,
            )
    except:
        pass

class TugasRequest(BaseModel):
    nama: str
    nim: str
    prodi: str
    fakultas: str
    upbjj: str
    kode_matkul: str
    nama_matkul: str
    kode_kelas: str
    nomor_tugas: int
    soal: str
    format: str
    with_explanation: Optional[bool] = True
    telegram_id: Optional[str] = None

@app.get("/")
def root():
    return {"status": "MesinTugasUt API is running!"}

def ut_page(canvas, doc):
    canvas.saveState()
    w, h = A4
    logo_path = getattr(doc, "_logo_path", None)
    if logo_path and os.path.isfile(logo_path):
        try:
            canvas.drawImage(logo_path, MARGIN, h - 12*mm,
                           width=20*mm, height=10*mm,
                           preserveAspectRatio=True, mask="auto")
        except:
            pass
    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(BIRU_UT)
    canvas.drawRightString(w - MARGIN, h - 7*mm, "UNIVERSITAS TERBUKA")
    canvas.setStrokeColor(BIRU_UT)
    canvas.setLineWidth(1)
    canvas.line(MARGIN, h - 14*mm, w - MARGIN, h - 14*mm)
    canvas.setFillColor(colors.black)
    canvas.setFont("Helvetica", 7)
    canvas.drawRightString(w - MARGIN, 5*mm, "Halaman " + str(doc.page))
    canvas.restoreState()

def format_refs_untuk_pdf(refs):
    bmp = [r for r in refs if r.get("type") == "BMP"]
    jurnal = [r for r in refs if r.get("type") == "Jurnal/Buku"]
    video = [r for r in refs if r.get("type") == "Video"]
    return bmp, jurnal, video

def generate_pdf_tugas(req, jawaban, refs, chart_path):
    logo_path = download_logo()
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    out = tmp.name
    tmp.close()
    doc = SimpleDocTemplate(out, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=22*mm, bottomMargin=15*mm)
    doc._logo_path = logo_path
    judul_style = ParagraphStyle("judul", fontSize=12, fontName=PDF_FONT_BOLD,
        alignment=TA_CENTER, textColor=BIRU_UT, spaceAfter=6)
    isi_style = ParagraphStyle("isi", fontSize=10, fontName=PDF_FONT_REGULAR,
        textColor=colors.black, leading=17, spaceAfter=5)
    bold_style = ParagraphStyle("bold", fontSize=10, fontName=PDF_FONT_BOLD,
        textColor=colors.black, leading=16, spaceAfter=4)
    ref_style = ParagraphStyle("ref", fontSize=8, fontName=PDF_FONT_REGULAR,
        textColor=colors.HexColor("#444444"), leading=13, spaceAfter=3)
    ref_link_style = ParagraphStyle("ref_link", fontSize=8, fontName=PDF_FONT_REGULAR,
        textColor=colors.HexColor("#0563C1"), leading=13, spaceAfter=3)
    ref_type_style = ParagraphStyle("ref_type", fontSize=8, fontName=PDF_FONT_BOLD,
        textColor=BIRU_UT, leading=13, spaceAfter=2)
    story = []
    if logo_path:
        try:
            pil_img = PILImage.open(logo_path)
            w_px, h_px = pil_img.size
            ratio = h_px / w_px
            logo_w = 45*mm
            logo_h = logo_w * ratio
            img = Image(logo_path, width=logo_w, height=logo_h)
            border_tbl = Table([[img]], colWidths=[logo_w + 10*mm])
            border_tbl.setStyle(TableStyle([
                ("BOX", (0,0), (-1,-1), 1.5, BIRU_UT),
                ("ALIGN", (0,0), (-1,-1), "CENTER"),
                ("TOPPADDING", (0,0), (-1,-1), 8),
                ("BOTTOMPADDING", (0,0), (-1,-1), 8),
            ]))
            wrapper = Table([[border_tbl]], colWidths=[PAGE_W - 2*MARGIN])
            wrapper.setStyle(TableStyle([("ALIGN", (0,0), (-1,-1), "CENTER")]))
            story.append(wrapper)
            story.append(Spacer(1, 5*mm))
        except:
            pass
    story.append(Paragraph("TUGAS TUTORIAL ONLINE " + str(req.nomor_tugas), judul_style))
    story.append(Spacer(1, 5*mm))
    identitas = [
        ["NAMA", ": " + req.nama],
        ["NIM", ": " + req.nim],
        ["PROGRAM STUDI", ": " + req.prodi],
        ["FAKULTAS", ": " + req.fakultas],
        ["UPBJJ/UT DAERAH", ": " + req.upbjj],
        ["NAMA/KODE MATA KULIAH", ": " + req.nama_matkul + " (" + req.kode_matkul + ")"],
        ["KODE KELAS", ": " + req.kode_kelas],
    ]
    id_tbl = Table(identitas, colWidths=[65*mm, PAGE_W - 2*MARGIN - 65*mm])
    id_tbl.setStyle(TableStyle([
        ("FONTNAME", (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME", (1,0), (1,-1), "Helvetica"),
        ("FONTSIZE", (0,0), (-1,-1), 10),
        ("LEADING", (0,0), (-1,-1), 18),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ]))
    story.append(id_tbl)
    story.append(Spacer(1, 5*mm))
    story.append(HRFlowable(width="100%", thickness=1.5, color=BIRU_UT))
    story.append(Spacer(1, 5*mm))
    story.append(Paragraph("SOAL DAN JAWABAN TUGAS", bold_style))
    story.append(Spacer(1, 3*mm))
    story.append(Paragraph("Jawaban:", bold_style))

    # Render jawaban berdasarkan blok Markdown
    from reportlab.platypus import KeepTogether

    heading_styles = {
        1: ParagraphStyle(
            "md_h1", parent=bold_style,
            fontSize=14, leading=19,
            textColor=BIRU_UT,
            spaceBefore=8, spaceAfter=6, keepWithNext=1
        ),
        2: ParagraphStyle(
            "md_h2", parent=bold_style,
            fontSize=12, leading=17,
            textColor=BIRU_UT,
            spaceBefore=7, spaceAfter=5, keepWithNext=1
        ),
        3: ParagraphStyle(
            "md_h3", parent=bold_style,
            fontSize=11, leading=16,
            spaceBefore=5, spaceAfter=4, keepWithNext=1
        ),
    }

    blocks = parse_markdown(jawaban)

    for block in blocks:
        kind = block["type"]

        if kind == "heading":
            level = min(max(block.get("level", 1), 1), 3)
            style = heading_styles[level]
            story.append(
                Paragraph(
                    markdown_to_reportlab(block["text"]),
                    style
                )
            )

        elif kind == "paragraph":
            text = markdown_to_reportlab(block["text"])
            if text:
                story.append(Paragraph(text, isi_style))

        elif kind == "quote":
            quote_style = ParagraphStyle(
                "md_quote",
                parent=isi_style,
                leftIndent=12,
                borderColor=colors.HexColor("#AAB8CC"),
                borderWidth=1,
                borderPadding=5,
                textColor=colors.HexColor("#444444")
            )
            story.append(
                Paragraph(
                    markdown_to_reportlab(block["text"]),
                    quote_style
                )
            )

        elif kind == "list":
            items = block["items"]
            i = 0

            while i < len(items):
                item = str(items[i]).strip()
                group = [item]
                i += 1

                # Jika bullet berupa judul tebal saja,
                # satukan dengan bullet penjelasan berikutnya.
                is_bold_heading = bool(
                    re.fullmatch(r"\*\*[^*]+\*\*", item)
                )

                if is_bold_heading and i < len(items):
                    group.append(str(items[i]).strip())
                    i += 1

                flowables = []

                for grouped_item in group:
                    flowables.append(
                        Paragraph(
                            "&#8226;&nbsp; "
                            + markdown_to_reportlab(grouped_item),
                            isi_style
                        )
                    )

                if len(flowables) > 1:
                    story.append(KeepTogether(flowables))
                else:
                    story.append(flowables[0])

        elif kind == "table":
            rows = block["rows"]
            if not rows:
                continue

            col_count = max(len(row) for row in rows)

            # Pastikan semua baris memiliki jumlah kolom yang sama
            normalized_rows = [
                list(row) + [""] * (col_count - len(row))
                for row in rows
            ]

            available_width = PAGE_W - 2 * MARGIN

            # Lebar kolom mengikuti panjang teks, dengan batas
            # agar satu kolom tidak mengambil seluruh halaman.
            weights = []
            for col in range(col_count):
                max_length = max(
                    len(str(row[col]))
                    for row in normalized_rows
                )
                weights.append(max(8, min(max_length, 36)))

            total_weight = sum(weights) or col_count
            col_widths = [
                available_width * weight / total_weight
                for weight in weights
            ]

            header_style = ParagraphStyle(
                "pdf_table_header",
                parent=ref_style,
                fontName=PDF_FONT_BOLD,
                fontSize=9,
                leading=12,
                alignment=1,
                textColor=colors.white,
                wordWrap="CJK"
            )

            body_style = ParagraphStyle(
                "pdf_table_body",
                parent=ref_style,
                fontSize=9,
                leading=12,
                alignment=0,
                wordWrap="CJK"
            )

            data = []

            for row_index, row in enumerate(normalized_rows):
                formatted_row = []

                for value in row:
                    safe_text = markdown_to_reportlab(str(value))

                    style = header_style if row_index == 0 else body_style

                    formatted_row.append(
                        Paragraph(safe_text or " ", style)
                    )

                data.append(formatted_row)

            table = Table(
                data,
                colWidths=col_widths,
                repeatRows=1,
                hAlign="LEFT",
                splitByRow=1
            )

            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), BIRU_UT),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B7C3D0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))

            story.append(table)
            story.append(Spacer(1, 4 * mm))

        elif kind == "code":
            code_style = ParagraphStyle(
                "md_code",
                parent=ref_style,
                fontName=PDF_FONT_MONO,
                backColor=colors.HexColor("#F2F4F7"),
                borderPadding=5
            )
            code_text = markdown_to_reportlab(
                block["text"]
            ).replace("<br/>", "<br/>")
            story.append(Paragraph(code_text, code_style))

        elif kind == "hr":
            story.append(
                HRFlowable(
                    width="100%",
                    thickness=0.5,
                    color=colors.HexColor("#CCCCCC"),
                    spaceBefore=4,
                    spaceAfter=4
                )
            )

    if chart_path and os.path.exists(chart_path):
        story.append(Spacer(1, 5*mm))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CCCCCC")))
        story.append(Spacer(1, 3*mm))
        story.append(Image(chart_path, width=130*mm, height=130*mm, hAlign="CENTER"))
    if refs:
        story.append(Spacer(1, 5*mm))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CCCCCC")))
        story.append(Spacer(1, 3*mm))
        story.append(Paragraph("Daftar Referensi:", bold_style))
        bmp, jurnal, video = format_refs_untuk_pdf(refs)
        counter = 1
        if bmp:
            story.append(Paragraph("Buku Materi Pokok (BMP):", ref_type_style))
            for ref in bmp:
                story.append(Paragraph(str(counter) + ". " + ref["title"], ref_style))
                story.append(Paragraph('<link href="' + ref["link"] + '">' + ref["link"] + '</link>', ref_link_style))
                counter += 1
        if jurnal:
            story.append(Paragraph("Jurnal & Referensi Akademik:", ref_type_style))
            for ref in jurnal:
                story.append(Paragraph(str(counter) + ". " + ref["title"], ref_style))
                story.append(Paragraph('<link href="' + ref["link"] + '">' + ref["link"] + '</link>', ref_link_style))
                counter += 1
        if video:
            story.append(Paragraph("Video Referensi:", ref_type_style))
            for ref in video:
                story.append(Paragraph(str(counter) + ". " + ref["title"], ref_style))
                story.append(Paragraph('<link href="' + ref["link"] + '">' + ref["link"] + '</link>', ref_link_style))
                counter += 1

    # AUTO_KEEP_COMPONENT_SECTION
    # Satukan judul dan tiga komponen utama saja.

    def _flowable_text(flowable):
        if isinstance(flowable, KeepTogether):
            return " ".join(
                _flowable_text(item)
                for item in getattr(flowable, "_content", [])
            )

        if hasattr(flowable, "getPlainText"):
            return flowable.getPlainText()

        return ""

    section_start = None
    data_index = None

    for index, flowable in enumerate(story):
        text = _flowable_text(flowable)

        if section_start is None and (
            "Tiga Komponen Utama Sistem Informasi" in text
        ):
            section_start = index

        if section_start is not None and (
            "Data (Informasi)" in text
        ):
            data_index = index
            break

    if section_start is not None and data_index is not None:
        section_items = story[section_start:data_index + 1]

        if section_items:
            story[section_start:data_index + 1] = [
                KeepTogether(section_items)
            ]

    try:
        doc.build(story, onFirstPage=ut_page, onLaterPages=ut_page)
    finally:
        try:
            if logo_path and os.path.isfile(logo_path):
                os.remove(logo_path)
        except OSError:
            pass
    return out


def generate_docx_tugas(req, jawaban, refs, chart_path):
    tmp = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".docx"
    )
    out = tmp.name
    tmp.close()

    doc = Document()

    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(3)
        section.right_margin = Cm(2.5)

    # Logo
    logo_path = download_logo()
    if logo_path:
        try:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(
                logo_path,
                width=Cm(4)
            )
        except Exception:
            pass

    # Judul dokumen
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run(
        "TUGAS TUTORIAL ONLINE " + str(req.nomor_tugas)
    )
    run.bold = True
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor(0, 48, 135)

    doc.add_paragraph()

    # Identitas mahasiswa
    identity = [
        ("NAMA", req.nama),
        ("NIM", req.nim),
        ("PROGRAM STUDI", req.prodi),
        ("FAKULTAS", req.fakultas),
        ("UPBJJ/UT DAERAH", req.upbjj),
        (
            "NAMA/KODE MATA KULIAH",
            str(req.nama_matkul) + " (" + str(req.kode_matkul) + ")"
        ),
        ("KODE KELAS", req.kode_kelas),
    ]

    identity_table = doc.add_table(
        rows=0,
        cols=2
    )
    identity_table.style = "Table Grid"

    for label, value in identity:
        cells = identity_table.add_row().cells
        cells[0].text = label
        cells[1].text = str(value)

        for run in cells[0].paragraphs[0].runs:
            run.bold = True

    doc.add_paragraph()

    heading = doc.add_paragraph()
    heading.add_run("SOAL DAN JAWABAN TUGAS").bold = True

    answer_heading = doc.add_paragraph()
    answer_heading.add_run("Jawaban:").bold = True

    # Inline Markdown sederhana: bold, italic, dan code
    import re

    def add_inline_runs(paragraph, text):
        pattern = re.compile(
            r"(\*\*.+?\*\*|(?<!\*)\*[^*]+?\*(?!\*)|`[^`]+`)"
        )

        pos = 0

        for match in pattern.finditer(text):
            if match.start() > pos:
                paragraph.add_run(text[pos:match.start()])

            token = match.group(0)

            if token.startswith("**"):
                run = paragraph.add_run(token[2:-2])
                run.bold = True

            elif token.startswith("*"):
                run = paragraph.add_run(token[1:-1])
                run.italic = True

            elif token.startswith("`"):
                run = paragraph.add_run(token[1:-1])
                run.font.name = "Courier New"
                run.font.size = Pt(10)

            pos = match.end()

        if pos < len(text):
            paragraph.add_run(text[pos:])

    # Render blok Markdown
    blocks = parse_markdown(jawaban)

    for block in blocks:
        kind = block["type"]

        if kind == "heading":
            level = min(max(block.get("level", 1), 1), 6)
            p = doc.add_paragraph(
                style="Heading " + str(level)
            )
            add_inline_runs(p, block["text"])

        elif kind == "paragraph":
            p = doc.add_paragraph()
            add_inline_runs(p, block["text"])

        elif kind == "quote":
            p = doc.add_paragraph(
                style="Quote"
            )
            add_inline_runs(p, block["text"])

        elif kind == "list":
            for item in block["items"]:
                p = doc.add_paragraph(
                    style="List Bullet"
                )
                add_inline_runs(p, item)

        elif kind == "table":
            rows = block.get("rows", [])
            if not rows:
                continue

            col_count = max(len(row) for row in rows)
            normalized_rows = [
                list(row) + [""] * (col_count - len(row))
                for row in rows
            ]

            table = doc.add_table(rows=0, cols=col_count)
            table.style = "Table Grid"
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            table.autofit = True

            for row_index, row in enumerate(normalized_rows):
                cells = table.add_row().cells

                for col_index, value in enumerate(row):
                    cell = cells[col_index]
                    cell.text = ""
                    cell.vertical_alignment = (
                        WD_CELL_VERTICAL_ALIGNMENT.CENTER
                        if row_index == 0
                        else WD_CELL_VERTICAL_ALIGNMENT.TOP
                    )

                    paragraph = cell.paragraphs[0]
                    add_inline_runs(paragraph, str(value))

                    if row_index == 0:
                        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

                        # Warna latar header tabel
                        tc_pr = cell._tc.get_or_add_tcPr()
                        shading = OxmlElement("w:shd")
                        shading.set(qn("w:fill"), "003087")
                        shading.set(qn("w:val"), "clear")
                        tc_pr.append(shading)

                        # Font header putih, tebal, ukuran 9
                        for run in paragraph.runs:
                            run.bold = True
                            run.font.color.rgb = RGBColor(255, 255, 255)
                            run.font.size = Pt(9)
                    else:
                        for run in paragraph.runs:
                            run.font.size = Pt(9)

            # Tandai baris pertama sebagai header berulang
            header_row = table.rows[0]
            tr_pr = header_row._tr.get_or_add_trPr()
            header_tag = OxmlElement("w:tblHeader")
            header_tag.set(qn("w:val"), "true")
            tr_pr.append(header_tag)

        elif kind == "code":
            p = doc.add_paragraph()
            run = p.add_run(block["text"])
            run.font.name = "Courier New"
            run.font.size = Pt(9)

        elif kind == "hr":
            p = doc.add_paragraph()
            p.add_run("_" * 50)

    # Grafik
    if chart_path and os.path.exists(chart_path):
        doc.add_paragraph()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(
            chart_path,
            width=Cm(13)
        )

    # Referensi
    if refs:
        doc.add_paragraph()

        p = doc.add_paragraph()
        p.add_run("DAFTAR REFERENSI").bold = True

        categories = [
            ("BMP", "Buku Materi Pokok (BMP)"),
            ("Jurnal/Buku", "Jurnal & Referensi Akademik"),
            ("Video", "Video Referensi"),
        ]

        counter = 1

        for ref_type, label in categories:
            selected = [
                ref for ref in refs
                if ref.get("type") == ref_type
            ]

            if not selected:
                continue

            p = doc.add_paragraph()
            p.add_run(label).bold = True

            for ref in selected:
                p = doc.add_paragraph()
                p.add_run(
                    str(counter) + ". "
                    + str(ref.get("title", "Referensi"))
                )

                link = str(ref.get("link", ""))
                if link:
                    p = doc.add_paragraph()
                    p.paragraph_format.left_indent = Cm(0.7)
                    p.add_run(link)

                counter += 1

    doc.save(out)
    try:
        if logo_path and os.path.isfile(logo_path):
            os.remove(logo_path)
    except OSError:
        pass
    return out

def generate_txt_tugas(req, jawaban, refs):
    tmp = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".txt",
        mode="w",
        encoding="utf-8"
    )

    garis = "=" * 60

    lines = [
        "TUGAS TUTORIAL ONLINE " + str(req.nomor_tugas),
        garis,
        "IDENTITAS MAHASISWA",
        "NAMA                  : " + str(req.nama),
        "NIM                   : " + str(req.nim),
        "PROGRAM STUDI         : " + str(req.prodi),
        "FAKULTAS              : " + str(req.fakultas),
        "UPBJJ/UT DAERAH       : " + str(req.upbjj),
        "NAMA/KODE MATA KULIAH : " + str(req.nama_matkul)
        + " (" + str(req.kode_matkul) + ")",
        "KODE KELAS            : " + str(req.kode_kelas),
        garis,
        "",
        "JAWABAN:",
        "",
        markdown_to_plain(jawaban),
    ]

    if refs:
        lines += ["", garis, "DAFTAR REFERENSI", garis]

        for i, ref in enumerate(refs, start=1):
            lines.append(
                f"{i}. [{ref.get('type', '')}] "
                + str(ref.get("title", "Referensi"))
            )
            lines.append("   " + str(ref.get("link", "")))

    tmp.write("\n".join(lines))
    tmp.close()
    return tmp.name


def generate_csv_tugas(req, jawaban, refs):
    tmp = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".csv",
        mode="w",
        encoding="utf-8-sig",
        newline=""
    )

    writer = csv.writer(tmp)

    writer.writerow([
        "TUGAS TUTORIAL ONLINE",
        str(req.nomor_tugas)
    ])

    writer.writerow([])
    writer.writerow(["IDENTITAS MAHASISWA"])
    writer.writerow(["Nama", req.nama])
    writer.writerow(["NIM", req.nim])
    writer.writerow(["Program Studi", req.prodi])
    writer.writerow(["Fakultas", req.fakultas])
    writer.writerow(["UPBJJ/UT Daerah", req.upbjj])
    writer.writerow([
        "Nama/Kode Mata Kuliah",
        str(req.nama_matkul) + " (" + str(req.kode_matkul) + ")"
    ])
    writer.writerow(["Kode Kelas", req.kode_kelas])

    writer.writerow([])
    writer.writerow(["JAWABAN"])
    writer.writerow(["Jenis Blok", "Isi", "Kolom Tabel"])

    blocks = parse_markdown(jawaban)

    for block in blocks:
        kind = block["type"]

        if kind == "heading":
            writer.writerow([
                "Heading " + str(block.get("level", 1)),
                block["text"],
                ""
            ])

        elif kind == "paragraph":
            writer.writerow(["Paragraf", block["text"], ""])

        elif kind == "quote":
            writer.writerow(["Kutipan", block["text"], ""])

        elif kind == "list":
            for item in block["items"]:
                writer.writerow(["Daftar", item, ""])

        elif kind == "table":
            for row_index, row in enumerate(block["rows"]):
                writer.writerow([
                    "Tabel baris " + str(row_index + 1),
                    "",
                    *row
                ])

        elif kind == "code":
            writer.writerow([
                "Kode " + str(block.get("language", "")),
                block["text"],
                ""
            ])

        elif kind == "hr":
            writer.writerow(["Pemisah", "-" * 20, ""])

    if refs:
        writer.writerow([])
        writer.writerow(["DAFTAR REFERENSI"])
        writer.writerow(["No", "Tipe", "Judul", "Link"])

        for i, ref in enumerate(refs, start=1):
            writer.writerow([
                i,
                ref.get("type", ""),
                ref.get("title", ""),
                ref.get("link", "")
            ])

    tmp.close()
    return tmp.name


def generate_excel_tugas(req, jawaban, refs):
    tmp = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".xlsx"
    )
    out = tmp.name
    tmp.close()

    wb = openpyxl.Workbook()

    biru = "003087"
    putih = "FFFFFF"
    biru_muda = "D6E4F7"
    abu = "F2F4F7"

    header_font = Font(
        name="Calibri",
        bold=True,
        color=putih,
        size=12
    )
    section_font = Font(
        name="Calibri",
        bold=True,
        color=biru,
        size=11
    )
    normal_font = Font(
        name="Calibri",
        size=11
    )
    border = Border(
        left=Side(style="thin", color="D0D7E2"),
        right=Side(style="thin", color="D0D7E2"),
        top=Side(style="thin", color="D0D7E2"),
        bottom=Side(style="thin", color="D0D7E2")
    )

    # Sheet 1: Identitas mahasiswa
    ws = wb.active
    ws.title = "Identitas"

    ws.merge_cells("A1:B1")
    ws["A1"] = "TUGAS TUTORIAL ONLINE " + str(req.nomor_tugas)
    ws["A1"].font = header_font
    ws["A1"].fill = PatternFill(
        "solid",
        fgColor=biru
    )
    ws["A1"].alignment = Alignment(
        horizontal="center",
        vertical="center"
    )
    ws.row_dimensions[1].height = 30

    ws.append(["IDENTITAS MAHASISWA", ""])
    ws.merge_cells("A2:B2")
    ws["A2"].font = section_font
    ws["A2"].fill = PatternFill(
        "solid",
        fgColor=biru_muda
    )

    identitas = [
        ("Nama", req.nama),
        ("NIM", req.nim),
        ("Program Studi", req.prodi),
        ("Fakultas", req.fakultas),
        ("UPBJJ/UT Daerah", req.upbjj),
        (
            "Nama/Kode Mata Kuliah",
            str(req.nama_matkul) + " (" + str(req.kode_matkul) + ")"
        ),
        ("Kode Kelas", req.kode_kelas),
    ]

    for label, value in identitas:
        ws.append([label, value])

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.border = border
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )
            if cell.column == 1:
                cell.font = section_font
            else:
                cell.font = normal_font

    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 65
    ws.freeze_panes = "A3"

    # Sheet 2: Jawaban terstruktur
    answer_ws = wb.create_sheet("Jawaban")
    blocks = parse_markdown(jawaban)

    max_table_cols = max(
        (
            max((len(row) for row in block.get("rows", [])), default=0)
            for block in blocks
            if block.get("type") == "table"
        ),
        default=6
    )

    max_table_cols = max(max_table_cols, 6)

    answer_headers = ["Jenis Blok", "Isi"] + [
        "Kolom Tabel " + str(i)
        for i in range(1, max_table_cols + 1)
    ]
    answer_ws.append(answer_headers)

    for block in blocks:
        kind = block["type"]

        if kind == "heading":
            answer_ws.append([
                "Heading " + str(block.get("level", 1)),
                block["text"]
            ])

        elif kind == "paragraph":
            answer_ws.append([
                "Paragraf",
                block["text"]
            ])

        elif kind == "quote":
            answer_ws.append([
                "Kutipan",
                block["text"]
            ])

        elif kind == "list":
            for item in block["items"]:
                answer_ws.append([
                    "Daftar",
                    item
                ])

        elif kind == "table":
            for row_index, row in enumerate(block["rows"], start=1):
                normalized_row = list(row) + [
                    ""
                ] * (max_table_cols - len(row))

                answer_ws.append([
                    "Tabel baris " + str(row_index),
                    "",
                    *normalized_row
                ])

        elif kind == "code":
            answer_ws.append([
                "Kode " + str(block.get("language", "")),
                block["text"]
            ])

        elif kind == "hr":
            answer_ws.append([
                "Pemisah",
                "-" * 20
            ])

    for cell in answer_ws[1]:
        cell.font = header_font
        cell.fill = PatternFill(
            "solid",
            fgColor=biru
        )
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

    for row in answer_ws.iter_rows(min_row=2):
        for cell in row:
            cell.font = normal_font
            cell.border = border
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )

        if row[0].value and str(row[0].value).startswith("Heading"):
            for cell in row:
                cell.font = section_font
                cell.fill = PatternFill(
                    "solid",
                    fgColor=biru_muda
                )

    answer_ws.column_dimensions["A"].width = 22
    answer_ws.column_dimensions["B"].width = 75

    for column in range(3, 3 + max_table_cols):
        answer_ws.column_dimensions[
            openpyxl.utils.get_column_letter(column)
        ].width = 25

    answer_ws.freeze_panes = "A2"
    answer_ws.auto_filter.ref = answer_ws.dimensions

    # Sheet 3: Referensi
    ref_ws = wb.create_sheet("Referensi")

    ref_ws.append(["No", "Tipe", "Judul", "Link"])

    for i, ref in enumerate(refs or [], start=1):
        ref_ws.append([
            i,
            ref.get("type", ""),
            ref.get("title", ""),
            ref.get("link", "")
        ])

    for cell in ref_ws[1]:
        cell.font = header_font
        cell.fill = PatternFill(
            "solid",
            fgColor=biru
        )
        cell.alignment = Alignment(
            horizontal="center",
            wrap_text=True
        )

    for row in ref_ws.iter_rows(min_row=2):
        for cell in row:
            cell.border = border
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )

        link_cell = row[3]
        if link_cell.value:
            link_cell.hyperlink = str(link_cell.value)
            link_cell.font = Font(
                name="Calibri",
                color="0563C1",
                underline="single",
                size=10
            )

    ref_ws.column_dimensions["A"].width = 8
    ref_ws.column_dimensions["B"].width = 22
    ref_ws.column_dimensions["C"].width = 55
    ref_ws.column_dimensions["D"].width = 65
    ref_ws.freeze_panes = "A2"
    ref_ws.auto_filter.ref = ref_ws.dimensions

    wb.save(out)
    return out

def generate_png_tugas(req, jawaban, refs, chart_path):
    W = 1240
    MARGIN = 60
    CONTENT_W = W - (MARGIN * 2)

    # Cari font yang tersedia di server atau Termux
    font_paths = [
        (
            "/usr/share/fonts/truetype/dejavu/"
            "DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/"
            "DejaVuSans-Bold.ttf"
        ),
        (
            "/usr/share/fonts/truetype/noto/"
            "NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/noto/"
            "NotoSans-Bold.ttf"
        ),
        (
            "/system/fonts/Roboto-Regular.ttf",
            "/system/fonts/Roboto-Bold.ttf"
        ),
    ]

    # Font fallback selalu tersedia sebelum mencoba font sistem.
    font_reg = ImageFont.load_default()
    font_bold = ImageFont.load_default()
    font_small = ImageFont.load_default()
    font_title = ImageFont.load_default()

    for regular_path, bold_path in font_paths:
        try:
            font_reg = ImageFont.truetype(regular_path, 24)
            font_bold = ImageFont.truetype(bold_path, 28)
            font_small = ImageFont.truetype(regular_path, 23)
            font_title = ImageFont.truetype(bold_path, 36)
            break
        except Exception:
            continue

    if font_reg is None:
        font_reg = ImageFont.load_default()
        font_bold = ImageFont.load_default()
        font_small = ImageFont.load_default()
        font_title = ImageFont.load_default()

    measure_img = PILImage.new("RGB", (1, 1), "white")
    measure = ImageDraw.Draw(measure_img)

    layout = []
    y = 90

    def text_width(text, font):
        try:
            return font.getlength(str(text))
        except Exception:
            box = measure.textbbox((0, 0), str(text), font=font)
            return box[2] - box[0]

    def wrap_text(text, font, max_width):
        text = str(text).replace("\t", "    ")
        text = text.replace("\r", "")
        paragraphs = text.split("\n")
        result = []

        for paragraph in paragraphs:
            if not paragraph.strip():
                result.append("")
                continue

            words = paragraph.split()
            line = ""

            for word in words:
                candidate = word if not line else line + " " + word

                if text_width(candidate, font) <= max_width:
                    line = candidate
                    continue

                if line:
                    result.append(line)
                    line = ""

                # Pecah kata sangat panjang agar tidak keluar kanvas
                if text_width(word, font) > max_width:
                    part = ""
                    for char in word:
                        candidate = part + char
                        if text_width(candidate, font) > max_width and part:
                            result.append(part)
                            part = char
                        else:
                            part = candidate
                    line = part
                else:
                    line = word

            if line:
                result.append(line)

        return result or [""]

    def add_text(text, font=None, color="#1A1A1A",
                 x=MARGIN, max_width=CONTENT_W,
                 spacing=34, gap_after=12):
        nonlocal y

        font = font or font_reg
        lines = wrap_text(text, font, max_width)
        height = max(spacing * len(lines), spacing)

        layout.append((
            "text",
            {
                "lines": lines,
                "font": font,
                "color": color,
                "x": x,
                "spacing": spacing,
            },
            y,
            height
        ))
        y += height + gap_after

    def add_section(text):
        nonlocal y
        layout.append(("section", str(text), y, 48))
        y += 58

    def add_table(rows):
        nonlocal y

        if not rows:
            return

        col_count = max(len(row) for row in rows)
        col_count = max(1, col_count)
        col_width = CONTENT_W / col_count

        normalized = [
            list(row) + [""] * (col_count - len(row))
            for row in rows
        ]

        prepared_rows = []

        for row_index, row in enumerate(normalized):
            cell_font = font_small
            padding = 12
            cell_text_width = max(40, col_width - padding * 2)

            cell_lines = [
                wrap_text(value, cell_font, cell_text_width)
                for value in row
            ]

            max_lines = max(
                (len(lines) for lines in cell_lines),
                default=1
            )
            row_height = max(48, max_lines * 26 + padding * 2)

            prepared_rows.append({
                "lines": cell_lines,
                "height": row_height,
                "header": row_index == 0,
            })

        table_height = sum(row["height"] for row in prepared_rows)

        layout.append((
            "table",
            {
                "rows": prepared_rows,
                "col_count": col_count,
                "col_width": col_width,
            },
            y,
            table_height
        ))

        y += table_height + 24

    # Header dan identitas
    add_text(
        "TUGAS TUTORIAL ONLINE "
        + str(req.nomor_tugas),
        font_title,
        "#003087",
        x=MARGIN,
        max_width=CONTENT_W,
        spacing=48,
        gap_after=18
    )

    add_section("IDENTITAS MAHASISWA")

    identity = [
        ("NAMA", req.nama),
        ("NIM", req.nim),
        ("PROGRAM STUDI", req.prodi),
        ("FAKULTAS", req.fakultas),
        ("UPBJJ/UT DAERAH", req.upbjj),
        (
            "NAMA/KODE MATA KULIAH",
            str(req.nama_matkul) + " (" + str(req.kode_matkul) + ")"
        ),
        ("KODE KELAS", req.kode_kelas),
    ]

    for label, value in identity:
        add_text(
            str(label) + " : " + str(value),
            font_reg,
            "#1A1A1A",
            spacing=32,
            gap_after=4
        )

    y += 14
    add_section("JAWABAN")

    # Bersihkan markup inline yang umum
    def clean_inline(value):
        value = str(value)
        value = re.sub(r"\*\*(.+?)\*\*", r"\1", value)
        value = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", value)
        value = re.sub(r"`([^`]+)`", r"\1", value)
        return value

    blocks = parse_markdown(jawaban)

    for block in blocks:
        kind = block.get("type", "")

        if kind == "heading":
            level = int(block.get("level", 1))
            heading_font = font_bold if level <= 3 else font_reg
            add_text(
                clean_inline(block.get("text", "")),
                heading_font,
                "#003087",
                spacing=40 if level <= 2 else 34,
                gap_after=12
            )

        elif kind == "paragraph":
            add_text(
                clean_inline(block.get("text", "")),
                font_reg,
                spacing=34,
                gap_after=14
            )

        elif kind == "quote":
            add_text(
                "> " + clean_inline(block.get("text", "")),
                font_reg,
                "#555555",
                x=MARGIN + 20,
                max_width=CONTENT_W - 20,
                spacing=34,
                gap_after=14
            )

        elif kind == "list":
            for item in block.get("items", []):
                add_text(
                    "• " + clean_inline(item),
                    font_reg,
                    x=MARGIN + 12,
                    max_width=CONTENT_W - 12,
                    spacing=34,
                    gap_after=4
                )
            y += 8

        elif kind == "table":
            add_table(block.get("rows", []))

        elif kind == "code":
            add_text(
                block.get("text", ""),
                font_small,
                "#333333",
                x=MARGIN + 12,
                max_width=CONTENT_W - 24,
                spacing=28,
                gap_after=14
            )

        elif kind == "hr":
            layout.append(("hr", None, y, 24))
            y += 34


    # Referensi
    if refs:
        y += 10
        add_section("DAFTAR REFERENSI")

        for index, ref in enumerate(refs, start=1):
            title = str(ref.get("title", "Referensi"))
            ref_type = str(ref.get("type", ""))
            link = str(ref.get("link", ""))

            add_text(
                str(index) + ". [" + ref_type + "] " + title,
                font_reg,
                spacing=32,
                gap_after=4
            )

            if link:
                add_text(
                    link,
                    font_small,
                    "#0563C1",
                    x=MARGIN + 20,
                    max_width=CONTENT_W - 20,
                    spacing=28,
                    gap_after=10
                )

    # Grafik
    chart_image = None

    if chart_path and os.path.exists(chart_path):
        try:
            chart_image = PILImage.open(chart_path).convert("RGB")
            chart_w = min(900, CONTENT_W)
            ratio = chart_image.height / chart_image.width
            chart_h = int(chart_w * ratio)

            chart_image.thumbnail((chart_w, 12000))
            chart_w, chart_h = chart_image.size

            layout.append((
                "image",
                chart_image,
                y,
                chart_h
            ))
            y += chart_h + 24
        except Exception:
            chart_image = None

    # PNG multi-page: ukuran halaman tetap dan layout dibagi dahulu.
    PAGE_H = 1754
    PAGE_TOP = 90
    PAGE_BOTTOM = PAGE_H - 85

    pages = [[]]
    page_index = 0
    cursor = PAGE_TOP
    last_original_end = PAGE_TOP

    def new_page():
        nonlocal page_index, cursor
        pages.append([])
        page_index += 1
        cursor = PAGE_TOP

    def put_item(kind, data, height):
        pages[page_index].append((kind, data, cursor, height))

    for kind, data, original_y, original_height in layout:
        # Pertahankan jarak antarelemen, tetapi jangan membawa koordinat
        # halaman lama ke halaman baru.
        gap = max(0, min(24, original_y - last_original_end))
        cursor += gap
        last_original_end = original_y + original_height

        if kind == "text":
            lines = list(data.get("lines", []))
            spacing = max(1, int(data.get("spacing", 34)))
            line_index = 0

            while line_index < len(lines):
                if cursor + spacing > PAGE_BOTTOM:
                    new_page()

                available_lines = max(
                    1,
                    (PAGE_BOTTOM - cursor) // spacing
                )
                chunk = lines[line_index:line_index + available_lines]

                chunk_data = dict(data)
                chunk_data["lines"] = chunk
                chunk_height = spacing * len(chunk)

                put_item("text", chunk_data, chunk_height)
                cursor += chunk_height
                line_index += len(chunk)

        elif kind == "section":
            if cursor + 48 > PAGE_BOTTOM:
                new_page()

            put_item("section", data, 48)
            cursor += 58

        elif kind == "hr":
            if cursor + 24 > PAGE_BOTTOM:
                new_page()

            put_item("hr", data, 24)
            cursor += 34

        elif kind == "table":
            rows = data.get("rows", [])
            if not rows:
                continue

            row_index = 0
            col_count = data["col_count"]
            col_width = data["col_width"]

            while row_index < len(rows):
                if cursor + rows[row_index]["height"] > PAGE_BOTTOM:
                    new_page()

                    # Ulangi header tabel pada halaman lanjutan.
                    if row_index > 0 and rows[0].get("header"):
                        header_row = rows[0]
                        header_height = header_row["height"]

                        put_item(
                            "table",
                            {
                                "rows": [header_row],
                                "col_count": col_count,
                                "col_width": col_width,
                            },
                            header_height
                        )
                        cursor += header_height + 4

                chunk_rows = []
                chunk_start = cursor
                chunk_height = 0

                while row_index < len(rows):
                    row_height = rows[row_index]["height"]

                    if (
                        cursor + row_height > PAGE_BOTTOM
                        and chunk_rows
                    ):
                        break

                    # Baris tunggal yang sangat tinggi tetap dimasukkan
                    # agar tidak hilang; halaman berikutnya akan menyusul.
                    chunk_rows.append(rows[row_index])
                    chunk_height += row_height
                    cursor += row_height
                    row_index += 1

                    if cursor >= PAGE_BOTTOM:
                        break

                if not chunk_rows:
                    continue

                pages[page_index].append((
                    "table",
                    {
                        "rows": chunk_rows,
                        "col_count": col_count,
                        "col_width": col_width,
                    },
                    chunk_start,
                    chunk_height,
                ))
                cursor += 18

        elif kind == "image":
            try:
                image_data = data.convert("RGB")
                image_data.thumbnail(
                    (900, PAGE_BOTTOM - PAGE_TOP - 40)
                )

                image_height = image_data.height

                if cursor + image_height > PAGE_BOTTOM:
                    new_page()

                put_item("image", image_data, image_height)
                cursor += image_height + 24

            except Exception:
                continue

    # Buang halaman kosong terakhir bila ada.
    pages = [page for page in pages if page]
    if not pages:
        pages = [[]]

    png_paths = []

    for page_number, page_layout in enumerate(pages, start=1):
        img = PILImage.new(
            "RGB",
            (W, PAGE_H),
            "white"
        )
        draw = ImageDraw.Draw(img)

        # Header.
        draw.rectangle([0, 0, W, 60], fill="#003087")
        draw.text(
            (MARGIN, 15),
            "UNIVERSITAS TERBUKA",
            font=font_bold,
            fill="white"
        )
        draw.text(
            (W - MARGIN - 250, 15),
            f"Halaman {page_number} dari {len(pages)}",
            font=font_small,
            fill="white"
        )

        # Isi halaman.
        for kind, data, y_pos, height in page_layout:
            if y_pos >= PAGE_BOTTOM:
                continue

            if kind == "text":
                line_y = y_pos
                for line in data["lines"]:
                    if line_y >= PAGE_BOTTOM:
                        break

                    draw.text(
                        (data["x"], line_y),
                        line,
                        font=data["font"],
                        fill=data["color"]
                    )
                    line_y += data["spacing"]

            elif kind == "section":
                draw.rectangle(
                    [MARGIN, y_pos, W - MARGIN, y_pos + 42],
                    fill="#D6E4F7"
                )
                draw.text(
                    (MARGIN + 12, y_pos + 6),
                    data,
                    font=font_bold,
                    fill="#003087"
                )

            elif kind == "hr":
                draw.line(
                    [MARGIN, y_pos + 10, W - MARGIN, y_pos + 10],
                    fill="#003087",
                    width=2
                )

            elif kind == "table":
                col_count = data["col_count"]
                col_width = data["col_width"]
                row_y = y_pos

                for row in data["rows"]:
                    row_h = row["height"]

                    for col_index, lines in enumerate(row["lines"]):
                        x1 = int(MARGIN + col_index * col_width)
                        x2 = int(MARGIN + (col_index + 1) * col_width)
                        y1 = int(row_y)
                        y2 = int(row_y + row_h)

                        fill = "#003087" if row["header"] else "white"
                        text_color = "white" if row["header"] else "#1A1A1A"

                        draw.rectangle(
                            [x1, y1, x2, y2],
                            fill=fill,
                            outline="#9AA7B5",
                            width=2
                        )

                        text_y = y1 + 10
                        for line in lines:
                            if text_y >= PAGE_BOTTOM:
                                break

                            draw.text(
                                (x1 + 8, text_y),
                                line,
                                font=font_small,
                                fill=text_color
                            )
                            text_y += 26

                    row_y += row_h

            elif kind == "image":
                try:
                    img.paste(
                        data,
                        ((W - data.width) // 2, y_pos)
                    )
                except Exception:
                    pass

        # Footer.
        draw.rectangle(
            [0, PAGE_H - 40, W, PAGE_H],
            fill="#003087"
        )
        draw.text(
            (MARGIN, PAGE_H - 30),
            "Universitas Terbuka • Tugas Tutorial Online",
            font=font_small,
            fill="white"
        )

        tmp = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".png"
        )
        tmp.close()
        img.save(tmp.name, "PNG", dpi=(150, 150))
        png_paths.append(tmp.name)

    # Satu halaman tetap PNG. Multi-page menjadi ZIP.
    if len(png_paths) == 1:
        return png_paths[0]

    zip_tmp = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".zip"
    )
    zip_tmp.close()

    with zipfile.ZipFile(
        zip_tmp.name,
        "w",
        compression=zipfile.ZIP_DEFLATED
    ) as archive:
        for page_number, png_path in enumerate(png_paths, start=1):
            archive.write(
                png_path,
                arcname=f"Tugas_{page_number:02d}.png"
            )

    for png_path in png_paths:
        try:
            os.unlink(png_path)
        except OSError:
            pass

    return zip_tmp.name



SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://ptvprecxvebtudmohwbj.supabase.co")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InB0dnByZWN4dmVidHVkbW9od2JqIiwicm9sZSI6ImFub24iLCJpYXQiOjE3Nzc1NjY5MDcsImV4cCI6MjA5MzE0MjkwN30.Ke4tdzihUz_p_H442V6V5bGHD7g9B2LL-LQMCkUODe8")
FREE_LIMIT = 3

def cek_kuota(authorization):
    """Server yang menentukan kuota: 3x gratis per akun, lalu Lifetime.
    Token login diverifikasi ke Supabase, hitungan dibaca dari tabel
    generate_usage (RLS per user), lalu dinaikkan sebelum generate."""
    token = ""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Login dulu untuk generate tugas.")
    headers = {"apikey": SUPABASE_ANON_KEY, "Authorization": "Bearer " + token}
    try:
        r = requests.get(SUPABASE_URL + "/auth/v1/user", headers=headers, timeout=10)
    except Exception:
        raise HTTPException(status_code=503, detail="Server login tidak terjangkau. Coba lagi.")
    if r.status_code != 200:
        raise HTTPException(status_code=401, detail="Sesi login berakhir. Silakan login kembali.")
    user_id = r.json().get("id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Sesi login tidak valid.")
    try:
        r = requests.get(
            SUPABASE_URL + "/rest/v1/generate_usage",
            headers=headers,
            params={"user_id": "eq." + user_id, "select": "usage_count,is_lifetime"},
            timeout=10,
        )
    except Exception:
        raise HTTPException(status_code=503, detail="Server kuota tidak terjangkau. Coba lagi.")
    if r.status_code != 200:
        raise HTTPException(status_code=503, detail="Sistem kuota belum aktif. Hubungi admin.")
    rows = r.json()
    count = rows[0]["usage_count"] if rows else 0
    lifetime = bool(rows and rows[0].get("is_lifetime"))
    if not lifetime and count >= FREE_LIMIT:
        raise HTTPException(
            status_code=402,
            detail="Kuota gratis habis. Aktifkan Lifetime Rp25.000 untuk lanjut generate.",
        )
    # Catat pemakaian sebelum generate agar tidak bisa balapan.
    try:
        requests.post(
            SUPABASE_URL + "/rest/v1/generate_usage",
            headers={**headers, "Content-Type": "application/json",
                     "Prefer": "resolution=merge-duplicates"},
            json={"user_id": user_id, "usage_count": count + 1},
            timeout=10,
        )
    except Exception:
        pass

@app.post("/generate/tugas")
def generate_tugas(req: TugasRequest, response: str = "file", authorization: str = Header(default="")):
    cek_kuota(authorization)
    # response=file (default): perilaku lama, langsung unduh file.
    # response=json: kembalikan teks jawaban + file base64 agar frontend
    # bisa menampilkan pratinjau dan menyimpan riwayat.
    response_mode = str(response or "file").strip().lower()
    if response_mode not in ("file", "json"):
        raise HTTPException(
            status_code=422,
            detail="Parameter response harus 'file' atau 'json'.",
        )
    # Validasi input sebelum pencarian referensi dan pemanggilan AI.
    fmt = str(req.format or "").strip().lower()

    supported_formats = {
        "pdf": (
            ".pdf",
            "application/pdf",
        ),
        "docx": (
            ".docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ),
        "txt": (
            ".txt",
            "text/plain; charset=utf-8",
        ),
        "csv": (
            ".csv",
            "text/csv; charset=utf-8",
        ),
        "excel": (
            ".xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ),
        "png": (
            ".png",
            "image/png",
        ),
    }

    if fmt not in supported_formats:
        raise HTTPException(
            status_code=422,
            detail="Format tidak didukung. Pilih PDF, DOCX, TXT, CSV, Excel, atau PNG.",
        )

    if not isinstance(req.soal, str) or not req.soal.strip():
        raise HTTPException(
            status_code=422,
            detail="Soal tidak boleh kosong.",
        )

    # Bersihkan NIM agar aman digunakan sebagai bagian nama file.
    nim_safe = re.sub(
        r"[^A-Za-z0-9_-]",
        "_",
        str(req.nim),
    ).strip("_")[:50]

    if not nim_safe:
        nim_safe = "tanpa-nim"

    extension, media_type = supported_formats[fmt]
    filename = (
        "Tugas_"
        + nim_safe
        + "_"
        + str(req.nomor_tugas)
        + extension
    )

    # Cari referensi dan buat jawaban.
    refs = cari_semua_referensi(
        req.soal,
        req.kode_matkul,
        req.nama_matkul,
    )

    jawaban, chart_path = tanya_groq(
        req.soal,
        req.nama_matkul,
        refs,
        req.with_explanation,
    )

    if isinstance(jawaban, str) and jawaban.startswith((
        "Gagal API:",
        "Gagal generate:",
        "Gagal:",
    )):
        raise HTTPException(
            status_code=502,
            detail=jawaban,
        )

    # Jalankan generator sesuai format yang sudah tervalidasi.
    if fmt == "pdf":
        path = generate_pdf_tugas(req, jawaban, refs, chart_path)
    elif fmt == "docx":
        path = generate_docx_tugas(req, jawaban, refs, chart_path)
    elif fmt == "txt":
        path = generate_txt_tugas(req, jawaban, refs)
    elif fmt == "csv":
        path = generate_csv_tugas(req, jawaban, refs)
    elif fmt == "excel":
        path = generate_excel_tugas(req, jawaban, refs)
    elif fmt == "png":
        path = generate_png_tugas(req, jawaban, refs, chart_path)

        if path.lower().endswith(".zip"):
            filename = os.path.splitext(filename)[0] + ".zip"
            media_type = "application/zip"

    # Pastikan generator menghasilkan file yang dapat dibaca.
    if not path or not os.path.isfile(path):
        raise HTTPException(
            status_code=500,
            detail="Generator gagal menghasilkan file tugas.",
        )

    if os.path.getsize(path) == 0:
        raise HTTPException(
            status_code=500,
            detail="File tugas berhasil dibuat tetapi isinya kosong.",
        )

    if req.telegram_id:
        kirim_telegram(
            req.telegram_id,
            jawaban,
            path,
            filename,
        )

    def cleanup_generated_files():
        # FileResponse mengirim file lebih dahulu; hapus setelah stream selesai.
        for generated_path in (path, chart_path):
            try:
                if generated_path and os.path.isfile(generated_path):
                    os.remove(generated_path)
            except OSError:
                pass

    if response_mode == "json":
        try:
            with open(path, "rb") as generated_file:
                file_base64 = base64.b64encode(generated_file.read()).decode("ascii")
        finally:
            cleanup_generated_files()
        return JSONResponse({
            "filename": filename,
            "content_type": media_type,
            "file_base64": file_base64,
            "jawaban": jawaban,
            "referensi": refs,
        })

    return FileResponse(
        path,
        media_type=media_type,
        filename=filename,
        background=BackgroundTask(cleanup_generated_files),
    )
