"""
01_download_pool.py
-------------------
Xây dựng kho ứng viên cố định 500 ảnh đường phố/giao thông có giấy phép CC-BY 2.0
từ bộ dữ liệu COCO 2017 (theo đúng split_rule trong submission.json):
- Lọc license == 4 (Creative Commons Attribution 2.0 Generic / CC-BY 2.0).
- Lọc theo ngữ cảnh hạ tầng đường phố & giao thông đô thị (không dùng caption,
  không lọc theo độ sáng hay từ khóa tình huống để giữ tính khách quan).
- Cố định random.seed(42), xáo trộn thứ tự và lưu ảnh thô vào pool_images/img-0001.jpg..img-0500.jpg.
- Tự động tính mã băm SHA-256 và xuất chuẩn 16 cột vào data_manifest.csv (UTF-8).
- Đóng gói sẵn pool_images.zip để chia sẻ qua Google Drive cho các thành viên nhóm.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import random
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests
from PIL import Image
from tqdm import tqdm

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_COCO_DIR = REPO_ROOT / "raw_coco"
POOL_DIR = REPO_ROOT / "pool_images"
MANIFEST_PATH = REPO_ROOT / "data_manifest.csv"
ZIP_PATH = REPO_ROOT / "pool_images.zip"

ANNOTATIONS_URL = "http://images.cocodataset.org/annotations/annotations_trainval2017.zip"
ANNOTATIONS_ZIP = RAW_COCO_DIR / "annotations_trainval2017.zip"

SEED = 42
TARGET_POOL_SIZE = 500
INTERSECTION_QUOTA = 350  # Ảnh nút giao có đèn tín hiệu giao thông (traffic light)
STREET_QUOTA = 150        # Ảnh đường phố/giao thông đô thị khác

ACCESS_DATE = "2026-11-30"
RIGHTS_CHECKED_BY = "Nguyen Tien Dat"

MANIFEST_COLUMNS = [
    "sample_id",
    "source_name",
    "source_url",
    "source_version",
    "source_item_id",
    "access_date",
    "license_ref",
    "rights_status",
    "approved_use",
    "rights_checked_on",
    "rights_checked_by",
    "share_allowed",
    "transformations",
    "checksum",
    "role",
    "group_id",
]


def ensure_coco_annotations() -> list[tuple[str, Path]]:
    """Tải và giải nén file chú thích COCO 2017 nếu chưa có trên máy."""
    RAW_COCO_DIR.mkdir(parents=True, exist_ok=True)
    val_json = RAW_COCO_DIR / "annotations" / "instances_val2017.json"
    train_json = RAW_COCO_DIR / "annotations" / "instances_train2017.json"

    if not (val_json.exists() and train_json.exists()):
        if not ANNOTATIONS_ZIP.exists():
            print(f"[1/4] Đang tải {ANNOTATIONS_URL} ...")
            with requests.get(ANNOTATIONS_URL, stream=True, timeout=60) as resp:
                resp.raise_for_status()
                total = int(resp.headers.get("content-length", 0))
                with open(ANNOTATIONS_ZIP, "wb") as f, tqdm(
                    total=total, unit="B", unit_scale=True, desc="annotations_trainval2017.zip"
                ) as pbar:
                    for chunk in resp.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            f.write(chunk)
                            pbar.update(len(chunk))

        print("[1/4] Đang giải nén instances_val2017.json & instances_train2017.json ...")
        with zipfile.ZipFile(ANNOTATIONS_ZIP, "r") as zf:
            for member in ("annotations/instances_val2017.json", "annotations/instances_train2017.json"):
                if not (RAW_COCO_DIR / member).exists():
                    zf.extract(member, RAW_COCO_DIR)

    return [("val2017", val_json), ("train2017", train_json)]


def collect_urban_ccby_candidates(splits: list[tuple[str, Path]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Lọc ứng viên ảnh đường phố/giao thông mang giấy phép CC-BY 2.0 (license == 4).
    Chỉ dựa trên danh mục đối tượng giao thông ngoài trời (traffic light, stop sign,
    fire hydrant, parking meter, car, bus, truck, motorcycle), hoàn toàn không dùng caption hay độ sáng.
    """
    # COCO category IDs chuẩn:
    # 1: person, 2: bicycle, 3: car, 4: motorcycle, 6: bus, 8: truck,
    # 10: traffic light, 11: fire hydrant, 13: stop sign, 14: parking meter
    TRAFFIC_LIGHT_ID = 10
    STREET_SIGN_IDS = {11, 13, 14}
    MOTOR_VEHICLE_IDS = {3, 4, 6, 8}

    intersection_imgs: list[dict[str, Any]] = []
    street_imgs: list[dict[str, Any]] = []
    seen_ids: set[int] = set()

    for split_name, json_path in splits:
        print(f"[2/4] Đang đọc metadata từ {json_path.name} ...")
        data = json.loads(json_path.read_text(encoding="utf-8"))

        # Xác nhận license id=4 đúng là Attribution License (CC-BY 2.0)
        lic_map = {lic["id"]: lic for lic in data.get("licenses", [])}
        cc_by = lic_map.get(4, {})
        if "by/2.0" not in cc_by.get("url", ""):
            raise RuntimeError(f"License ID 4 không khớp CC-BY 2.0: {cc_by}")

        cc_by_images = {
            img["id"]: img
            for img in data["images"]
            if img.get("license") == 4 and img.get("coco_url")
        }

        img_cats: dict[int, set[int]] = {}
        for ann in data["annotations"]:
            img_id = ann["image_id"]
            if img_id in cc_by_images:
                img_cats.setdefault(img_id, set()).add(ann["category_id"])

        for img_id in sorted(cc_by_images.keys()):
            if img_id in seen_ids:
                continue
            cats = img_cats.get(img_id, set())
            if not cats:
                continue

            img = cc_by_images[img_id]
            record = {
                "id": img_id,
                "coco_url": img["coco_url"],
                "split": split_name,
                "width": img.get("width", 0),
                "height": img.get("height", 0),
            }

            if TRAFFIC_LIGHT_ID in cats:
                intersection_imgs.append(record)
                seen_ids.add(img_id)
            elif (cats & STREET_SIGN_IDS) and (cats & MOTOR_VEHICLE_IDS):
                street_imgs.append(record)
                seen_ids.add(img_id)
            elif len(cats & MOTOR_VEHICLE_IDS) >= 2:
                street_imgs.append(record)
                seen_ids.add(img_id)

    print(
        f"      -> Tìm thấy {len(intersection_imgs)} ảnh nút giao (traffic light) CC-BY 2.0 "
        f"và {len(street_imgs)} ảnh đường phố/xe cộ CC-BY 2.0 khác."
    )
    return intersection_imgs, street_imgs


