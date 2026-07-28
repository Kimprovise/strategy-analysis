# strategy-analysis

Pipeline phân tích chiến lược giá bán lẻ: đọc dữ liệu bán hàng thô, chạy
analytics (Pandas / scikit-learn), rồi để một LLM service viết báo cáo
**Executive Summary** tự động.
---

## 🔁 Luồng dữ liệu

```
Raw CSV  ──►  Clean DataFrame  ──►  Analytics  ──►  LLM  ──►  Final Report
(data/)      DataPrepService     Pricing +        LLMAnalyzer  (stdout)
                                 TierClassifier   Service
```

Mỗi mũi tên là một ranh giới rõ ràng: tầng sau chỉ phụ thuộc vào **kiểu dữ
liệu** mà tầng trước trả ra, không phụ thuộc vào cách nó được tính. Đây là
nguyên tắc **Separation of Concerns** — xem [Triết lý thiết kế](#-triết-lý-thiết-kế).

---

## 📦 Yêu cầu

- Python **3.12+**
- (khuyến nghị) một virtual environment riêng

---

## 🚀 Cài đặt & chạy

```bash
# 1. Tạo & kích hoạt virtualenv
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Cài runtime + dev dependencies (pytest, ruff, mypy...) từ pyproject.toml
pip install -e ".[dev]"

# 3. Chạy pipeline
python main.py
```

Lần đầu chạy, pipeline dùng **dữ liệu placeholder** nên bạn sẽ thấy các dòng
`WARNING` — đó chính là danh sách việc cần làm (xem bên dưới). Phần báo cáo
cuối vẫn in ra để bạn thấy cả luồng hoạt động end-to-end.

---

## 🗂️ Cấu trúc thư mục

```text
strategy-analysis/
├── main.py                       # Entry point: ráp toàn bộ pipeline
├── pyproject.toml                # Dependencies + cấu hình pytest / ruff / mypy
├── requirements.txt              # Danh sách deps (đồng bộ với pyproject)
├── data/                         # Thả file CSV thô vào đây (vd: zara_sales.csv)
├── src/
│   ├── config/
│   │   └── settings.py           # Đường dẫn, API key, log level (đọc từ env)
│   ├── services/
│   │   ├── data_prep.py          # DataPrepService: CSV thô → DataFrame sạch
│   │   ├── pricing_analyzer.py   # PricingAnalyzerService: insight về giá
│   │   ├── tier_classifier.py    # TierClassifierService: phân tầng sản phẩm (ML)
│   │   └── llm_analyzer.py       # BaseLLMAnalyzer (interface) + LLMAnalyzerService
│   └── utils/
│       └── logger.py             # get_logger(): logging thống nhất
└── tests/                        # Bộ pytest
```

---

## 🧭 Triết lý thiết kế

**1. Mỗi service làm đúng một việc.** Logic xử lý data (Pandas/sklearn) tách
hẳn khỏi logic gọi LLM. Sửa cái này không làm hỏng cái kia.

**2. Interface Contract.** `llm_analyzer.py` định nghĩa lớp trừu tượng
`BaseLLMAnalyzer`. Muốn đổi nhà cung cấp LLM (OpenAI → Anthropic → model
local), bạn chỉ viết một subclass mới và sửa **đúng một file** — `main.py` và
các analytics service không cần đổi một dòng nào.

```python
class BaseLLMAnalyzer(ABC):
    @abstractmethod
    def generate_executive_summary(
        self, pricing_insights, revenue_drivers, tiering_insights
    ) -> str: ...
```

**3. Config tập trung & secret an toàn.** API key đọc từ biến môi trường trong
`settings.py`, **không bao giờ** hard-code hay commit vào git.

---

## ⚙️ Cấu hình (biến môi trường)

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `LLM_API_KEY` | `None` | API key cho LLM (đặt khi tích hợp thật) |
| `LLM_MODEL_NAME` | `placeholder-model` | Tên model |
| `LOG_LEVEL` | `INFO` | Mức log (`DEBUG`/`INFO`/`WARNING`...) |

```bash
export LLM_API_KEY="sk-..."
export LOG_LEVEL=DEBUG
python main.py
```

---

## 🧪 Phát triển

```bash
pytest                    # chạy toàn bộ test
ruff check .              # lint
ruff format .             # tự động format code
mypy src                  # kiểm tra type
```

Trước khi mở Pull Request, đảm bảo cả 4 lệnh trên đều xanh.

---

## 🌿 Quy trình Git

```bash
git checkout -b feat/INIT-0X-<mô-tả-ngắn>
# ... code + viết test ...
pytest && ruff check .                       # kiểm tra trước khi commit
git commit -m "feat(<scope>): <mô tả>"
git push -u origin HEAD                       # rồi mở PR
```

Quy ước commit message: `feat`, `fix`, `test`, `refactor`, `docs`, `chore`.

---

## ✅ Nhiệm vụ onboarding

Triển khai dần các placeholder theo đúng thứ tự sau. Chạy `python main.py` rồi
nhìn các dòng `WARNING` để biết chỗ nào còn là placeholder. **Mỗi nhiệm vụ =
một nhánh + một PR.**

- [ ] **INIT-01 — Đọc dữ liệu.** Cài `pandas`, thả `zara_sales.csv` vào `data/`,
      hiện thực `DataPrepService.load()` (`pd.read_csv`) và phần làm sạch trong
      `process()`. Viết test cho `process()` (vd: số cột, không còn null).
- [ ] **INIT-02 — Phân tích giá.** Hiện thực `PricingAnalyzerService`
      (`get_gender_pricing_insights`, `get_top_revenue_drivers`) bằng Pandas.
      Giữ nguyên *shape* trả về để không phá test có sẵn.
- [ ] **INIT-03 — Phân tầng sản phẩm.** Hiện thực `TierClassifierService.classify_tiers()`
      bằng scikit-learn (vd: `KMeans` trên giá).
- [ ] **INIT-04 — Tích hợp LLM thật.** Trong `LLMAnalyzerService.generate_executive_summary()`,
      thay placeholder bằng lời gọi API thật, đọc key từ `settings.LLM_API_KEY`.
      Đây là file **duy nhất** cần đổi để LLM hoạt động thật.

> 💡 Mẹo: luôn chạy `pytest` sau mỗi thay đổi. Các test hiện có khóa "hợp đồng
> giao diện" giữa các tầng — nếu bạn lỡ đổi cấu trúc trả về, test sẽ báo ngay.
