"""Phiếu cho người điều phối thử nghiệm trực tiếp, không thu thông tin cá nhân."""
import csv
from pathlib import Path
from time import monotonic, sleep

RESULTS = Path(__file__).resolve().parents[1] / ".tmp" / "user-tests.csv"
CRITERIA = ("Câu hỏi sau 15 giây", "Nhớ hai số", "Tỷ trọng và TWh",
            "Mẫu số và phạm vi của than", "Hai năm gốc")


def score(label):
    while True:
        answer = input(f"{label} (1 đạt, 0 chưa đạt): ").strip()
        if answer in ("0", "1"):
            return answer


def run(path=RESULTS):
    batch = input("Mã đợt thử (VD A): ").strip()
    if not batch.isalnum():
        raise ValueError("Mã đợt chỉ gồm chữ và số")
    rows = []
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = [r for r in csv.DictReader(stream) if r["Đợt"] == batch]
    code = f"{batch}-{len(rows)+1:02d}"
    input(f"{code} · Mở chương 1, nhấn Enter để bắt đầu.")
    start = monotonic()
    sleep(15)
    input("Hỏi chủ đề của câu chuyện. Nhấn Enter khi người xem đã xem hết.")
    elapsed = round(monotonic() - start)
    print("Ẩn màn hình, hỏi đủ các câu trong demo/README.md trước khi chấm.")
    row = {"Đợt": batch, "Mã": code, "Giây": elapsed}
    row.update({label: score(label) for label in CRITERIA})
    note = input("Điểm gây nhầm lẫn (ẩn danh): ").strip()
    row["Ghi chú"] = "'" + note if note.startswith(("=", "+", "-", "@")) else note
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("a", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row))
        if stream.tell() == 0:
            writer.writeheader()
        writer.writerow(row)
    rows.append(row)
    print(f"{code} · {elapsed} giây. Tổng hợp đợt {batch}")
    for label in CRITERIA:
        count = sum(int(r[label]) for r in rows)
        print(f"{label} · {count}/{len(rows)} ({count/len(rows):.0%})")


if __name__ == "__main__":
    run()
