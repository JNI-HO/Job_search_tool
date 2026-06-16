# ============================================================
# storage.py — 讀寫職缺資料（用 JSON 檔案做輕量資料庫）
# ============================================================
# 學習重點：
# 1. JSON 是最簡單的資料持久化方式，適合小型專案
# 2. 去重邏輯：避免重複儲存同一職缺
# 3. 如果未來資料量大，可以換成 SQLite 或 PostgreSQL

import json
import os
from datetime import datetime
from typing import List, Set
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import Job
import config


def load_existing_jobs() -> tuple[List[Job], Set[str]]:
    """
    讀取已存的職缺資料
    回傳：(所有職缺列表, 所有ID的集合)
    ID集合用來快速判斷是否重複（O(1) 查找，比列表快）
    """
    if not os.path.exists(config.DATA_FILE):
        return [], set()
    
    try:
        with open(config.DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        jobs = [Job.from_dict(d) for d in data.get("jobs", [])]
        ids = {job.id for job in jobs}  # set comprehension
        return jobs, ids
    
    except (json.JSONDecodeError, KeyError) as e:
        print(f"⚠️  讀取資料失敗，重新開始: {e}")
        return [], set()


def save_jobs(jobs: List[Job]) -> None:
    """
    儲存所有職缺到 JSON 檔案
    會依照 match_score 降序排列，高分排前面
    """
    # 確保資料夾存在
    os.makedirs(os.path.dirname(config.DATA_FILE), exist_ok=True)
    
    # 排序：未排除 + 高分排前面
    sorted_jobs = sorted(
        jobs,
        key=lambda j: (not j.is_excluded, j.is_target_company, j.match_score),
        reverse=True
    )
    
    output = {
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "total_count": len(jobs),
        "jobs": [job.to_dict() for job in sorted_jobs]
    }
    
    with open(config.DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 已儲存 {len(jobs)} 筆職缺到 {config.DATA_FILE}")


def merge_jobs(existing: List[Job], new_jobs: List[Job], existing_ids: Set[str]) -> tuple[List[Job], int]:
    """
    合併新舊職缺，去除重複
    回傳：(合併後的列表, 新增筆數)
    """
    added = 0
    for job in new_jobs:
        if job.id not in existing_ids:
            existing.append(job)
            existing_ids.add(job.id)
            added += 1
    
    # 只保留最近 30 天的資料（避免無限增長）
    cutoff = 30
    today = datetime.now()
    
    filtered = []
    for job in existing:
        if job.fetched_date:
            try:
                fetched = datetime.strptime(job.fetched_date, "%Y-%m-%d")
                if (today - fetched).days <= cutoff:
                    filtered.append(job)
            except:
                filtered.append(job)
        else:
            filtered.append(job)
    
    return filtered, added
