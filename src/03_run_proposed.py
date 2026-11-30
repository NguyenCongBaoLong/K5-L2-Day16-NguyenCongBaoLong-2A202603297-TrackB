"""
03_run_proposed.py
------------------
Phương pháp đề xuất (Proposed) tất định (seed = null):
"Tìm kiếm ngữ nghĩa theo mô tả bằng OpenAI CLIP (ViT-B/32)"

Mã hóa toàn bộ kho ứng viên (role == "pool" trong data_manifest.csv) bằng
mô hình openai/clip-vit-base-patch32 và xếp hạng theo Cosine Similarity
với câu truy vấn tiếng Anh mô tả tình huống hiếm.

Xuất K = 10 mẫu có điểm cao nhất ra src/outputs/proposed_top10.csv (cột: rank,sample_id,score).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from PIL import Image
import torch
from transformers import CLIPModel, CLIPProcessor

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "data_manifest.csv"
SUBMISSION_PATH = REPO_ROOT / "submission.json"
POOL_DIR = REPO_ROOT / "pool_images"
OUTPUT_DIR = REPO_ROOT / "src" / "outputs"
OUTPUT_CSV = OUTPUT_DIR / "proposed_top10.csv"

CLIP_MODEL_ID = "openai/clip-vit-base-patch32"
QUERY_EN = "a nighttime street photo of a pedestrian standing or walking directly on a white painted crosswalk"


def main() -> None:
    submission = json.loads(SUBMISSION_PATH.read_text(encoding="utf-8"))
    k = int(submission["protocol"]["k"])
    device = "cuda" if torch.cuda.is_available() else "cpu"

    with open(MANIFEST_PATH, "r", encoding="utf-8", newline="") as f:
        pool_rows = [row for row in csv.DictReader(f) if row.get("role") == "pool"]

    if not pool_rows:
        raise RuntimeError("Không tìm thấy mẫu nào có role='pool' trong data_manifest.csv!")

    print(f"[1/3] Nạp mô hình {CLIP_MODEL_ID} trên {device} ...")
    model = CLIPModel.from_pretrained(CLIP_MODEL_ID).to(device).eval()
    processor = CLIPProcessor.from_pretrained(CLIP_MODEL_ID)

    sample_ids = [row["sample_id"] for row in pool_rows]
    all_embeds = []
    batch_size = 32

    print(f"[2/3] Đang mã hóa {len(sample_ids)} ảnh trong kho pool bằng CLIP ...")
    with torch.no_grad():
        for start in range(0, len(sample_ids), batch_size):
            batch_ids = sample_ids[start : start + batch_size]
            images = [Image.open(POOL_DIR / f"{sid}.jpg").convert("RGB") for sid in batch_ids]
            inputs = processor(images=images, return_tensors="pt").to(device)
            img_feat = model.get_image_features(**inputs)
            if not isinstance(img_feat, torch.Tensor):
                img_feat = img_feat.pooler_output if hasattr(img_feat, "pooler_output") else img_feat[0]
            img_feat = img_feat / img_feat.norm(p=2, dim=-1, keepdim=True)
            all_embeds.append(img_feat.cpu())

        image_embeds = torch.cat(all_embeds, dim=0)

        text_inputs = processor(text=[QUERY_EN], return_tensors="pt", padding=True).to(device)
        txt_feat = model.get_text_features(**text_inputs)
        if not isinstance(txt_feat, torch.Tensor):
            txt_feat = txt_feat.pooler_output if hasattr(txt_feat, "pooler_output") else txt_feat[0]
        txt_feat = (txt_feat / txt_feat.norm(p=2, dim=-1, keepdim=True)).cpu()
        sims = (image_embeds @ txt_feat.T).squeeze(-1).tolist()

    scored_items = [(float(score), sid) for sid, score in zip(sample_ids, sims)]
    scored_items.sort(key=lambda x: (-x[0], x[1]))
    top_k = scored_items[:k]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["rank", "sample_id", "score"])
        for rank, (score, sample_id) in enumerate(top_k, start=1):
            writer.writerow([rank, sample_id, f"{score:.6f}"])

    print(f"\n[3/3] Đã xuất Top-{k} Proposed ra {OUTPUT_CSV.relative_to(REPO_ROOT)}:")
    print(f"{'Rank':<6}{'Sample ID':<12}{'Score':<12}")
    print("-" * 30)
    for rank, (score, sample_id) in enumerate(top_k, start=1):
        print(f"{rank:<6}{sample_id:<12}{score:<12.6f}")


if __name__ == "__main__":
    main()
