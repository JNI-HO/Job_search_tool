# ============================================================
# models.py — 定義「職缺」這個資料結構
# ============================================================
# 學習重點：用 dataclass 或 dict 統一資料格式，
# 讓來自不同來源的資料都長得一樣，後續處理更容易

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


@dataclass
class Job:
    """
    一個職缺的完整資料結構
    dataclass 會自動幫你生成 __init__, __repr__ 等方法
    """
    # --- 基本資訊 ---
    id: str                          # 唯一識別碼（避免重複）
    title: str                       # 職缺名稱
    company: str                     # 公司名稱
    location: str                    # 工作地點
    url: str                         # 原始連結
    source: str                      # 來源平台（Adzuna / USAJobs / 公司官網）
    
    # --- 詳細內容 ---
    description: str = ""            # 職缺描述全文
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_text: str = ""            # 原始薪資文字（有時比數字更有用）
    
    # --- 時間 ---
    posted_date: str = ""            # 發布日期
    fetched_date: str = field(       # 我們抓到這筆資料的時間
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d")
    )
    
    # --- 分析結果（由 analyzer.py 填入） ---
    matched_skills: list = field(default_factory=list)   # JD 裡有你會的技能
    missing_skills: list = field(default_factory=list)   # JD 裡你沒有的技能
    match_score: float = 0.0         # 相符度分數 0-100
    is_target_company: bool = False  # 是否為你的目標公司
    is_excluded: bool = False        # 是否命中排除關鍵字
    ai_summary: str = ""             # Claude AI 分析摘要
    
    def to_dict(self):
        """轉成 dict，方便存成 JSON"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, d: dict):
        """從 dict 還原（讀取 JSON 時使用）"""
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
