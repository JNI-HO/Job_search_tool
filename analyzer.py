# ============================================================
# analyzer.py — 分析職缺，計算技能相符度，呼叫 Claude AI
# ============================================================
# 學習重點：
# 1. 文字處理：把 JD 轉成有意義的資訊
# 2. 如何呼叫 Anthropic API（Claude）做 AI 分析
# 3. 評分邏輯的設計

import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import Job
import config


# ============================================================
# 1. 技能相符度分析（純 Python，不需要 API）
# ============================================================

# 一些常見 GIS 技能的別名對應
SKILL_ALIASES = {
    "ArcGIS": ["ArcGIS Pro", "ArcGIS Online", "ArcMap", "AGOL"],
    "Python": ["Python 3", "Python scripting", "Python programming"],
    "SQL": ["SQL Server", "PostgreSQL", "PostGIS", "T-SQL"],
    "Remote Sensing": ["remote sensing", "satellite imagery", "raster analysis", "ENVI"],
    "GIS": ["geographic information system", "geospatial", "geo-spatial"],
}

# 需要你留意的「高需求技能」（但你目前不擅長）
GROWTH_SKILLS = [
    "PostGIS", "FME", "Experience Builder", "ArcGIS Enterprise",
    "JavaScript", "TypeScript", "Power BI", "Tableau",
    "Machine Learning", "Deep Learning", "LiDAR",
    "drone", "UAV", "FAA Part 107",
    "ArcPy", "ModelBuilder",
]


def analyze_job(job: Job) -> Job:
    """
    分析一個職缺，填入 matched_skills, missing_skills, match_score
    輸入 Job 物件，回傳更新後的 Job 物件
    """
    text = (job.title + " " + job.description).lower()
    
    # --- 計算技能相符 ---
    matched = []
    for skill in config.YOUR_SKILLS:
        # 用 word boundary 避免 "R" 匹配到 "Router" 之類的問題
        pattern = r'\b' + re.escape(skill.lower()) + r'\b'
        if re.search(pattern, text):
            matched.append(skill)
    
    # --- 找出 JD 中你沒有的技能 ---
    missing = []
    for skill in GROWTH_SKILLS:
        pattern = r'\b' + re.escape(skill.lower()) + r'\b'
        if re.search(pattern, text) and skill not in matched:
            missing.append(skill)
    
    # --- 計算相符分數 ---
    # 基礎分：技能匹配
    skill_score = min(len(matched) / max(len(config.YOUR_SKILLS) * 0.4, 1), 1.0) * 60
    
    # 加分項：職稱關鍵字
    title_score = 0
    gis_title_keywords = ["gis", "geospatial", "spatial", "geography", "mapping"]
    for kw in gis_title_keywords:
        if kw in job.title.lower():
            title_score = 20
            break
    
    # 加分項：目標公司
    company_score = 10 if job.is_target_company else 0
    
    # 加分項：薪資在你的目標範圍
    salary_score = 0
    if job.salary_min and job.salary_min >= 65000:
        salary_score = 10
    
    total_score = min(skill_score + title_score + company_score + salary_score, 100)
    
    # --- 檢查排除關鍵字 ---
    is_excluded = any(
        excl.lower() in text 
        for excl in config.EXCLUDE_KEYWORDS
    )
    
    # --- 標記目標公司 ---
    is_target = any(
        company.lower() in job.company.lower() 
        for company in config.TARGET_COMPANIES
    )
    
    # 更新 job 物件
    job.matched_skills = matched
    job.missing_skills = missing
    job.match_score = round(total_score, 1)
    job.is_excluded = is_excluded
    job.is_target_company = is_target
    
    return job


def check_if_new_posting(job: Job, existing_ids: set) -> bool:
    """判斷是否為新職缺（過去沒看過的）"""
    return job.id not in existing_ids


# ============================================================
# 2. Claude AI 深度分析（需要 Anthropic API）
# ============================================================
# 學習重點：這段程式碼直接呼叫 Claude API
# 可以讓 AI 幫你分析每個 JD，給出更有洞察的建議

def ai_analyze_job(job: Job, anthropic_client) -> str:
    """
    呼叫 Claude API 分析這個職缺
    輸入：Job 物件 + Anthropic client
    輸出：AI 分析文字
    
    注意：這個函式會消耗 API token，建議只對高分職缺使用
    """
    if not job.description or len(job.description) < 100:
        return "職缺描述太短，無法進行詳細分析。"
    
    # 準備你的背景資料給 Claude（縮短版，省 token）
    candidate_profile = """
候選人背景：
- M.S. Geospatial Data Science, University of Michigan (2026)
- 技能：ArcGIS Pro/Online, Python (arcpy, pandas, geopandas), R, SQL, QGIS, ENVI
- 經驗：FedEx GIS Co-op（空間驗證、service area 分析、geodatabase 管理）
- 大湖冰蓋研究（StoryMaps、問卷分析）
- NADI System（GIS dashboard、電信基礎設施視覺化）
- 目標薪資：$70,000+/yr，無地點限制
"""
    
    prompt = f"""
你是一位求職顧問。請根據以下候選人背景和職缺描述，提供簡潔的繁體中文分析（約 150 字）：

{candidate_profile}

職缺：{job.title} @ {job.company}
地點：{job.location}

職缺描述：
{job.description[:2000]}  # 只取前 2000 字，節省 token

請分析：
1. **最關鍵的 2-3 個技能/要求**（你有 vs 你缺少的）
2. **申請這個職位的最大優勢**
3. **需要特別準備的 1 件事**（履歷調整或技能補強）
4. **整體建議**：強烈推薦申請 / 值得申請 / 謹慎評估

請用簡潔的條列式回答，不需要廢話。
"""
    
    try:
        message = anthropic_client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}]
        )
        return message.content[0].text
    except Exception as e:
        return f"AI 分析失敗：{e}"


def batch_analyze(jobs: list, anthropic_client=None, ai_threshold: float = 65.0) -> list:
    """
    批次分析所有職缺
    - 所有職缺都做技能分析
    - 只有高分職缺（>=threshold）才做 AI 分析（省 token）
    """
    analyzed = []
    ai_count = 0
    
    for job in jobs:
        # 基礎分析：所有職缺都做
        job = analyze_job(job)
        
        # AI 分析：只對高分且有完整描述的職缺
        if (anthropic_client 
            and job.match_score >= ai_threshold 
            and not job.is_excluded
            and job.description
            and ai_count < 10):  # 每次最多分析 10 個，控制成本
            
            print(f"  🤖 AI 分析中：{job.title} @ {job.company}...")
            job.ai_summary = ai_analyze_job(job, anthropic_client)
            ai_count += 1
        
        analyzed.append(job)
    
    return analyzed
