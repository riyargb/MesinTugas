import math

def validasi_chart(chart_type, chart_data):
    valid = (
        isinstance(chart_data, dict)
        and bool(chart_data)
        and all(
            isinstance(label, str) and label.strip()
            for label in chart_data.keys()
        )
    )

    if chart_type in ("pie", "bar"):
        max_categories = 7 if chart_type == "pie" else 5

        valid = (
            valid
            and len(chart_data) <= max_categories
            and all(
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
                and value >= 0
                for value in chart_data.values()
            )
        )

        if chart_type == "pie" and valid:
            total = sum(chart_data.values())
            valid = math.isfinite(total) and total > 0

    elif chart_type == "line":
        valid = (
            valid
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

    return valid


tests = [
    ("Pie valid", "pie", {"A": 10, "B": 20}, True),
    ("Pie total nol", "pie", {"A": 0, "B": 0}, False),
    ("Pie nilai bool", "pie", {"A": True, "B": 20}, False),
    ("Pie kategori > 7", "pie", {str(i): i + 1 for i in range(8)}, False),
    ("Bar valid", "bar", {"A": 5, "B": 10}, True),
    ("Bar kategori > 5", "bar", {str(i): i for i in range(6)}, False),
    ("Label kosong", "bar", {"": 10}, False),
    ("Nilai negatif", "bar", {"A": -1}, False),
    ("Line valid", "line", {"Garis": [[0, 0], [1, 2]]}, True),
    ("Line bool", "line", {"Garis": [[False, 0], [1, 2]]}, False),
    ("Line hanya 1 titik", "line", {"Garis": [[0, 0]]}, False),
    ("Line > 100 titik", "line", {"Garis": [[i, i] for i in range(101)]}, False),
    ("Line > 5 garis", "line", {str(i): [[0, 0], [1, 1]] for i in range(6)}, False),
]

failed = 0

for name, chart_type, data, expected in tests:
    actual = validasi_chart(chart_type, data)
    status = "OK" if actual == expected else "GAGAL"
    print(f"[{status}] {name}: {actual} (target: {expected})")
    if actual != expected:
        failed += 1

if failed:
    raise SystemExit(f"{failed} tes gagal.")

print(f"\nSemua {len(tests)} tes validasi chart berhasil.")
