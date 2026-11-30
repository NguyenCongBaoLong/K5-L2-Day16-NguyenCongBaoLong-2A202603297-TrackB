"""
02_run_baseline.py
------------------
Phương pháp đối chứng (Baseline) tất định (seed = null):
"Lọc độ tối ảnh kết hợp YOLOv8n phát hiện người"

Công thức xếp hạng trên toàn bộ kho ứng viên (role == "pool" trong data_manifest.csv):
  1. night_score     = 1.0 - (mean_grayscale_brightness / 255.0)
  2. max_person_conf = Độ tự tin cao nhất của lớp 'person' (class_id = 0) từ YOLOv8n
                       (bằng 0.0 nếu không phát hiện người)
  3. score           = night_score * max_person_conf

Xuất K = 10 mẫu có điểm cao nhất ra src/outputs/baseline_top10.csv (cột: rank,sample_id,score).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image
from tqdm import tqdm
from ultralytics import YOLO

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "data_manifest.csv"
SUBMISSION_PATH = REPO_ROOT / "submission.json"
POOL_DIR = REPO_ROOT / "pool_images"
OUTPUT_DIR = REPO_ROOT / "src" / "outputs"
OUTPUT_CSV = OUTPUT_DIR / "baseline_top10.csv"
YOLO_WEIGHTS = REPO_ROOT / "yolov8n.pt"


def compute_night_score(img_path: Path) -> float:
    """Tính độ tối chuẩn hóa [0, 1] từ ảnh mức xám."""
    with Image.open(img_path) as im:
        gray = np.asarray(im.convert("L"), dtype=np.float32)
    mean_brightness = float(np.mean(gray))
    return 1.0 - (mean_brightness / 255.0)


def main() -> None:
    submission = json.loads(SUBMISSION_PATH.read_text(encoding="utf-8"))
    k = int(submission["protocol"]["k"])

    with open(MANIFEST_PATH, "r", encoding="utf-8", newline="") as f:
        pool_rows = [row for row in csv.DictReader(f) if row.get("role") == "pool"]

    if not pool_rows:
        raise RuntimeError("Không tìm thấy mẫu nào có role='pool' trong data_manifest.csv!")

    print(f"[1/3] Nạp mô hình YOLOv8n ({YOLO_WEIGHTS.name}) ...")
    model = YOLO(str(YOLO_WEIGHTS))

    print(f"[2/3] Đang chấm điểm Baseline trên {len(pool_rows)} ảnh trong kho pool ...")
    scored_items: list[tuple[float, str, float, float]] = []

    for row in tqdm(pool_rows, desc="Running Baseline"):
        sample_id = row["sample_id"]
        img_path = POOL_DIR / f"{sample_id}.jpg"
        if not img_path.exists():
            raise FileNotFoundError(f"Thiếu file ảnh trong pool_images/: {img_path}")

        night_score = compute_night_score(img_path)

        results = model.predict(
            source=str(img_path),
            classes=[0],  # class 0 trong COCO = person
            conf=0.10,
            verbose=False,
        )
        boxes = results[0].boxes
        if boxes is not None and len(boxes) > 0:
            max_person_conf = float(boxes.conf.max().item())
        else:
            max_person_conf = 0.0

        final_score = night_score * max_person_conf
        scored_items.append((final_score, sample_id, night_score, max_person_conf))

    # Xếp hạng tất định: điểm giảm dần, nếu bằng điểm thì xếp theo sample_id tăng dần
    scored_items.sort(key=lambda x: (-x[0], x[1]))
    top_k = scored_items[:k]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["rank", "sample_id", "score"])
        for rank, (score, sample_id, _, _) in enumerate(top_k, start=1):
            writer.writerow([rank, sample_id, f"{score:.6f}"])

    print(f"\n[3/3] Đã xuất Top-{k} Baseline ra {OUTPUT_CSV.relative_to(REPO_ROOT)}:")
    print(f"{'Rank':<6}{'Sample ID':<12}{'Score':<12}{'NightScore':<12}{'MaxPersonConf':<14}")
    print("-" * 56)
    for rank, (score, sample_id, n_score, p_conf) in enumerate(top_k, start=1):
        print(f"{rank:<6}{sample_id:<12}{score:<12.6f}{n_score:<12.4f}{p_conf:<14.4f}")


if __name__ == "__main__":
    main()
