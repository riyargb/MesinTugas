import app

class MockResponse:
    def __init__(self, content, status=200):
        self.status_code = status
        self.content = content

    def json(self):
        if self.status_code >= 400:
            return {"error": {"message": "Mock API error"}}

        return {
            "choices": [
                {
                    "message": {
                        "content": self.content
                    }
                }
            ]
        }

def run_test(name, soal, response_text, expected_chart):
    calls = {"pie": 0, "bar": 0, "line": 0}

    app.pilih_model = lambda soal: "mock-model"
    app.GROQ_API_KEY = "mock-key"

    app.requests.post = lambda *args, **kwargs: MockResponse(
        response_text
    )

    def fake_pie(title, data):
        calls["pie"] += 1
        return "/tmp/mock_pie.png"

    def fake_bar(title, data):
        calls["bar"] += 1
        raise RuntimeError("Simulasi generator chart gagal")

    def fake_line(title, data):
        calls["line"] += 1
        return "/tmp/mock_line.png"

    app.buat_pie_chart = fake_pie
    app.buat_bar_chart = fake_bar
    app.buat_line_chart = fake_line

    answer, chart_path = app.tanya_groq(
        soal, "Mata Kuliah Tes", [], True
    )

    actual_chart = (
        "pie" if calls["pie"] else
        "bar" if calls["bar"] else
        "line" if calls["line"] else
        "none"
    )

    passed = (
        actual_chart == expected_chart
        and "CHART_TYPE:" not in answer
        and "CHART_DATA:" not in answer
    )

    status = "OK" if passed else "GAGAL"
    print(
        f"[{status}] {name}: "
        f"chart={actual_chart}, path={chart_path}"
    )

    if not passed:
        print("Jawaban:", repr(answer))
        raise SystemExit(f"Tes gagal: {name}")

run_test(
    "Pie valid",
    "Buat diagram lingkaran dari data A 10 dan B 20.",
    'Jawaban: data A dan B.\n'
    'CHART_TYPE: pie\n'
    'CHART_TITLE: Data Tes\n'
    'CHART_DATA: {"A": 10, "B": 20}',
    "pie",
)

run_test(
    "Pie invalid bool",
    "Buat diagram lingkaran dari data.",
    'Jawaban tetap tersedia.\n'
    'CHART_TYPE: pie\n'
    'CHART_TITLE: Data Tes\n'
    'CHART_DATA: {"A": true, "B": 20}',
    "none",
)

run_test(
    "Line valid",
    "Buat grafik garis y = 2x.",
    'Jawaban: grafik fungsi linear.\n'
    'CHART_TYPE: line\n'
    'CHART_TITLE: Grafik Tes\n'
    'CHART_DATA: {"Garis": [[0, 0], [1, 2]]}',
    "line",
)

run_test(
    "Generator chart error",
    "Buat diagram batang dari data A 10 dan B 20.",
    'Jawaban teks harus tetap ada.\n'
    'CHART_TYPE: bar\n'
    'CHART_TITLE: Tes Error\n'
    'CHART_DATA: {"A": 10, "B": 20}',
    "bar",
)

print("\nSemua tes integrasi tanya_groq berhasil.")
