# ============================================================
# scrapers/fetchers.py — 從各平台抓取職缺資料
# ============================================================
# 學習重點：
# 1. requests 是 Python 最常用的 HTTP 函式庫
# 2. API 呼叫 vs 網頁爬蟲 的差別：API 是官方提供的介面，穩定且合法
# 3. feedparser 處理 RSS/Atom feed（很多求職板都有提供）
# 4. 每個 fetcher 都回傳 List[Job]，統一介面

import requests
import feedparser
import hashlib
import time
import re
from datetime import datetime
from typing import List, Optional
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import Job
import config


def make_job_id(company: str, title: str, url: str) -> str:
    """
    產生唯一 ID，用 MD5 hash
    學習重點：hash 可以把任意長度的字串轉成固定長度的指紋
    """
    raw = f"{company}_{title}_{url}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


# ============================================================
# 1. ADZUNA API（免費，需要申請 API key）
# ============================================================
# 申請網址：https://developer.adzuna.com/
# 免費方案：每天 250 次呼叫，足夠每日更新

class AdzunaFetcher:
    """
    Adzuna 聚合了 Indeed、Monster 等多個平台的職缺
    是目前免費 API 中覆蓋率最高的選擇
    """
    BASE_URL = "https://api.adzuna.com/v1/api/jobs/us/search/{page}"
    
    def __init__(self, app_id: str, api_key: str):
        self.app_id = app_id
        self.api_key = api_key
    
    def fetch(self, keyword: str, max_pages: int = 2) -> List[Job]:
        jobs = []
        
        for page in range(1, max_pages + 1):
            url = self.BASE_URL.format(page=page)
            params = {
                "app_id": self.app_id,
                "app_key": self.api_key,
                "results_per_page": 20,
                "what": keyword,
                "where": "United States",
                "content-type": "application/json",
                "sort_by": "date",          # 最新的排前面
                "max_days_old": 7,          # 只抓最近 7 天
            }
            
            try:
                # requests.get() 發送 HTTP GET 請求，就像你在瀏覽器打網址
                response = requests.get(url, params=params, timeout=10)
                
                # 狀態碼 200 = 成功；4xx = 你的問題；5xx = 伺服器問題
                response.raise_for_status()
                data = response.json()  # 把 JSON 字串解析成 Python dict
                
                results = data.get("results", [])
                if not results:
                    break  # 沒資料了，不用繼續翻頁
                    
                for item in results:
                    job = self._parse_item(item, keyword)
                    if job:
                        jobs.append(job)
                
                # 禮貌性暫停，避免被封鎖
                time.sleep(0.5)
                
            except requests.RequestException as e:
                print(f"  [Adzuna] 抓取失敗 ({keyword}, p{page}): {e}")
                break
        
        return jobs
    
    def _parse_item(self, item: dict, keyword: str) -> Optional[Job]:
        """把 Adzuna 的資料格式轉成我們的 Job 格式"""
        try:
            # .get() 比直接用 [] 安全，找不到 key 時回傳 None 而非報錯
            title = item.get("title", "")
            company = item.get("company", {}).get("display_name", "Unknown")
            location_data = item.get("location", {})
            location = location_data.get("display_name", "")
            url = item.get("redirect_url", "")
            description = item.get("description", "")
            
            # 薪資資訊
            salary_min = item.get("salary_min")
            salary_max = item.get("salary_max")
            
            # 日期處理
            created = item.get("created", "")
            if created:
                try:
                    dt = datetime.strptime(created[:10], "%Y-%m-%d")
                    posted_date = dt.strftime("%Y-%m-%d")
                except:
                    posted_date = created[:10]
            else:
                posted_date = ""
            
            return Job(
                id=make_job_id(company, title, url),
                title=title,
                company=company,
                location=location,
                url=url,
                source="Adzuna",
                description=description,
                salary_min=salary_min,
                salary_max=salary_max,
                posted_date=posted_date,
            )
        except Exception as e:
            print(f"  [Adzuna] 解析失敗: {e}")
            return None


