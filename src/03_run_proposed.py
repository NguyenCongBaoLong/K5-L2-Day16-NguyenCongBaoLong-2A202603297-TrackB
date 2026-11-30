"""
03_run_proposed.py
------------------
Phương pháp đề xuất (Proposed) tất định (seed = null):
"Tìm kiếm ngữ nghĩa theo mô tả bằng OpenAI CLIP (ViT-B/32)"

- Đọc danh sách 500 ảnh ứng viên (role == "pool") từ data_manifest.csv.
- Mã hóa ảnh và câu mô tả tiếng Anh tương ứng với protocol.scenario bằng
  mô hình openai/clip-vit-base-patch32, chuẩn hóa L2 và tính Cosine Similarity.
- Xuất K = 10 mẫu điểm cao nhất ra src/outputs/proposed_top10.csv
  và xuất bảng nháp hợp nhất 20 dòng ra evidence/draft_selected.csv cho Bình chấm mắt.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from PIL import Image
import torch
from tqdm import tqdm
from transformers import CLIPModel, CLIPProcessor

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "data_manifest.csv"
SUBMISSION_PATH = REPO_ROOT / "submission.json"
POOL_DIR = REPO_ROOT / "pool_images"
OUTPUT_DIR = REPO_ROOT / "src" / "outputs"
BASELINE_CSV = OUTPUT_DIR / "baseline_top10.csv"
PROPOSED_CSV = OUTPUT_DIR / "proposed_top10.csv"
DRAFT_SELECTED_CSV = REPO_ROOT / "evidence" / "draft_selected.csv"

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

    print(f"[1/3] Nạp mô hình {CLIP_MODEL_ID} trên thiết bị: {device} ...")
    model = CLIPModel.from_pretrained(CLIP_MODEL_ID).to(device).eval()
    processor = CLIPProcessor.from_pretrained(CLIP_MODEL_ID)

    sample_ids = [r["sample_id"] for r in pool_rows]
    batch_size = 32
    all_img_embeds = []

    print(f"[2/3] Mã hóa ngữ nghĩa {len(sample_ids)} ảnh trong pool_images/ ...")
    with torch.no_grad():
        text_inputs = processor(text=[QUERY_EN], return_tensors="pt", padding=True).to(device)
        text_out = model.text_model(
            input_ids=text_inputs["input_ids"],
            attention_mask=text_inputs["attention_mask"],
        )
        txt_feat = model.text_projection(text_out.pooler_output)
        txt_feat = (txt_feat / txt_feat.norm(p=2, dim=-1, keepdim=True)).cpu()

        for start in tqdm(range(0, len(sample_ids), batch_size), desc="Encoding CLIP"):
            batch_ids = sample_ids[start : start + batch_size]
            images = [Image.open(POOL_DIR / f"{sid}.jpg").convert("RGB") for sid in batch_ids]
            img_inputs = processor(images=images, return_tensors="pt").to(device)
            vision_out = model.vision_model(pixel_values=img_inputs["pixel_values"])
            img_feat = model.visual_projection(vision_out.pooler_output)
            img_feat = img_feat / img_feat.norm(p=2, dim=-1, keepdim=True)
            all_img_embeds.append(img_feat.cpu())

    img_embeds = torch.cat(all_img_embeds, dim=0)
    sims = (img_embeds @ txt_feat.T).squeeze(-1).tolist()

    scored_items = list(zip(sims, sample_ids))
    scored_items.sort(key=lambda x: (-x[0], x[1]))
    top_k = scored_items[:k]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(PROPOSED_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["rank", "sample_id", "score"])
        for rank, (score, sample_id) in enumerate(top_k, start=1):
            writer.writerow([rank, sample_id, f"{score:.6f}"])

    print(f"\n[3/3] Đã xuất Top-{k} Proposed (CLIP) ra {PROPOSED_CSV.relative_to(REPO_ROOT)}:")
    for rank, (score, sample_id) in enumerate(top_k, start=1):
        print(f"  Rank {rank:2d} | {sample_id} | cosine_sim = {score:.6f}")

    if BASELINE_CSV.exists():
        with open(BASELINE_CSV, "r", encoding="utf-8", newline="") as f:
            base_rows = list(csv.DictReader(f))
        DRAFT_SELECTED_CSV.parent.mkdir(parents=True, exist_ok=True)
        with open(DRAFT_SELECTED_CSV, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["method", "rank", "sample_id", "verified", "reference"])
            for r in base_rows:
                writer.writerow(["baseline", r["rank"], r["sample_id"], "", "README.md"])
            for rank, (_, sample_id) in enumerate(top_k, start=1):
                writer.writerow(["proposed", rank, sample_id, "", "README.md"])
        print(f"\nĐã gộp 20 dòng nháp vào {DRAFT_SELECTED_CSV.relative_to(REPO_ROOT)} để gửi cho Bình!")


if __name__ == "__main__":
    main()
