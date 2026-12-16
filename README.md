# strategy-analysis

This is a retail pricing strategy analysis pipeline that reads a scraped product catalog, runs analytics (Pandas / scikit-learn), uses an LLM service to automatically write an **Executive Summary**, and finally outputs a PDF file based on the LLM's text alongside charts created from matplotlib and seaborn.

Quick note: This is an educational project. See [Data & Limitations](#-data--limitations).
---

## 🔁 Data Flow

```text
Raw CSV  ──►  Clean DataFrame  ──►  Analytics  ──►  LLM  ──►  Report Visualizer  ──►  Final PDF Report
(data/)      DataPrepService     Pricing +        LLMAnalyzer  (matplotlib/seaborn)
                                 TierClassifier   Service

```

Each arrow represents a clear boundary: the subsequent layer only depends on the **data type** returned by the previous layer, not how it is calculated. This is the **Separation of Concerns** principle — see [Design Philosophy](#-design-philosophy).

---

## 📊 Data & Limitations

* **Source:** Product catalog scraped from Zara Australia's website (May 2026) by my mentor. It has about 17,400 listings (11,357 unique after cleaning) with name, price, category and section only.
* **No sales data:** `revenue` is simulated as price × randomly generated inventory (10–150 units, unseeded), so "revenue share" reflects catalog price mass, not real sales.
* **Tiers:** KMeans (k=3) on price only; k is not validated. Tier shares are shares of catalog listings, not sales volume.
* **LLM output:** The executive summary comes from Gemini 2.5 Flash and is not checked against the computed figures. Margin and volume statements are not supported by the data.
* **Fallback:** If the LLM call fails or no API key is set, the report shows a notice instead of a summary.

**Disclaimer:** This project is for educational and portfolio purposes only. The data was collected from a publicly accessible website for non-commercial learning and remains the property of its original owner. The project is not affiliated with, endorsed by, or sponsored by Zara or Inditex. If you are a rights holder and would like the data removed, please open an issue.

---

## 📦 Requirements

* Python **3.12+**
* (Recommended) A virtual environment
* pandas
* numpy
* scikit-learn
* python-dotenv
* matplotlib
* seaborn
* reportlab
* pypdf

---

## 🚀 Installation & Execution

```bash
# 1. Create & activate virtual env
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Install runtime + dev dependencies (pytest, ruff, mypy...) from pyproject.toml
pip install -e ".[dev]"

# 3. Run the pipeline
python main.py

```

---

## 🗂️ Directory Structure

```text
strategy-analysis/
├── main.py                       # Entry point: assembles the entire pipeline
├── pyproject.toml                # Dependencies + pytest / ruff / mypy configurations
├── requirements.txt              # Dependency list (synced with pyproject)
├── data/                         # Drop raw CSV files here (e.g., products.csv)
├── src/
│   ├── config/
│   │   └── settings.py           # Paths, API keys, log level (read from env)
│   ├── services/
│   │   ├── data_prep.py          # DataPrepService: raw CSV → clean DataFrame
│   │   ├── pricing_analyzer.py   # PricingAnalyzerService: pricing insights
│   │   ├── tier_classifier.py    # TierClassifierService: product tiering (ML)
│   │   ├── llm_analyzer.py       # BaseLLMAnalyzer (interface) + LLMAnalyzerService
│   │   └── report_visualizer.py  # ReportVisualizerService: text + charts → PDF
│   └── utils/
│       └── logger.py             # get_logger(): unified logging
└── tests/                        # Pytest suite

```

---

## 🧭 Design Philosophy

**1. Every service does exactly one thing.** Data processing logic (Pandas/sklearn) is strictly separated from LLM calling logic. Fixing one does not break the other. The `ReportVisualizerService` is also designed with built-in anti-crash protection so that if the insight data structure is distorted, it will simply skip drawing the chart instead of crashing the program.

**2. Interface Contract.** `llm_analyzer.py` defines an abstract class `BaseLLMAnalyzer`. If you want to switch LLM providers (OpenAI → Anthropic → local model), you just write a new subclass and modify **exactly one file** — `main.py` and the analytics services don't need a single line changed.

```python
class BaseLLMAnalyzer(ABC):
    @abstractmethod
    def generate_executive_summary(
        self, pricing_insights, revenue_drivers, tiering_insights
    ) -> str: ...
```

**3. Centralized Config & Secure Secrets.** API keys are read from environment variables in `settings.py` and **never** hard-coded or committed to Git.

---

## ⚙️ Configuration (Environment Variables)

| Variable | Default | Meaning |
| --- | --- | --- |
| `LLM_API_KEY` | `None` | API key for the LLM (set during real integration) |
| `LLM_MODEL_NAME` | `placeholder-model` | Model name |
| `LOG_LEVEL` | `INFO` | Logging level (`DEBUG`/`INFO`/`WARNING`...) |
| `OUTPUT_PDF_PATH` | `sales_report.pdf` | Destination path for the final generated PDF report 

 |

```bash
export LLM_API_KEY="sk-..."
export LOG_LEVEL=DEBUG
export OUTPUT_PDF_PATH="reports/final_report.pdf"
python main.py

```

--- 

## 🧪 Development

```bash
pytest                    # run the entire test suite
ruff check .              # lint
ruff format .             # auto-format code
mypy src                  # type check

```

Before opening a Pull Request, make sure all 4 commands above pass (green).

## 🙏 Acknowledgements

* **Mentorship, project architecture and README template:** Khuong Vo
* **Implementation:** Kim ([@Kimprovise](https://github.com/Kimprovise)): data preparation, pricing analytics, price tiering, LLM integration, PDF reporting and tests
* **Data:** Scraped from Zara Australia's website by my mentor (May 2026)