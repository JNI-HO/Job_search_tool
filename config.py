# ============================================================
# config.py — 所有設定集中在這裡，方便未來修改
# ============================================================
# 學習重點：把設定和程式邏輯分開是好習慣，
# 未來要改關鍵字或加新公司，只需改這個檔案

# --- 你的求職關鍵字 ---
SEARCH_KEYWORDS = [
    "GIS Analyst",
    "GIS Specialist",
    "Geospatial Analyst",
    "Geospatial Data Scientist",
    "GIS Engineer",
    "Spatial Data Analyst",
    "Remote Sensing Analyst",
    "GIS Developer",
]

# --- 地點偏好（留空 = 全美） ---
LOCATIONS = [
    "United States",
    "Remote",
]

# --- 你特別感興趣的目標公司 ---
TARGET_COMPANIES = [
    "Jacobs",
    "Arcadis",
    "WSP",
    "Tetra Tech",
    "Ricondo",
    "Alabama Power",
    "Dominion Energy",
    "American Water",
    "V3 Companies",
    "McKim & Creed",
    "Ardurra",
    "LJA Engineering",
    "AECOM",
    "Burns & McDonnell",
    "HDR",
    "Michael Baker International",
    "Kimley-Horn",
    "Stantec",
]

# --- 要排除的關鍵字（你說不投的） ---
EXCLUDE_KEYWORDS = [
    "oil and gas",
    "pipeline operator",
    "security clearance",
    "top secret",
    "PE license",
    "professional engineer",
    "Canada",
    "TypeScript",
    "JavaScript developer",
]

# --- 你的核心技能（用來評分 JD 的相符度） ---
YOUR_SKILLS = [
    # 核心 GIS
    "ArcGIS Pro", "ArcGIS Online", "QGIS", "ENVI",
    "ArcGIS Dashboards", "StoryMaps", "Field Maps", "Survey123",
    # 程式
    "Python", "arcpy", "pandas", "geopandas", "R", "SQL",
    # 分析
    "spatial analysis", "geoprocessing", "geodatabase",
    "remote sensing", "satellite imagery",
    # 其他
    "AutoCAD", "cartography", "data visualization",
    "StoryMap", "web map",
]

# --- 資料輸出路徑 ---
DATA_FILE = "data/jobs.json"
OUTPUT_HTML = "output/index.html"

# --- 更新頻率說明（給你參考，實際排程用 cron 或 Task Scheduler） ---
# 建議：每天早上 8 點跑一次
# Mac/Linux cron: 0 8 * * * cd /path/to/job_tracker && python main.py
# Windows: 用 Task Scheduler 設定
