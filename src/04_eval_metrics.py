"""
04_eval_metrics.py
------------------
Script kiểm tra tính hợp lệ tự động (QA Validator) và tính chỉ số Precision@K
dành cho Người 3 (Bình - Kiểm chứng thủ công & Phân tích lỗi).

Kiểm tra 4 điều kiện bắt buộc của Đề B:
  1. Đủ K = 10 dòng cho method='baseline' (rank 1..K) và K = 10 dòng cho method='proposed' (rank 1..K).
  2. Mọi sample_id trong evidence/selected.csv đều tồn tại trong data_manifest.csv và có role == 'pool'.
  3. Tính nhất quán nhãn: nếu một sample_id xuất hiện ở cả hai danh sách (baseline & proposed),
     cột verified bắt buộc phải mang cùng một giá trị (true hoặc false).
  4. Tính và in bảng đối chiếu Precision@K (tử số / mẫu số, tỷ lệ %), số nhóm cảnh độc lập (group_id)
     và liệt kê các ca đúng (True Positives) / ca sai (False Positives).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SUBMISSION_PATH = REPO_ROOT / "submission.json"
MANIFEST_PATH = REPO_ROOT / "data_manifest.csv"
SELECTED_PATH = REPO_ROOT / "evidence" / "selected.csv"


def main() -> None:
    submission = json.loads(SUBMISSION_PATH.read_text(encoding="utf-8"))
    k_val = int(submission["protocol"]["k"])
    scenario = submission["protocol"]["scenario"]

    with open(MANIFEST_PATH, "r", encoding="utf-8", newline="") as f:
        manifest_rows = list(csv.DictReader(f))
    manifest_map = {row["sample_id"]: row for row in manifest_rows}

    with open(SELECTED_PATH, "r", encoding="utf-8", newline="") as f:
        selected_rows = list(csv.DictReader(f))

    print("=" * 68)
    print("KIỂM TRA HỢP LỆ BÀI NỘP TRACK B & TÍNH PRECISION@K")
    print("=" * 68)
    print(f"Group ID : {submission['group_id']} (status: {submission['status']})")
    print(f"Pool     : {submission['protocol']['pool']} ({len(manifest_rows)} mẫu)")
    print(f"Scenario : {scenario}")
    print(f"Top K    : {k_val}")
    print("-" * 68)

    if not selected_rows:
        raise RuntimeError("File evidence/selected.csv hiện đang trống (chưa có dữ liệu chấm)!")

    # 1. Kiểm tra đủ rank 1..K cho cả baseline và proposed
    for method in ("baseline", "proposed"):
        m_rows = [r for r in selected_rows if r["method"] == method]
        ranks = [int(r["rank"]) for r in m_rows]
        if ranks != list(range(1, k_val + 1)):
            raise AssertionError(
                f"[LỖI] Phương pháp '{method}' không khớp danh sách rank 1..{k_val}: {ranks}"
            )
        if len( {r["sample_id"] for r in m_rows} ) != k_val:
            raise AssertionError(
                f"[LỖI] Phương pháp '{method}' có sample_id bị trùng lặp trong cùng danh sách Top-{k_val}!"
            )

    # 2. Kiểm tra mọi sample_id thuộc role == 'pool' và verified hợp lệ
    verified_by_sample: dict[str, str] = {}
    for r in selected_rows:
        sid = r["sample_id"]
        ver = r["verified"].strip().lower()
        if sid not in manifest_map:
            raise AssertionError(f"[LỖI] sample_id '{sid}' không tồn tại trong data_manifest.csv!")
        if manifest_map[sid]["role"] != "pool":
            raise AssertionError(
                f"[LỖI] sample_id '{sid}' có role='{manifest_map[sid]['role']}' (bắt buộc role='pool')!"
            )
        if ver not in ("true", "false"):
            raise AssertionError(
                f"[LỖI] sample_id '{sid}' có giá trị verified='{r['verified']}' (chỉ dùng 'true' hoặc 'false')!"
            )
        # 3. Kiểm tra tính nhất quán verified giữa hai danh sách
        if sid in verified_by_sample and verified_by_sample[sid] != ver:
            raise AssertionError(
                f"[LỖI] sample_id '{sid}' bị lệch nhãn verified giữa 2 phương pháp: "
                f"'{verified_by_sample[sid]}' vs '{ver}'!"
            )
        verified_by_sample[sid] = ver

    print("[OK] Đạt 100% quy tắc kiểm tra cấu trúc CSV, role='pool' và tính nhất quán nhãn!\n")

    # 4. Tính Precision@K và số nhóm cảnh (group_id)
    print(f"{'Method':<12}{'Precision@K':<20}{'Unique group_id':<18}{'True Positives (verified=true)'}")
    print("-" * 68)
    for method in ("baseline", "proposed"):
        m_rows = [r for r in selected_rows if r["method"] == method]
        tp_ids = [r["sample_id"] for r in m_rows if r["verified"].strip().lower() == "true"]
        fp_ids = [r["sample_id"] for r in m_rows if r["verified"].strip().lower() == "false"]
        group_ids = {manifest_map[r["sample_id"]]["group_id"] for r in m_rows}
        tp_count = len(tp_ids)
        pct = (tp_count / k_val) * 100.0
        p_str = f"{tp_count}/{k_val} ({pct:.1f}%)"
        print(f"{method:<12}{p_str:<20}{f'{len(group_ids)}/{k_val}':<18}{', '.join(tp_ids) if tp_ids else 'None'}")
        print(f"            -> False Positives ({len(fp_ids)}): {', '.join(fp_ids)}")
    print("=" * 68)


if __name__ == "__main__":
    main()