# ============================================================
# 2. USAJobs API（完全免費，政府職位，需要申請帳號）
# ============================================================
# 申請網址：https://developer.usajobs.gov/
# 很適合你：LA County 那類政府 GIS 職位都在這裡

class USAJobsFetcher:
    """
    USAJobs 是美國聯邦政府的官方求職平台
    有完整的免費 API，對政府 GIS 職位來說是必看的來源
    """
    BASE_URL = "https://data.usajobs.gov/api/search"
    
    def __init__(self, email: str, api_key: str):
        # USAJobs 用 email + API key 做身份驗證
        self.headers = {
            "Host": "data.usajobs.gov",
            "User-Agent": email,
            "Authorization-Key": api_key,
        }
    
    def fetch(self, keyword: str) -> List[Job]:
        jobs = []
        params = {
            "Keyword": keyword,
            "CountrySubDivisionCode": "US",
            "DatePosted": 7,        # 最近 7 天
            "ResultsPerPage": 25,
            "SortField": "OpenDate",
            "SortDirection": "Desc",
        }
        
        try:
            response = requests.get(
                self.BASE_URL, 
                headers=self.headers, 
                params=params, 
                timeout=15
            )
            response.raise_for_status()
            data = response.json()
            
            items = data.get("SearchResult", {}).get("SearchResultItems", [])
            
            for item in items:
                job = self._parse_item(item)
                if job:
                    jobs.append(job)
                    
        except requests.RequestException as e:
            print(f"  [USAJobs] 抓取失敗 ({keyword}): {e}")
        
        return jobs
    
    def _parse_item(self, item: dict) -> Optional[Job]:
        """解析 USAJobs 的資料結構"""
        try:
            mv = item.get("MatchedObjectDescriptor", {})
            
            title = mv.get("PositionTitle", "")
            company = mv.get("OrganizationName", "")
            
            # 地點可能有多個
            locations = mv.get("PositionLocation", [])
            location = locations[0].get("LocationName", "") if locations else ""
            
            url = mv.get("PositionURI", "")
            
            # 薪資範圍
            remuneration = mv.get("PositionRemuneration", [{}])
            salary_info = remuneration[0] if remuneration else {}
            salary_min = salary_info.get("MinimumRange")
            salary_max = salary_info.get("MaximumRange")
            salary_text = f"${salary_min} - ${salary_max}" if salary_min else ""
            
            posted_date = mv.get("PublicationStartDate", "")[:10]
            
            # USAJobs 的描述在不同欄位
            qual = mv.get("QualificationSummary", "")
            duties = mv.get("UserArea", {}).get("Details", {}).get("MajorDuties", [])
            description = qual + "\n" + "\n".join(duties) if duties else qual
            
            return Job(
                id=make_job_id(company, title, url),
                title=title,
                company=company,
                location=location,
                url=url,
                source="USAJobs",
                description=description,
                salary_min=float(salary_min) if salary_min else None,
                salary_max=float(salary_max) if salary_max else None,
                salary_text=salary_text,
                posted_date=posted_date,
            )
        except Exception as e:
            print(f"  [USAJobs] 解析失敗: {e}")
            return None


# ============================================================
# 3. RSS Feed 抓取器（Indeed / SimplyHired）
# ============================================================
# 學習重點：RSS 是一種標準化的 XML 格式，很多平台都提供
# feedparser 幫你把 RSS XML 解析成 Python dict

