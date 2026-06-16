#!/usr/bin/env python3
# ============================================================
# main.py — 主程式入口
# ============================================================
# 使用方式：
#   python main.py              → 完整執行（需要 API keys）
#   python main.py --demo       → 用假資料展示（不需要 API keys）
#   python main.py --html-only  → 只重新生成 HTML，不抓新資料
#
# 學習重點：
# 1. argparse 處理命令列參數
# 2. 程式的整體流程設計（抓取 → 分析 → 存檔 → 輸出）
# 3. 如何用環境變數安全存放 API key

import argparse
import os
import sys
from datetime import datetime

# 把當前目錄加入 Python 路徑
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
from models import Job
from analyzer import batch_analyze
from storage import load_existing_jobs, save_jobs, merge_jobs
from report import save_html


def get_api_keys():
    """
    從環境變數讀取 API keys
    學習重點：永遠不要把 API key 寫在程式碼裡！
    用環境變數或 .env 檔案管理密鑰
    
    設定方式：
    Mac/Linux: export ADZUNA_APP_ID="your_id"
    Windows:   set ADZUNA_APP_ID=your_id
    
    或者建立 .env 檔案（需要安裝 python-dotenv）
    """
    return {
        "adzuna_app_id": os.environ.get("ADZUNA_APP_ID", ""),
        "adzuna_api_key": os.environ.get("ADZUNA_API_KEY", ""),
        "usajobs_email": os.environ.get("USAJOBS_EMAIL", ""),
        "usajobs_api_key": os.environ.get("USAJOBS_API_KEY", ""),
        "anthropic_api_key": os.environ.get("ANTHROPIC_API_KEY", ""),
    }


def fetch_all_jobs(keys: dict) -> list:
    """
    從所有來源抓取職缺
    學習重點：模組化設計，每個來源獨立，失敗不影響其他
    """
    from scrapers.fetchers import AdzunaFetcher, USAJobsFetcher, RSSFetcher, CompanyCareerFetcher
    
    all_new_jobs = []
    
    # --- 1. Adzuna（需要免費 API key） ---
    if keys["adzuna_app_id"] and keys["adzuna_api_key"]:
        print("\n📡 抓取 Adzuna...")
        adzuna = AdzunaFetcher(keys["adzuna_app_id"], keys["adzuna_api_key"])
        for keyword in config.SEARCH_KEYWORDS[:4]:  # 先抓前 4 個關鍵字
            print(f"  → {keyword}")
            jobs = adzuna.fetch(keyword)
            all_new_jobs.extend(jobs)
            print(f"    找到 {len(jobs)} 筆")
    else:
        print("\n⚠️  Adzuna API key 未設定，跳過")
        print("   申請免費 key：https://developer.adzuna.com/")
    
    # --- 2. USAJobs（需要免費帳號） ---
    if keys["usajobs_email"] and keys["usajobs_api_key"]:
        print("\n📡 抓取 USAJobs...")
        usajobs = USAJobsFetcher(keys["usajobs_email"], keys["usajobs_api_key"])
        for keyword in ["GIS Analyst", "Geospatial Analyst", "GIS Specialist"]:
            print(f"  → {keyword}")
            jobs = usajobs.fetch(keyword)
            all_new_jobs.extend(jobs)
            print(f"    找到 {len(jobs)} 筆")
    else:
        print("\n⚠️  USAJobs API 未設定，跳過")
        print("   申請方式：https://developer.usajobs.gov/")
    
    # --- 3. Indeed RSS（不需要 key） ---
    print("\n📡 抓取 Indeed RSS...")
    rss = RSSFetcher()
    for keyword in config.SEARCH_KEYWORDS[:3]:
        print(f"  → {keyword}")
        jobs = rss.fetch_indeed_rss(keyword)
        all_new_jobs.extend(jobs)
        print(f"    找到 {len(jobs)} 筆")
    
    # --- 4. 目標公司官網 ---
    print("\n📡 抓取目標公司官網...")
    company_fetcher = CompanyCareerFetcher()
    for company in ["Jacobs"]:  # 先從 Jacobs 開始
        print(f"  → {company}")
        jobs = company_fetcher.fetch_company(company)
        all_new_jobs.extend(jobs)
        print(f"    找到 {len(jobs)} 筆")
    
    return all_new_jobs


