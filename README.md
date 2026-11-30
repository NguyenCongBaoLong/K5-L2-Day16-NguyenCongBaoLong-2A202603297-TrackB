# Day 16 · Đề B · Tìm tình huống hiếm từ mô tả

Biến mô tả tình huống thành tiêu chí để kiểm từng kết quả tìm kiếm. So sánh hai cách tìm trên cùng kho. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề B. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Viết tình huống trong `protocol.scenario` và cách xác nhận một kết quả đúng trong `protocol.verification_rule`. Chọn `image` hoặc `clip` cho `evaluation_unit`. Dùng clip nếu tiêu chí đòi bằng chứng theo thời gian.
- Điền `evidence/selected.csv` với `method=baseline` cho cách tìm đơn giản và `method=proposed` cho cách của nhóm. Dùng cùng kho và cùng `K` (số kết quả cần kiểm mỗi cách). Đánh `rank` từ 1 đến `K` cho mỗi cách.
- Kiểm thủ công từng kết quả. Điền `verified=true` nếu đúng tình huống và `false` nếu đã kiểm và kết quả sai. Một mẫu xuất hiện ở cả hai danh sách dùng cùng kết quả xác minh.
- Tính **precision@K = số kết quả đúng trong K kết quả đầu ÷ K**. Ghi tử số, mẫu số, số nhóm cảnh và một ví dụ sai. Nếu chưa xác minh đủ K, nộp các dòng đã kiểm và ghi rõ phần còn thiếu.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Mẫu trong danh sách đã chọn phải thuộc `pool`. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "B",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "clip",
    "baseline": {
      "name": "Lọc theo metadata",
      "seed": null
    },
    "proposed": {
      "name": "Tìm theo mô tả",
      "seed": null
    },
    "split_rule": "Chốt kho clip trước khi tìm.",
    "verification_rule": "Xem từng clip và xác minh người đi bộ di chuyển từ bên này sang bên kia đường.",
    "k": 2,
    "scenario": "Một người đi bộ băng qua đường."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
clip-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/selected.csv`

```csv
method,rank,sample_id,verified,reference
baseline,1,clip-02,false,README.md
baseline,2,clip-03,true,README.md
proposed,1,clip-01,true,README.md
proposed,2,clip-03,true,README.md
```

Kết quả ví dụ: precision@2 của đối chứng là **1/2 (50%)** và của cách nhóm đề xuất là **2/2 (100%)**.

## Khung báo cáo nộp bài

Điền nội dung thật dưới từng mục sau.

### Vấn đề và nghiên cứu

- **Phạm vi bài toán:** Truy xuất tình huống giao thông hiếm từ mô tả ngôn ngữ tự nhiên trên kho ảnh tĩnh đô thị (`evaluation_unit = "image"`, quy mô `pool = 500` ảnh, đánh giá tại `K = 10`). Tình huống mục tiêu là *"Người đi bộ đứng hoặc bước trên vạch kẻ qua đường vào ban đêm"* — một kịch bản quan trọng nhưng chiếm tỷ lệ nhỏ trong dữ liệu giám sát giao thông và xe tự hành, đòi hỏi mô hình hiểu đồng thời **điều kiện chiếu sáng (ban đêm)**, **đối tượng (người đi bộ)** và **quan hệ không gian với hạ tầng giao thông (trên vạch sơn trắng qua đường)**.
- **Giả thuyết thực nghiệm:** Phương pháp đối chứng (`baseline`) chỉ kết hợp đặc trưng độ tối toàn cục của ảnh với bộ phát hiện đối tượng đơn lớp (`person` từ YOLOv8n) sẽ dễ xếp hạng nhầm các ảnh đường phố ban đêm có người đứng trên vỉa hè hoặc lòng đường không có vạch kẻ. Ngược lại, phương pháp đề xuất (`proposed`) sử dụng mô hình ngôn ngữ – thị giác **CLIP** ánh xạ ảnh và câu mô tả vào cùng không gian biểu diễn ngữ nghĩa sẽ nhận diện được tổ hợp *"nighttime + pedestrian + painted crosswalk"*, từ đó cải thiện rõ rệt chỉ số **Precision@10** trên cùng kho ứng viên.
- **Tài liệu kỹ thuật tham khảo & Lý do chọn phương pháp:**
  1. Radford, A. et al. (2021), *"Learning Transferable Visual Models From Natural Language Supervision"*, Proceedings of the 38th International Conference on Machine Learning (ICML 2021), PMLR 139:8748–8763 (`https://arxiv.org/abs/2103.00020`). Bài báo chứng minh khả năng truy xuất zero-shot đa phương thức mạnh mẽ của kiến trúc Contrastive Language–Image Pre-training mà không cần gán nhãn huấn luyện lại cho từng tình huống hiếm mới.
  2. Jocher, G., Chaurasia, A., & Qiu, J. (2023), *"Ultralytics YOLOv8"* (`https://docs.ultralytics.com/`), được dùng làm thành phần phát hiện người kết hợp độ sáng ảnh cho phương pháp `baseline`.
  - Nhóm chọn biến thể `openai/clip-vit-base-patch32` vì tốc độ suy luận nhanh (mã hóa 500 ảnh chỉ mất vài giây), hoàn toàn tất định (`seed = null`) và phù hợp để truy vấn trực tiếp câu mô tả tổ hợp nhiều điều kiện.