class RSSFetcher:
    """
    透過 RSS Feed 抓取職缺
    Indeed 有提供 RSS，雖然內容有限，但完全合法免費
    """
    
    def fetch_indeed_rss(self, keyword: str) -> List[Job]:
        """
        Indeed RSS Feed
        注意：RSS 只有摘要，沒有完整 JD，但可以知道職缺存在
        """
        jobs = []
        # Indeed 的 RSS URL 格式
        keyword_encoded = keyword.replace(" ", "+")
        url = f"https://www.indeed.com/rss?q={keyword_encoded}&l=United+States&sort=date&fromage=7"
        
        try:
            # feedparser 直接處理 RSS/Atom，比用 requests + XML 解析方便很多
            feed = feedparser.parse(url)
            
            for entry in feed.entries[:20]:  # 只取前 20 筆
                job = self._parse_indeed_entry(entry)
                if job:
                    jobs.append(job)
                    
        except Exception as e:
            print(f"  [Indeed RSS] 抓取失敗 ({keyword}): {e}")
        
        return jobs
    
    def _parse_indeed_entry(self, entry) -> Optional[Job]:
        try:
            title = entry.get("title", "")
            # Indeed RSS title 格式通常是 "職稱 - 公司名稱"
            if " - " in title:
                parts = title.rsplit(" - ", 1)
                job_title = parts[0].strip()
                company = parts[1].strip() if len(parts) > 1 else "Unknown"
            else:
                job_title = title
                company = "Unknown"
            
            url = entry.get("link", "")
            description = entry.get("summary", "")
            
            # 清除 HTML 標籤
            description = re.sub(r'<[^>]+>', ' ', description)
            description = re.sub(r'\s+', ' ', description).strip()
            
            location = entry.get("location", "")
            if not location:
                # 嘗試從 tags 取地點
                tags = entry.get("tags", [])
                for tag in tags:
                    if hasattr(tag, 'label') and tag.label:
                        location = tag.label
                        break
            
            published = entry.get("published", "")
            
            return Job(
                id=make_job_id(company, job_title, url),
                title=job_title,
                company=company,
                location=location,
                url=url,
                source="Indeed RSS",
                description=description,
                posted_date=published[:10] if published else "",
            )
        except Exception as e:
            print(f"  [Indeed RSS] 解析失敗: {e}")
            return None


# ============================================================
# 4. 目標公司官網爬蟲（以 Jacobs 為例）
# ============================================================
# 學習重點：BeautifulSoup 解析 HTML，找到特定元素
# 每個公司的 HTML 結構不同，需要個別設定

from bs4 import BeautifulSoup

class CompanyCareerFetcher:
    """
    直接爬目標公司的 Careers 頁面
    好處：最快獲得新職缺，可能比 Adzuna 還早
    挑戰：每個公司 HTML 結構不同，維護成本高
    """
    
    COMPANY_CONFIGS = {
        # 格式：公司名 -> {url, 搜尋參數, HTML選擇器}
        "Jacobs": {
            "search_url": "https://careers.jacobs.com/en_US/careers/SearchJobs/GIS?3_56_3=GIS",
            "job_selector": "article.article--result",
            "title_selector": "h2 a",
            "location_selector": ".job-location",
        },
        # 你可以繼續新增其他公司...
    }
    
    HEADERS = {
        # 模擬瀏覽器，避免被直接拒絕
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.9",
    }
    
    def fetch_company(self, company_name: str) -> List[Job]:
        """爬取特定公司的職缺頁面"""
        cfg = self.COMPANY_CONFIGS.get(company_name)
        if not cfg:
            return []
        
        jobs = []
        try:
            response = requests.get(
                cfg["search_url"], 
                headers=self.HEADERS, 
                timeout=15
            )
            response.raise_for_status()
            
            # BeautifulSoup 把 HTML 字串變成可以用程式操作的物件
            soup = BeautifulSoup(response.text, "html.parser")
            
            # CSS selector 找元素，跟前端一樣的語法
            job_elements = soup.select(cfg.get("job_selector", ""))
            
            for el in job_elements[:10]:
                title_el = el.select_one(cfg.get("title_selector", ""))
                loc_el = el.select_one(cfg.get("location_selector", ""))
                
                if not title_el:
                    continue
                    
                title = title_el.get_text(strip=True)
                url = title_el.get("href", "")
                if url and not url.startswith("http"):
                    url = "https://careers.jacobs.com" + url
                location = loc_el.get_text(strip=True) if loc_el else ""
                
                jobs.append(Job(
                    id=make_job_id(company_name, title, url),
                    title=title,
                    company=company_name,
                    location=location,
                    url=url,
                    source=f"{company_name} Careers",
                    is_target_company=True,
                ))
            
            time.sleep(1)  # 禮貌暫停
            
        except Exception as e:
            print(f"  [{company_name}] 爬取失敗: {e}")
        
        return jobs