def create_demo_jobs() -> list:
    """
    建立示範資料，不需要任何 API key
    這讓你可以先看到 UI 效果，再去申請 API
    """
    demo_data = [
        {
            "id": "demo001", "title": "GIS Analyst", "company": "Jacobs",
            "location": "Denver, CO", "url": "https://careers.jacobs.com",
            "source": "Demo Data", "description": """
                We are looking for a GIS Analyst to join our infrastructure team.
                Requirements: ArcGIS Pro, ArcGIS Online, Python (arcpy), SQL, spatial analysis,
                geodatabase management. Experience with ArcGIS Dashboards and StoryMaps preferred.
                Bachelor's or Master's in GIS, Geography, or related field.
                Salary: $65,000 - $85,000 per year. Strong skills in geoprocessing workflows required.
            """,
            "salary_min": 65000, "salary_max": 85000, "posted_date": datetime.now().strftime("%Y-%m-%d"),
        },
        {
            "id": "demo002", "title": "Geospatial Data Scientist", "company": "Tetra Tech",
            "location": "Remote", "url": "https://www.tetratech.com/careers",
            "source": "Demo Data", "description": """
                Join our environmental science team as a Geospatial Data Scientist.
                Must have: Python, geopandas, ArcGIS Pro, remote sensing, satellite imagery analysis.
                Experience with ENVI, raster analysis, and R preferred.
                Work on climate change and water resources projects.
                MS in Geospatial Data Science, Geography, or Environmental Science required.
                Salary range: $72,000 - $95,000.
            """,
            "salary_min": 72000, "salary_max": 95000, "posted_date": datetime.now().strftime("%Y-%m-%d"),
        },
        {
            "id": "demo003", "title": "GIS Specialist – Utility Mapping", "company": "Alabama Power",
            "location": "Birmingham, AL", "url": "https://www.southerncompany.com/careers",
            "source": "Demo Data", "description": """
                Alabama Power seeks a GIS Specialist to support electric utility infrastructure mapping.
                Responsibilities: ArcGIS Pro geodatabase maintenance, spatial data quality assurance,
                automated Python/arcpy workflows, utility asset management.
                ArcGIS Online web map development required. Field Maps and Survey123 a plus.
                BS/MS in GIS or Engineering. 0-3 years experience welcome.
            """,
            "salary_min": 68000, "salary_max": 82000, "posted_date": datetime.now().strftime("%Y-%m-%d"),
        },
        {
            "id": "demo004", "title": "GIS Developer", "company": "WSP Global",
            "location": "Chicago, IL", "url": "https://www.wsp.com/careers",
            "source": "Demo Data", "description": """
                GIS Developer needed for transportation planning projects.
                Required: JavaScript, ArcGIS JavaScript API, TypeScript, Experience Builder,
                ArcGIS Enterprise Portal administration.
                Python, SQL, REST APIs. 3+ years experience required.
                This role requires strong JavaScript/TypeScript development background.
            """,
            "salary_min": 75000, "salary_max": 100000, "posted_date": datetime.now().strftime("%Y-%m-%d"),
        },
        {
            "id": "demo005", "title": "GIS Analyst – Water Resources", "company": "Arcadis",
            "location": "Austin, TX", "url": "https://www.arcadis.com/careers",
            "source": "Demo Data", "description": """
                Support water infrastructure projects with GIS analysis.
                Use ArcGIS Pro, ArcGIS Online, Python scripting (arcpy), SQL for spatial data analysis.
                Create cartographic products and interactive dashboards.
                Experience with StoryMaps for stakeholder communication.
                MS in GIS, Environmental Science, or related field preferred.
                Entry level to mid-level position. Salary: $67,000 - $88,000.
            """,
            "salary_min": 67000, "salary_max": 88000, "posted_date": datetime.now().strftime("%Y-%m-%d"),
        },
        {
            "id": "demo006", "title": "Airport GIS Specialist", "company": "Ricondo & Associates",
            "location": "Chicago, IL", "url": "https://www.ricondo.com/careers",
            "source": "Demo Data", "description": """
                Ricondo seeks a GIS Specialist to support aviation planning and airport master plans.
                Responsibilities include spatial data analysis for airfield planning, ArcGIS Pro mapping,
                AutoCAD drawing integration, geodatabase management.
                Python/arcpy for automation. R or SQL a plus.
                MS in GIS, Civil Engineering, or Aviation Planning preferred.
                Salary: $70,000 - $90,000.
            """,
            "salary_min": 70000, "salary_max": 90000, "posted_date": datetime.now().strftime("%Y-%m-%d"),
        },
        {
            "id": "demo007", "title": "Senior GIS Analyst – Oil & Gas", "company": "Pioneer Natural Resources",
            "location": "Midland, TX", "url": "https://careers.pioneerdrilling.com",
            "source": "Demo Data", "description": """
                Senior GIS Analyst needed for oil and gas pipeline operations.
                Manage pipeline GIS data, well locations, acreage tracking.
                ArcGIS Pro, ArcGIS Enterprise administration required.
                Oil and gas domain experience essential. PE license preferred.
            """,
            "salary_min": 90000, "salary_max": 120000, "posted_date": datetime.now().strftime("%Y-%m-%d"),
        },
        {
            "id": "demo008", "title": "GIS Analyst", "company": "LA County",
            "location": "Los Angeles, CA", "url": "https://lacounty.gov/careers",
            "source": "Demo Data", "description": """
                LA County Department of Public Works seeking GIS Analyst.
                ArcGIS Pro, ArcGIS Online, Python (arcpy), SQL, geoprocessing.
                Government GIS experience preferred. Civil service position.
                Salary: $72,000 - $97,000/yr. FEMA flood mapping knowledge a plus.
                ArcGIS Dashboards and cartographic skills required.
            """,
            "salary_min": 72000, "salary_max": 97000, "posted_date": datetime.now().strftime("%Y-%m-%d"),
        },
    ]
    
    jobs = []
    for d in demo_data:
        job = Job(**{k: v for k, v in d.items() if k in Job.__dataclass_fields__})
        jobs.append(job)
    
    return jobs