### Dữ liệu và quyền sử dụng

- **Nguồn dữ liệu & Lý do chọn:** Nhóm sử dụng tập ảnh **MS COCO 2017** (`train2017` và `val2017`) được lọc riêng các ảnh mang giấy phép mở **Creative Commons Attribution 2.0 (`CC-BY 2.0`, `license_id = 4`)**. Toàn bộ 500 mẫu đều có nguồn gốc URL công khai, cho phép sử dụng học thuật và chia sẻ lại (`rights_status = "allowed"`, `share_allowed = "yes"`).
- **Cách xây dựng kho ứng viên (`role = "pool"`) & Chia tập (`src/01_download_pool.py`):**
  - Kho cố định `pool = "coco-2017-urban-ccby-500-v1"` gồm đúng **500 ảnh** (tương ứng **500 nhóm cảnh `group_id` độc lập** dạng `coco-scene-<source_item_id>`), được lọc khách quan theo danh mục hạ tầng giao thông ngoài trời (350 ảnh nút giao có đèn tín hiệu giao thông `traffic light` + 150 ảnh đường phố có biển báo/phương tiện cơ giới) và xáo trộn thứ tự với `seed = 42` trước khi chạy cả hai phương pháp tìm kiếm.
  - **Không rò rỉ nhãn (Zero Label Leakage):** Quá trình tạo kho hoàn toàn không dùng caption hay lọc trước theo độ sáng. File `data_manifest.csv` lưu đủ 16 cột chuẩn cùng mã băm SHA-256 (`checksum`) cho từng tệp ảnh.
- **Quyền của mô hình sử dụng:**
  - `openai/clip-vit-base-patch32`: Giấy phép **MIT License** (OpenAI).
  - `yolov8n.pt` (Ultralytics): Giấy phép **AGPL-3.0** (sử dụng phục vụ nghiên cứu học thuật trong bài Lab).

### Cài đặt và chạy lại

- **Môi trường & Phiên bản thư viện** (trích xuất từ Ô 1 của `notebooks/trackB_experiment.ipynb`):
  - Python: `3.12.10`, PyTorch: `2.5.1+cpu`, Transformers: `4.49.0`, Ultralytics (YOLOv8): `8.4.222`, Pillow: `13.0.0`, Pandas: `3.1.1`.
  - Cài đặt nhanh toàn bộ phụ thuộc: `pip install -r requirements.txt`.
- **Cấu hình thực nghiệm:** Đọc trực tiếp từ `submission.json` (`pool = "coco-2017-urban-ccby-500-v1"`, `k = 10`, cả `baseline` và `proposed` đều chạy tất định với `seed = null`, `batch_size = 32`).
- **Lệnh chạy lại toàn bộ pipeline bằng script (`src/`) hoặc `notebooks/trackB_experiment.ipynb`:**
  1. `python src/01_download_pool.py`: *(Chỉ chạy khi khởi tạo kho)* Tải 500 ảnh CC-BY 2.0 từ COCO 2017 vào `pool_images/` và sinh `data_manifest.csv`.
  2. `python src/02_run_baseline.py`: Chạy phương pháp đối chứng (`night_score * max_person_conf` từ `yolov8n.pt`) xuất `src/outputs/baseline_top10.csv`.
  3. `python src/03_run_proposed.py`: Mã hóa kho 500 ảnh bằng `openai/clip-vit-base-patch32` và truy vấn câu mô tả tiếng Anh xuất `src/outputs/proposed_top10.csv`.
  4. `python src/04_eval_metrics.py`: Kiểm tra tự động 4 điều kiện hợp lệ của `evidence/selected.csv` đối chiếu với `data_manifest.csv` và in bảng `Precision@10` cùng số nhóm cảnh `group_id`.
