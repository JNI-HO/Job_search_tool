# 🗺️ Jenny's GIS Job Tracker

每天自動抓取最新 GIS 職缺，分析技能相符度，生成求職追蹤網頁。

---

## 🚀 快速開始（5 分鐘）

### 1. 安裝 Python 套件
```bash
pip install requests beautifulsoup4 feedparser anthropic python-dateutil
```

### 2. 先用 Demo 模式試試看
```bash
python main.py --demo
```
然後在瀏覽器打開 `output/index.html`

---

## 🔑 申請免費 API Keys（強烈建議）

### Adzuna（聚合多個求職平台，最重要）
1. 前往 https://developer.adzuna.com/ 點 "Sign Up"
2. 免費方案每天 250 次呼叫，夠用
3. 拿到 App ID 和 API Key 後：

```bash
# Mac/Linux
export ADZUNA_APP_ID="你的_app_id"
export ADZUNA_API_KEY="你的_api_key"

# Windows
set ADZUNA_APP_ID=你的_app_id
set ADZUNA_API_KEY=你的_api_key
```

### USAJobs（美國政府職位，LA County 之類都在這）
1. 前往 https://developer.usajobs.gov/ 申請帳號
2. Email 驗證後即可使用
3. 設定環境變數：

```bash
export USAJOBS_EMAIL="jjho@umich.edu"
export USAJOBS_API_KEY="你的_api_key"
```

### Anthropic（Claude AI 深度分析，可選）
1. 前往 https://console.anthropic.com/
2. 新帳號有免費額度

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

---

## 📅 設定每日自動更新

### Mac/Linux (cron)
```bash
# 打開 cron 設定
crontab -e

# 加入這行（每天早上 8:30 執行）
30 8 * * * cd /path/to/job_tracker && python main.py >> logs/daily.log 2>&1
```

### Windows (Task Scheduler)
1. 搜尋「工作排程器」→ 建立基本工作
2. 觸發程序：每天 → 08:30
3. 動作：執行程式 → `python`
4. 引數：`main.py`
5. 開始位置：`C:\path\to\job_tracker`

---

## 📁 專案結構

```
job_tracker/
├── main.py          ← 主程式入口（從這裡開始看）
├── config.py        ← 所有設定（關鍵字、目標公司、技能）
├── models.py        ← 職缺資料結構
├── analyzer.py      ← 技能相符度分析 + Claude AI 分析
├── storage.py       ← 資料讀寫（JSON 格式）
├── report.py        ← 生成 HTML 報告
├── scrapers/
│   └── fetchers.py  ← 各平台抓取邏輯
├── data/
│   └── jobs.json    ← 儲存的職缺資料
└── output/
    └── index.html   ← 生成的網頁（用瀏覽器打開）
```

---

## 🎛️ 使用方式

```bash
# 完整執行（需要 API keys）
python main.py

# Demo 模式（不需要 API keys，先看看效果）
python main.py --demo

# 只重新生成 HTML（不重新抓資料）
python main.py --html-only

# 跳過 AI 分析（省 API 費用）
python main.py --no-ai
```

---

## ✏️ 常見自訂

### 新增搜尋關鍵字
打開 `config.py`，在 `SEARCH_KEYWORDS` 加入新詞：
```python
SEARCH_KEYWORDS = [
    "GIS Analyst",
    "Remote Sensing Analyst",  ← 新增這行
    ...
]
```

### 新增目標公司
在 `TARGET_COMPANIES` 加入：
```python
TARGET_COMPANIES = [
    "Jacobs",
    "Blue Marble Geographics",  ← 新增
    ...
]
```

### 新增你學到的技能
在 `YOUR_SKILLS` 加入：
```python
YOUR_SKILLS = [
    "ArcGIS Pro",
    "PostGIS",  ← 學會之後加進來
    ...
]
```

---

## 🧠 學習路徑

建議按這個順序理解程式碼：
1. `config.py` — 了解設定結構
2. `models.py` — 了解資料結構（dataclass）
3. `storage.py` — 了解 JSON 讀寫
4. `scrapers/fetchers.py` — 了解 HTTP 請求和 API 呼叫
5. `analyzer.py` — 了解文字處理和評分邏輯
6. `report.py` — 了解 HTML 生成
7. `main.py` — 了解整體流程串接