def download_and_verify_one(session: requests.Session, url: str, timeout: int = 25) -> bytes:
    """Tải 1 ảnh với cơ chế retry và xác minh file JPG hợp lệ."""
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            resp = session.get(url, timeout=timeout)
            resp.raise_for_status()
            raw_bytes = resp.content
            with Image.open(io.BytesIO(raw_bytes)) as im:
                im.verify()
            return raw_bytes
        except Exception as exc:
            last_err = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Không thể tải ảnh từ {url}: {last_err}")


def main() -> None:
    splits = ensure_coco_annotations()
    intersection_imgs, street_imgs = collect_urban_ccby_candidates(splits)

    rng = random.Random(SEED)
    rng.shuffle(intersection_imgs)
    rng.shuffle(street_imgs)

    n_inter = min(INTERSECTION_QUOTA, len(intersection_imgs))
    n_street = TARGET_POOL_SIZE - n_inter
    if len(street_imgs) < n_street:
        raise RuntimeError("Không đủ số lượng ảnh ứng viên đường phố CC-BY 2.0 để tạo kho 500 ảnh.")

    primary_pool = intersection_imgs[:n_inter] + street_imgs[:n_street]
    reserve_pool = intersection_imgs[n_inter:] + street_imgs[n_street:]

    # Xáo trộn toàn bộ 500 ảnh với seed=42 trước khi đánh mã img-0001..img-0500
    rng.shuffle(primary_pool)

    POOL_DIR.mkdir(parents=True, exist_ok=True)
    # Xóa ảnh lẻ cũ (nếu có) ngoài phạm vi img-0001..img-0500
    for old_file in POOL_DIR.glob("*.jpg"):
        old_file.unlink()

    print(f"[3/4] Đang tải song song {TARGET_POOL_SIZE} ảnh vào {POOL_DIR} ...")
    session = requests.Session()
    downloaded_records: list[tuple[dict[str, Any], bytes]] = [None] * TARGET_POOL_SIZE  # type: ignore[list-item]
    failed_indices: list[int] = []

    with ThreadPoolExecutor(max_workers=16) as executor:
        future_to_idx = {
            executor.submit(download_and_verify_one, session, item["coco_url"]): idx
            for idx, item in enumerate(primary_pool)
        }
        for future in tqdm(as_completed(future_to_idx), total=TARGET_POOL_SIZE, desc="Downloading pool"):
            idx = future_to_idx[future]
            try:
                raw_bytes = future.result()
                downloaded_records[idx] = (primary_pool[idx], raw_bytes)
            except Exception as err:
                print(f"  [!] Lỗi tải ứng viên #{idx}: {err}")
                failed_indices.append(idx)

    # Bù từ reserve_pool nếu có link lỗi mạng bất khả kháng
    reserve_iter = iter(reserve_pool)
    for idx in failed_indices:
        while True:
            backup_item = next(reserve_iter)
            try:
                raw_bytes = download_and_verify_one(session, backup_item["coco_url"])
                downloaded_records[idx] = (backup_item, raw_bytes)
                break
            except Exception:
                continue

    print(f"[4/4] Đang ghi file ảnh, tính SHA-256 và xuất {MANIFEST_PATH.name} ...")
    manifest_rows: list[dict[str, str]] = []

    for rank_idx, (item, raw_bytes) in enumerate(downloaded_records, start=1):
        sample_id = f"img-{rank_idx:04d}"
        out_path = POOL_DIR / f"{sample_id}.jpg"
        out_path.write_bytes(raw_bytes)
        sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
        coco_id_str = f"{item['id']:012d}"

        manifest_rows.append(
            {
                "sample_id": sample_id,
                "source_name": "COCO-2017",
                "source_url": item["coco_url"],
                "source_version": item["split"],
                "source_item_id": coco_id_str,
                "access_date": ACCESS_DATE,
                "license_ref": "CC-BY-2.0",
                "rights_status": "allowed",
                "approved_use": "lab",
                "rights_checked_on": ACCESS_DATE,
                "rights_checked_by": RIGHTS_CHECKED_BY,
                "share_allowed": "yes",
                "transformations": "none",
                "checksum": sha256_hex,
                "role": "pool",
                "group_id": f"coco-scene-{coco_id_str}",
            }
        )

    with open(MANIFEST_PATH, "w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=MANIFEST_COLUMNS)
        writer.writeheader()
        writer.writerows(manifest_rows)

    print(f"[+] Đang nén {ZIP_PATH.name} để chia sẻ lên Google Drive cho Long & Bình ...")
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for row in manifest_rows:
            img_file = POOL_DIR / f"{row['sample_id']}.jpg"
            zf.write(img_file, arcname=f"pool_images/{img_file.name}")

    zip_mb = ZIP_PATH.stat().st_size / (1024 * 1024)
    print(
        f"\nHoàn tất! Đã lưu {len(manifest_rows)} ảnh tại pool_images/, "
        f"ghi {MANIFEST_PATH.name} và đóng gói {ZIP_PATH.name} ({zip_mb:.1f} MB)."
    )


if __name__ == "__main__":
    main()