- **Bước chạy lại trực tiếp khi Demo (< 2 giây):** Trong `notebooks/trackB_experiment.ipynb` (sau khi nạp embedding ở Ô 5), gọi trực tiếp `display(search_clip(QUERY_EN, top_k=10))` hoặc chạy `python src/04_eval_metrics.py` để tái tạo và kiểm chứng kết quả ngay trên lớp.

### Đối chứng và kết quả

- **Phương pháp đối chứng (`baseline`):** Tính điểm độ tối toàn cục của ảnh `night_score = 1 - (mean_grayscale / 255)` nhân với độ tự tin phát hiện lớp `person` cao nhất từ mô hình `yolov8n.pt` (`score = night_score * max_person_conf`).
- **Phương pháp đề xuất (`proposed`):** Mã hóa ngữ nghĩa 500 ảnh bằng `openai/clip-vit-base-patch32` và xếp hạng theo Cosine Similarity với câu truy vấn tiếng Anh: `"a nighttime street photo of a pedestrian standing or walking directly on a white painted crosswalk"`.
- **Điều kiện so sánh công bằng:** Cả hai phương pháp đều chạy tất định (`seed = null`) trên cùng kho cố định `pool = "coco-2017-urban-ccby-500-v1"` (500 ảnh, 500 `group_id` độc lập), lấy đúng `K = 10` kết quả đầu (`evaluation_unit = "image"`) và kiểm chứng thủ công theo cùng quy tắc `verification_rule`. Hai mẫu xuất hiện ở cả hai danh sách (`img-0064` và `img-0128`) đều mang nhãn xác minh nhất quán (`verified = false`).
- **Bảng kết quả thực nghiệm (đường dẫn bằng chứng: `evidence/selected.csv`, chi tiết điểm số tại `src/outputs/baseline_top10.csv` và `src/outputs/proposed_top10.csv`):**

| Phương pháp (`method`) | Số kết quả đúng / `K` (Tử số / Mẫu số) | `Precision@10` | Số nhóm cảnh độc lập (`group_id`) | Mẫu đúng (`verified = true`) | Mẫu sai tiêu biểu (`verified = false`) |
| --- | --- | --- | --- | --- | --- |
| **`baseline`** (Night Score $\times$ YOLOv8n Person) | **1 / 10** | **10.0%** | 10 / 10 | `img-0325` (rank 1) | `img-0076` (rank 2, bãi đỗ xe ban ngày), `img-0128` (rank 3, đứng lề đường), `img-0064` (rank 6, biển báo) |
| **`proposed`** (OpenAI CLIP ViT-B/32) | **2 / 10** | **20.0%** | 10 / 10 | `img-0110` (rank 1), `img-0489` (rank 3) | `img-0387` (rank 2, biển STOP đêm), `img-0064` (rank 4, biển báo người qua đường), `img-0379` (rank 5, vạch kẻ trống) |

### Phân tích lỗi và bước tiếp theo

- **Phân tích các ca dương tính giả (False Positives) điển hình:**
  1. **Ca sai chung của cả hai phương pháp – Nhầm biểu tượng đồ họa trên biển báo với người thật (`sample_id = img-0064`, xếp hạng 6 ở `baseline` với `score = 0.6338` và hạng 4 ở `proposed` với `score = 0.3031`, xem `assets/fp_img-0064_pedestrian_sign.jpg`):** Ảnh chụp góc phố Baxter St ban đêm có biển báo giao thông màu vàng in **hình bóng 2 người đi bộ đang bước trên vạch kẻ đường**. Cả bộ phát hiện YOLOv8n (bắt nhầm hình người vẽ trên biển báo với `person_conf` cao) lẫn mô hình CLIP (khớp ngữ nghĩa tổ hợp *"nighttime street + pedestrian + crosswalk sign"*) đều xếp mẫu này vào Top-10 dù dưới lòng đường không có người đi bộ thật (`verified = false`).
  2. **Ca sai do bối cảnh hạ tầng lấn át khi vắng đối tượng (`sample_id = img-0379`, rank 5 của `proposed`, `score = 0.3015`, xem `assets/fp_img-0379_empty_crosswalk.jpg`, và `img-0255`, rank 6, `score = 0.2980`):** Cả hai ảnh chụp giao lộ buổi tối/ban đêm có đèn tín hiệu giao thông và vạch sơn qua đường rất rõ nhưng **không có người đi bộ**. Vector văn bản của CLIP bị chi phối mạnh bởi cụm từ bối cảnh (`"nighttime street photo"` + `"white painted crosswalk"`), dẫn tới điểm tương đồng cao cho các giao lộ trống.
