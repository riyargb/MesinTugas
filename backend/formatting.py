import re
import html


def parse_markdown(text):
    """Parse Markdown sederhana dengan deteksi tabel yang lebih aman."""
    lines = (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocks = []
    paragraph = []
    list_items = []
    code_lines = []
    in_code = False
    code_lang = ""

    def flush_paragraph():
        if paragraph:
            blocks.append({
                "type": "paragraph",
                "text": " ".join(x.strip() for x in paragraph).strip()
            })
            paragraph.clear()

    def flush_list():
        if list_items:
            blocks.append({
                "type": "list",
                "items": list_items.copy()
            })
            list_items.clear()

    def flush_all():
        flush_paragraph()
        flush_list()

    def split_table_row(line):
        line = line.strip()
        if line.startswith("|"):
            line = line[1:]
        if line.endswith("|") and not line.endswith("\\|"):
            line = line[:-1]

        cells = re.split(r"(?<!\\)\|", line)
        return [cell.strip().replace(r"\|", "|") for cell in cells]

    def is_table_separator(line):
        if "|" not in line:
            return False
        cells = split_table_row(line)
        return (
            len(cells) >= 2
            and all(re.fullmatch(r":?-{3,}:?", c.strip()) for c in cells)
        )

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Code block
        if stripped.startswith("```"):
            if not in_code:
                flush_all()
                in_code = True
                code_lang = stripped[3:].strip()
                code_lines.clear()
            else:
                blocks.append({
                    "type": "code",
                    "language": code_lang,
                    "text": "\n".join(code_lines)
                })
                in_code = False
                code_lang = ""
                code_lines.clear()
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        if not stripped:
            flush_all()
            i += 1
            continue

        # Table hanya dimulai jika baris berikutnya adalah separator Markdown
        if "|" in stripped and i + 1 < len(lines):
            if is_table_separator(lines[i + 1].strip()):
                flush_all()

                header = split_table_row(stripped)
                separator = split_table_row(lines[i + 1].strip())
                col_count = max(len(header), len(separator))

                rows = [header]
                i += 2

                while i < len(lines):
                    current = lines[i].strip()
                    if not current or "|" not in current:
                        break

                    row = split_table_row(current)
                    if is_table_separator(current):
                        i += 1
                        continue

                    rows.append(row)
                    i += 1

                # Samakan jumlah kolom di setiap baris
                rows = [
                    row + [""] * (col_count - len(row))
                    for row in rows
                ]

                blocks.append({
                    "type": "table",
                    "rows": rows
                })
                continue

        # Heading
        heading = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if heading:
            flush_all()
            blocks.append({
                "type": "heading",
                "level": len(heading.group(1)),
                "text": heading.group(2).strip()
            })
            i += 1
            continue

        # Horizontal rule
        if re.fullmatch(r"([-*_]\s*){3,}", stripped):
            flush_all()
            blocks.append({"type": "hr"})
            i += 1
            continue

        # Quote
        if stripped.startswith(">"):
            flush_all()
            blocks.append({
                "type": "quote",
                "text": re.sub(r"^>\s?", "", stripped)
            })
            i += 1
            continue

        # List
        bullet = re.match(r"^[-*+]\s+(.+)$", stripped)
        numbered = re.match(r"^\d+[.)]\s+(.+)$", stripped)

        if bullet or numbered:
            flush_paragraph()
            item = (bullet or numbered).group(1).strip()
            list_items.append(item)
            i += 1
            continue

        flush_list()
        paragraph.append(stripped)
        i += 1

    if in_code:
        blocks.append({
            "type": "code",
            "language": code_lang,
            "text": "\n".join(code_lines)
        })

    flush_all()
    return blocks


def markdown_to_plain(text):
    """Mengubah Markdown menjadi teks bersih untuk TXT dan ekspor teks."""
    blocks = parse_markdown(text)
    output = []

    for block in blocks:
        kind = block["type"]

        if kind in ("heading", "paragraph", "quote"):
            output.append(block["text"])

        elif kind == "list":
            output.extend("- " + item for item in block["items"])

        elif kind == "table":
            for row in block["rows"]:
                output.append(" | ".join(row))

        elif kind == "code":
            output.append(block["text"])

        elif kind == "hr":
            output.append("-" * 40)

    return "\n\n".join(output)


def markdown_to_reportlab(text):
    """
    Konversi Markdown dan LaTeX inline ke markup ReportLab.
    Rumus diproses sebelum HTML escaping agar aman di paragraf dan tabel.
    """
    import html
    import re

    text = str(text or "")

    def read_group(value, pos):
        """Baca isi {...}, termasuk kurung kurawal bertingkat."""
        if pos >= len(value) or value[pos] != "{":
            return None, pos

        depth = 0
        for i in range(pos, len(value)):
            if value[i] == "{":
                depth += 1
            elif value[i] == "}":
                depth -= 1
                if depth == 0:
                    return value[pos + 1:i], i + 1

        return None, pos

    def replace_group_command(value, command, transform):
        """Ubah command yang diikuti satu grup {...}."""
        marker = "\\" + command
        pos = 0

        while True:
            idx = value.find(marker, pos)
            if idx == -1:
                break

            # Pastikan nama command tidak merupakan awalan command lain.
            after = idx + len(marker)
            if after < len(value) and value[after].isalpha():
                pos = after
                continue

            group_pos = after
            while group_pos < len(value) and value[group_pos].isspace():
                group_pos += 1

            content, end = read_group(value, group_pos)
            if content is None:
                pos = after
                continue

            new_value = transform(content)
            value = value[:idx] + new_value + value[end:]
            pos = idx + len(new_value)

        return value

    # Hapus pembungkus matematika.
    text = re.sub(r"\\\((.*?)\\\)", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"\\\[(.*?)\\\]", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"\$\$(.*?)\$\$", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"(?<!\\)\$(.+?)(?<!\\)\$", r"\1", text, flags=re.DOTALL)

    # Pecahan: baca dua grup, pembilang dan penyebut.
    def replace_fractions(value):
        marker = r"\frac"
        pos = 0

        while True:
            idx = value.find(marker, pos)
            if idx == -1:
                break

            after = idx + len(marker)

            # Hindari mencocokkan command lain yang diawali frac.
            if after < len(value) and value[after].isalpha():
                pos = after
                continue

            first_pos = after
            while first_pos < len(value) and value[first_pos].isspace():
                first_pos += 1

            numerator, first_end = read_group(value, first_pos)
            if numerator is None:
                pos = after
                continue

            second_pos = first_end
            while second_pos < len(value) and value[second_pos].isspace():
                second_pos += 1

            denominator, second_end = read_group(value, second_pos)
            if denominator is None:
                pos = first_end
                continue

            replacement = "(" + numerator + ")/(" + denominator + ")"
            value = value[:idx] + replacement + value[second_end:]
            pos = idx + len(replacement)

        return value

    # Ulangi agar pecahan bertingkat ikut diproses.
    for _ in range(10):
        updated = replace_fractions(text)
        if updated == text:
            break
        text = updated

    # Akar kuadrat.
    text = replace_group_command(
        text, "sqrt",
        lambda content: "√(" + content + ")"
    )

    # Garis di atas variabel/ekspresi: gunakan combining macron Unicode.
    # Contoh: x menjadi x̄, dan AB menjadi A̅B̅ agar tetap terbaca di PDF.
    def add_overline(content):
        return "".join(
            char + "\u0305" if char.isalnum() else char
            for char in content
        )

    text = replace_group_command(text, "bar", add_overline)
    text = replace_group_command(text, "overline", add_overline)

    # Perintah pemformatan teks: pertahankan isi, hilangkan command.
    for command in (
        "mathbf", "textbf", "mathrm", "text",
        "textrm", "textit", "mathit", "operatorname",
        "boldsymbol", "mathcal", "mathsf", "mathtt"
    ):
        text = replace_group_command(
            text, command,
            lambda content: content
        )

    # Simbol matematika umum.
    replacements = {
        r"\times": " × ",
        r"\cdot": " · ",
        r"\div": " ÷ ",
        r"\pm": " ± ",
        r"\leq": " ≤ ",
        r"\le": " ≤ ",
        r"\geq": " ≥ ",
        r"\ge": " ≥ ",
        r"\neq": " ≠ ",
        r"\ne": " ≠ ",
        r"\approx": " ≈ ",
        r"\infty": "∞",
        r"\sum": "Σ",
        r"\prod": "Π",
        r"\max": "max",
        r"\min": "min",
        r"\lim": "lim",
        r"\int": "∫",
        r"\rightarrow": " → ",
        r"\left": "",
        r"\right": "",
        r"\%": "%",
        r"\,": " ",
        r"\;": " ",
        r"\quad": " ",
        r"\qquad": " ",
        r"\!": "",
    }

    for command, symbol in sorted(
        replacements.items(),
        key=lambda item: len(item[0]),
        reverse=True
    ):
        text = text.replace(command, symbol)

    # Hapus beberapa command struktur yang tidak diperlukan untuk teks PDF.
    text = re.sub(r"\\(?:begin|end)\s*\{[^{}]*\}", "", text)
    text = re.sub(r"\\(?:displaystyle|textstyle|scriptstyle)", "", text)

    # Subscript/superscript sederhana tetap ditampilkan secara terbaca.
    text = re.sub(r"\^\{([^{}]+)\}", r"^(\1)", text)
    text = re.sub(r"\^([A-Za-z0-9])", r"^(\1)", text)
    text = re.sub(r"_\{([^{}]+)\}", r"_(\1)", text)
    text = re.sub(r"_([A-Za-z0-9])", r"_(\1)", text)

    # Bersihkan command LaTeX yang tidak dikenal agar tidak tampil mentah.
    text = re.sub(r"\\[A-Za-z]+", "", text)
    text = text.replace("{", "").replace("}", "")

    # HTML escaping setelah LaTeX selesai diproses.
    text = html.escape(text, quote=False)

    # Markdown bold, italic, dan inline code.
    text = re.sub(
        r"\*\*(.+?)\*\*",
        r"<b>\1</b>",
        text
    )
    text = re.sub(
        r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)",
        r"<i>\1</i>",
        text
    )
    text = re.sub(
        r"`(.+?)`",
        r'<font name="Courier">\1</font>',
        text
    )

    return text.replace("\n", "<br/>")
