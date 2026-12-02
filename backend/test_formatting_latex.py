from formatting import markdown_to_reportlab


def test_overline_uses_combining_macron():
    rendered = markdown_to_reportlab(r"$\bar{x}$")
    assert "x\u0305" in rendered
    assert "bar(x)" not in rendered


def test_overline_applies_to_expression():
    rendered = markdown_to_reportlab(r"$\overline{AB}$")
    assert "A\u0305B\u0305" in rendered
    assert "bar(AB)" not in rendered


def test_sum_product_integral_use_unicode_symbols():
    rendered = markdown_to_reportlab(
        r"$\sum_{i=1}^{n} i$ "
        r"$\prod_{i=1}^{n} i$ "
        r"$\int_0^1 x \, dx$"
    )
    assert "Σ" in rendered
    assert "Π" in rendered
    assert "∫" in rendered
    assert r"\sum" not in rendered
    assert r"\prod" not in rendered
    assert r"\int" not in rendered


def test_fraction_and_square_root_remain_readable():
    rendered = markdown_to_reportlab(r"$\frac{1}{2} + \sqrt{x}$")
    assert "(1)/(2)" in rendered
    assert "√(x)" in rendered

def test_clean_latex_logic_symbols_for_non_pdf_exports():
    from app import clean_latex

    cleaned = clean_latex(
        r"$\forall x \in A, P \land Q \rightarrow R$ "
        r"$\sum_{i=1}^{n} i \prod_{i=1}^{n} i \int_0^1 x\,dx$ "
        r"$\bar{x} \frac{1}{2} \sqrt{x}$"
    )
    assert "∀" in cleaned
    assert "∈" in cleaned
    assert "∧" in cleaned
    assert "→" in cleaned
    assert r"\forall" not in cleaned


def test_model_selection_uses_supported_groq_model_ids():
    from app import pilih_model

    short = pilih_model("Jelaskan konsep sistem informasi.")
    math = pilih_model("Hitung integral fungsi berikut.")
    long = pilih_model("x" * 3001)

    assert short == "openai/gpt-oss-120b"
    assert math == "openai/gpt-oss-120b"
    assert long == "openai/gpt-oss-20b"

def test_pdf_unicode_font_is_registered():
    from app import PDF_UNICODE_FONT_READY, PDF_FONT_REGULAR

    assert PDF_UNICODE_FONT_READY, "DejaVu Unicode font was not registered"
    assert PDF_FONT_REGULAR != "Helvetica"

def test_clean_latex_removes_xml_control_chars_and_converts_formula():
    from app import clean_latex

    source = r"Rata-rata: $\bar{x} = \frac{1}{n}\sum_{i=1}^{n} x_i$"
    cleaned = clean_latex(source)

    assert "\\x08" not in cleaned
    assert "\\x0c" not in cleaned
    assert "x\\u0305" in cleaned
    assert "(1)/(n)" in cleaned
    assert "Σ" in cleaned