- **Bước tiếp theo để cải tiến (Two-stage Spatial & Contrastive Reranking):**
  - **Bước 1 (Spatial Object-Infrastructure Gating):** Kết hợp hộp giới hạn `person` của YOLOv8 với vùng nửa dưới ảnh (lòng đường) để loại bỏ các biển báo treo trên cao (như `img-0064`) và các giao lộ trống không có người (như `img-0387`, `img-0379`, `img-0255`, `img-0490`).
  - **Bước 2 (Contrastive Prompting):** Trừ điểm tương đồng với câu truy vấn phủ định (`score = sim(pos_prompt) - 0.5 * sim("an empty street intersection or traffic sign at night without real pedestrians")`) để tăng độ phân biệt giữa người thật đang qua đường và biển báo giao thông.

### Demo và đóng góp

- **Bảng phân công và đóng góp thực tế – Nhóm Tam Anh (`group_id = 2A202603297`):**

| Thành viên | MSV | Đóng góp thực tế | Minh chứng |
| --- | --- | --- | --- |
| Nguyễn Công Bảo Long (trưởng nhóm) | 2A202603297 | Kế hoạch, phân công, điều phối milestone; thiết kế giao thức `submission.json`; xây dựng `src/03_run_proposed.py` và `notebooks/trackB_experiment.ipynb` chạy truy xuất ngữ nghĩa `openai/clip-vit-base-patch32` xuất Top-10 `proposed`; biên soạn mục *Vấn đề và nghiên cứu* & *Cài đặt và chạy lại*; duyệt và merge các nhánh | `submission.json`, `src/03_run_proposed.py`, `src/outputs/proposed_top10.csv`, `notebooks/trackB_experiment.ipynb`, commit `ac46849`, `eed66d8`, `271d5ff` |
| Nguyễn Tiến Đạt | 2A202603289 | `src/01_download_pool.py`: lọc kho 500 ảnh giao thông đô thị `CC-BY 2.0` từ COCO 2017 (`seed = 42`), kiểm tra quyền sử dụng và sinh `data_manifest.csv` 500 dòng kèm SHA-256; `src/02_run_baseline.py` chạy YOLOv8n + độ tối ảnh xuất Top-10 `baseline`; chốt `requirements.txt` và mục *Dữ liệu và quyền sử dụng* | `src/01_download_pool.py`, `data_manifest.csv`, `src/02_run_baseline.py`, `src/outputs/baseline_top10.csv`, `requirements.txt`, commit `5f3830c`, `b6c5511` |
| Bùi Quốc Bình | 2A202603260 | Kiểm chứng thủ công 20 mẫu Top-10 (`baseline` & `proposed`) theo `verification_rule` và khóa `evidence/selected.csv`; `src/04_eval_metrics.py` kiểm tra hợp lệ sau khóa (quyền, `role=pool`, nhất quán nhãn) & tính `Precision@10`; chọn ảnh minh họa vào `assets/`, phân tích lỗi và ráp báo cáo `README.md` | `evidence/selected.csv`, `src/04_eval_metrics.py`, `assets/*.jpg`, `README.md`, commit `2b35040` |

- **Bước đã Demo & Giải thích ca sai:**
  1. **Bước Demo chạy lại trực tiếp:** Chạy `python src/04_eval_metrics.py` (hoặc Ô 5 & Ô 7 trong `notebooks/trackB_experiment.ipynb` với hàm `search_clip(QUERY_EN, top_k=10)`) để tái tạo bảng xếp hạng Top-10 của CLIP và xác nhận toàn bộ quy tắc hợp lệ CSV/JSON trong 2 giây.
  2. **Giải thích trực quan ca sai:** Đối chiếu ca đúng `assets/tp_img-0110_proposed_rank1.jpg` (rank 1 của CLIP) với ca dương tính giả `assets/fp_img-0064_pedestrian_sign.jpg` (rank 4 CLIP, rank 6 Baseline) — ảnh chụp phố ban đêm có biển báo giao thông màu vàng in hình bóng 2 người bước trên vạch kẻ khiến cả bộ phát hiện YOLOv8n lẫn biểu diễn ngữ nghĩa của CLIP nhận nhầm biểu tượng đồ họa trên biển báo thành người đi bộ thật dưới lòng đường, kèm ca `assets/fp_img-0379_empty_crosswalk.jpg` (vạch qua đường ban đêm trống không có người).