def main():
    parser = argparse.ArgumentParser(description="GIS Job Tracker")
    parser.add_argument("--demo", action="store_true", help="使用示範資料（不需要 API keys）")
    parser.add_argument("--html-only", action="store_true", help="只重新生成 HTML")
    parser.add_argument("--no-ai", action="store_true", help="跳過 AI 分析")
    args = parser.parse_args()
    
    print("=" * 50)
    print("🗺️  Jenny's GIS Job Tracker")
    print(f"   {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 50)
    
    keys = get_api_keys()
    
    # --- 讀取現有資料 ---
    existing_jobs, existing_ids = load_existing_jobs()
    print(f"\n📂 現有職缺：{len(existing_jobs)} 筆")
    
    if args.html_only:
        # 只重新生成 HTML
        print("\n🎨 只重新生成 HTML...")
        save_html(existing_jobs)
        return
    
    # --- 抓取新職缺 ---
    if args.demo:
        print("\n🎭 Demo 模式：使用示範資料")
        new_jobs = create_demo_jobs()
    else:
        new_jobs = fetch_all_jobs(keys)
    
    print(f"\n📥 本次抓取：{len(new_jobs)} 筆")
    
    # --- 分析職缺 ---
    print("\n🔍 分析職缺中...")
    
    anthropic_client = None
    if not args.no_ai and keys.get("anthropic_api_key"):
        try:
            import anthropic
            anthropic_client = anthropic.Anthropic(api_key=keys["anthropic_api_key"])
            print("  ✅ Claude AI 分析已啟用")
        except ImportError:
            print("  ⚠️  anthropic 套件未安裝：pip install anthropic")
    
    analyzed_jobs = batch_analyze(new_jobs, anthropic_client)
    
    # --- 合併 & 去重 ---
    all_jobs, added_count = merge_jobs(existing_jobs, analyzed_jobs, existing_ids)
    print(f"\n✨ 新增 {added_count} 筆職缺")
    print(f"   總計 {len(all_jobs)} 筆")
    
    # --- 儲存資料 ---
    save_jobs(all_jobs)
    
    # --- 生成 HTML ---
    print("\n🎨 生成 HTML 報告...")
    output_path = save_html(all_jobs, datetime.now().strftime("%Y-%m-%d %H:%M"))
    
    print(f"\n🎉 完成！請在瀏覽器打開：")
    print(f"   {os.path.abspath(output_path)}")
    print()
    
    # 統計摘要
    active = [j for j in all_jobs if not j.is_excluded]
    high_match = [j for j in active if j.match_score >= 70]
    print(f"📊 摘要：")
    print(f"   總職缺：{len(all_jobs)}")
    print(f"   有效（未排除）：{len(active)}")
    print(f"   高相符度（≥70）：{len(high_match)}")
    

if __name__ == "__main__":
    main()
