# ============================================================
# report.py — 生成美觀的 HTML 求職追蹤頁面
# ============================================================

import json
import os
from datetime import datetime
from typing import List
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import Job
import config


def generate_html(jobs: List[Job], last_updated: str = "") -> str:
    """把職缺列表轉成完整的 HTML 頁面"""
    
    # 統計數字
    total = len(jobs)
    active_jobs = [j for j in jobs if not j.is_excluded]
    target_co_jobs = [j for j in active_jobs if j.is_target_company]
    high_match = [j for j in active_jobs if j.match_score >= 70]
    new_today = [j for j in active_jobs if j.fetched_date == datetime.now().strftime("%Y-%m-%d")]
    
    # 生成每個 Job Card 的 HTML
    job_cards_html = ""
    for job in jobs:
        job_cards_html += _job_card(job)
    
    html = f"""<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Jenny's GIS Job Tracker</title>
<style>
  :root {{
    --bg: #0f1117;
    --surface: #1a1d2e;
    --surface2: #242740;
    --border: #2e3250;
    --accent: #6c8fff;
    --accent2: #a78bfa;
    --green: #34d399;
    --yellow: #fbbf24;
    --red: #f87171;
    --text: #e2e8f0;
    --text-dim: #8892b0;
    --tag-bg: #1e2a4a;
  }}
  
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  
  body {{
    background: var(--bg);
    color: var(--text);
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    min-height: 100vh;
    padding: 20px;
  }}
  
  /* ---- Header ---- */
  .header {{
    max-width: 1200px;
    margin: 0 auto 32px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 16px;
  }}
  .header h1 {{
    font-size: 1.6rem;
    font-weight: 700;
    background: linear-gradient(135deg, var(--accent), var(--accent2));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }}
  .last-updated {{
    color: var(--text-dim);
    font-size: 0.85rem;
  }}
  
  /* ---- Stats Bar ---- */
  .stats {{
    max-width: 1200px;
    margin: 0 auto 24px;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 12px;
  }}
  .stat-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
    text-align: center;
  }}
  .stat-num {{
    font-size: 2rem;
    font-weight: 700;
    color: var(--accent);
    line-height: 1;
  }}
  .stat-label {{ color: var(--text-dim); font-size: 0.8rem; margin-top: 4px; }}
  
  /* ---- Filters ---- */
  .filters {{
    max-width: 1200px;
    margin: 0 auto 24px;
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
  }}
  .filter-btn {{
    padding: 6px 14px;
    border-radius: 20px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text-dim);
    cursor: pointer;
    font-size: 0.85rem;
    transition: all 0.2s;
  }}
  .filter-btn:hover, .filter-btn.active {{
    background: var(--accent);
    color: white;
    border-color: var(--accent);
  }}
  .search-box {{
    flex: 1;
    min-width: 200px;
    padding: 8px 14px;
    border-radius: 20px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text);
    font-size: 0.9rem;
    outline: none;
  }}
  .search-box:focus {{ border-color: var(--accent); }}
  
  /* ---- Job Grid ---- */
  .jobs-grid {{
    max-width: 1200px;
    margin: 0 auto;
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
    gap: 16px;
  }}
  
  /* ---- Job Card ---- */
  .job-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 20px;
    transition: all 0.2s;
    position: relative;
    overflow: hidden;
  }}
  .job-card:hover {{
    border-color: var(--accent);
    transform: translateY(-2px);
    box-shadow: 0 8px 24px rgba(108, 143, 255, 0.15);
  }}
  .job-card.excluded {{
    opacity: 0.45;
    border-style: dashed;
  }}
  .job-card.target-company::before {{
    content: '⭐ Target';
    position: absolute;
    top: 12px;
    right: 12px;
    background: rgba(251, 191, 36, 0.15);
    color: var(--yellow);
    font-size: 0.7rem;
    padding: 3px 8px;
    border-radius: 10px;
    border: 1px solid rgba(251,191,36,0.3);
  }}
  
  .job-title {{
    font-size: 1rem;
    font-weight: 600;
    color: var(--text);
    margin-bottom: 4px;
    padding-right: 80px;
    line-height: 1.4;
  }}
  .job-company {{
    font-size: 0.9rem;
    color: var(--accent);
    font-weight: 500;
    margin-bottom: 6px;
  }}
  .job-meta {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 12px;
    font-size: 0.8rem;
    color: var(--text-dim);
  }}
  .job-meta span::before {{ margin-right: 3px; }}
  
  /* ---- Score Bar ---- */
  .score-row {{
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 12px;
  }}
  .score-bar-bg {{
    flex: 1;
    height: 6px;
    background: var(--border);
    border-radius: 3px;
    overflow: hidden;
  }}
  .score-bar-fill {{
    height: 100%;
    border-radius: 3px;
    transition: width 0.6s ease;
  }}
  .score-label {{ font-size: 0.8rem; color: var(--text-dim); white-space: nowrap; }}
  .score-num {{ font-size: 0.85rem; font-weight: 700; }}
  
  /* ---- Skill Tags ---- */
  .skill-section {{ margin-bottom: 12px; }}
  .skill-section-title {{ font-size: 0.75rem; color: var(--text-dim); margin-bottom: 6px; }}
  .tags {{ display: flex; flex-wrap: wrap; gap: 5px; }}
  .tag {{
    font-size: 0.72rem;
    padding: 3px 8px;
    border-radius: 6px;
    background: var(--tag-bg);
    color: var(--accent);
    border: 1px solid rgba(108,143,255,0.2);
  }}
  .tag.missing {{
    background: rgba(248, 113, 113, 0.1);
    color: var(--red);
    border-color: rgba(248,113,113,0.2);
  }}
  .tag.new-skill {{
    background: rgba(52, 211, 153, 0.1);
    color: var(--green);
    border-color: rgba(52,211,153,0.2);
  }}
  
  /* ---- AI Summary ---- */
  .ai-summary {{
    background: rgba(108, 143, 255, 0.06);
    border: 1px solid rgba(108, 143, 255, 0.2);
    border-radius: 8px;
    padding: 12px;
    font-size: 0.82rem;
    line-height: 1.6;
    color: var(--text-dim);
    margin-bottom: 12px;
    white-space: pre-wrap;
  }}
  .ai-label {{
    font-size: 0.7rem;
    color: var(--accent2);
    font-weight: 600;
    margin-bottom: 6px;
    letter-spacing: 0.05em;
  }}
  
  /* ---- Card Footer ---- */
  .card-footer {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }}
  .source-badge {{
    font-size: 0.7rem;
    color: var(--text-dim);
    background: var(--surface2);
    padding: 3px 8px;
    border-radius: 6px;
  }}
  .apply-btn {{
    text-decoration: none;
    background: linear-gradient(135deg, var(--accent), var(--accent2));
    color: white;
    padding: 7px 16px;
    border-radius: 8px;
    font-size: 0.82rem;
    font-weight: 600;
    transition: opacity 0.2s;
  }}
  .apply-btn:hover {{ opacity: 0.85; }}
  
  .excluded-badge {{
    font-size: 0.72rem;
    background: rgba(248, 113, 113, 0.1);
    color: var(--red);
    padding: 3px 8px;
    border-radius: 6px;
    border: 1px solid rgba(248,113,113,0.2);
  }}
  
  .no-results {{
    max-width: 1200px;
    margin: 60px auto;
    text-align: center;
    color: var(--text-dim);
    display: none;
  }}
  
  .salary-text {{
    color: var(--green);
    font-weight: 500;
  }}
</style>
</head>
<body>

<div class="header">
  <div>
    <h1>🗺️ Jenny's GIS Job Tracker</h1>
    <div class="last-updated">Last updated: {last_updated or datetime.now().strftime("%Y-%m-%d %H:%M")}</div>
  </div>
</div>

<!-- Stats -->
<div class="stats">
  <div class="stat-card">
    <div class="stat-num">{total}</div>
    <div class="stat-label">Total Jobs</div>
  </div>
  <div class="stat-card">
    <div class="stat-num" style="color:var(--green)">{len(active_jobs)}</div>
    <div class="stat-label">Active (不含排除)</div>
  </div>
  <div class="stat-card">
    <div class="stat-num" style="color:var(--yellow)">{len(target_co_jobs)}</div>
    <div class="stat-label">目標公司</div>
  </div>
  <div class="stat-card">
    <div class="stat-num" style="color:var(--accent2)">{len(high_match)}</div>
    <div class="stat-label">高相符度 (≥70)</div>
  </div>
  <div class="stat-card">
    <div class="stat-num" style="color:var(--accent)">{len(new_today)}</div>
    <div class="stat-label">今日新增</div>
  </div>
</div>

<!-- Filters -->
<div class="filters">
  <input class="search-box" id="searchBox" placeholder="🔍 搜尋職位、公司、地點..." oninput="filterJobs()">
  <button class="filter-btn active" onclick="setFilter('all', this)">全部</button>
  <button class="filter-btn" onclick="setFilter('target', this)">⭐ 目標公司</button>
  <button class="filter-btn" onclick="setFilter('high-match', this)">🎯 高相符</button>
  <button class="filter-btn" onclick="setFilter('new-today', this)">🆕 今日新增</button>
  <button class="filter-btn" onclick="setFilter('has-ai', this)">🤖 有 AI 分析</button>
  <button class="filter-btn" onclick="setFilter('excluded', this)">🚫 排除項目</button>
</div>

<!-- Jobs Grid -->
<div class="jobs-grid" id="jobsGrid">
{job_cards_html}
</div>

<div class="no-results" id="noResults">
  <div style="font-size:2rem; margin-bottom:8px">🔍</div>
  <div>找不到符合條件的職缺</div>
</div>

<script>
let currentFilter = 'all';

function setFilter(filter, btn) {{
  currentFilter = filter;
  document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  filterJobs();
}}

function filterJobs() {{
  const query = document.getElementById('searchBox').value.toLowerCase();
  const cards = document.querySelectorAll('.job-card');
  let visible = 0;
  
  cards.forEach(card => {{
    const text = card.textContent.toLowerCase();
    const matchSearch = !query || text.includes(query);
    
    let matchFilter = true;
    if (currentFilter === 'target') matchFilter = card.dataset.target === 'true';
    if (currentFilter === 'high-match') matchFilter = parseFloat(card.dataset.score) >= 70;
    if (currentFilter === 'new-today') matchFilter = card.dataset.newtoday === 'true';
    if (currentFilter === 'has-ai') matchFilter = card.dataset.hasai === 'true';
    if (currentFilter === 'excluded') matchFilter = card.dataset.excluded === 'true';
    else if (currentFilter !== 'all') {{
      // 預設隱藏排除項目
      if (card.dataset.excluded === 'true' && currentFilter === 'all') matchFilter = false;
    }}
    
    // 預設情況下隱藏排除項目
    if (currentFilter === 'all' && card.dataset.excluded === 'true') matchFilter = false;
    
    const show = matchSearch && matchFilter;
    card.style.display = show ? '' : 'none';
    if (show) visible++;
  }});
  
  document.getElementById('noResults').style.display = visible === 0 ? 'block' : 'none';
}}

// 頁面載入時執行一次，隱藏排除項目
filterJobs();
</script>
</body>
</html>"""
    
    return html


def _score_color(score: float) -> str:
    if score >= 75:
        return "#34d399"  # green
    elif score >= 55:
        return "#fbbf24"  # yellow
    else:
        return "#f87171"  # red


def _job_card(job: Job) -> str:
    """生成單一 Job Card 的 HTML"""
    score_color = _score_color(job.match_score)
    score_width = f"{job.match_score}%"
    
    today = datetime.now().strftime("%Y-%m-%d")
    is_new_today = job.fetched_date == today
    
    # 薪資顯示
    salary_html = ""
    if job.salary_text:
        salary_html = f'<span class="salary-text">💰 {job.salary_text}</span>'
    elif job.salary_min and job.salary_max:
        salary_html = f'<span class="salary-text">💰 ${job.salary_min:,.0f}–${job.salary_max:,.0f}</span>'
    
    # 技能 tags
    matched_tags = "".join(f'<span class="tag">{s}</span>' for s in job.matched_skills[:8])
    missing_tags = "".join(f'<span class="tag missing">{s}</span>' for s in job.missing_skills[:4])
    
    skill_html = ""
    if matched_tags:
        skill_html += f"""
        <div class="skill-section">
          <div class="skill-section-title">✅ 你具備的技能</div>
          <div class="tags">{matched_tags}</div>
        </div>"""
    if missing_tags:
        skill_html += f"""
        <div class="skill-section">
          <div class="skill-section-title">📚 需補強的技能</div>
          <div class="tags">{missing_tags}</div>
        </div>"""
    
    # AI 分析
    ai_html = ""
    if job.ai_summary:
        ai_html = f"""
        <div class="ai-label">🤖 AI 分析</div>
        <div class="ai-summary">{job.ai_summary}</div>"""
    
    # 排除徽章
    excluded_html = '<span class="excluded-badge">🚫 已排除</span>' if job.is_excluded else ""
    
    # 新增標記
    new_badge = '<span class="tag new-skill">🆕 New</span>' if is_new_today else ""
    
    card_classes = "job-card"
    if job.is_excluded:
        card_classes += " excluded"
    if job.is_target_company:
        card_classes += " target-company"
    
    # 安全處理描述（避免 HTML injection）
    desc_preview = job.description[:200].replace('<', '&lt;').replace('>', '&gt;') if job.description else "No description available."
    
    return f"""
<div class="{card_classes}"
     data-target="{str(job.is_target_company).lower()}"
     data-score="{job.match_score}"
     data-excluded="{str(job.is_excluded).lower()}"
     data-newtoday="{str(is_new_today).lower()}"
     data-hasai="{str(bool(job.ai_summary)).lower()}">
  
  <div class="job-title">{job.title} {new_badge}</div>
  <div class="job-company">{job.company}</div>
  <div class="job-meta">
    <span>📍 {job.location or 'Location not listed'}</span>
    {salary_html}
    <span>📅 {job.posted_date or 'Date unknown'}</span>
    <span>🔗 {job.source}</span>
  </div>
  
  <div class="score-row">
    <span class="score-label">相符度</span>
    <div class="score-bar-bg">
      <div class="score-bar-fill" style="width:{score_width}; background:{score_color}"></div>
    </div>
    <span class="score-num" style="color:{score_color}">{job.match_score:.0f}</span>
  </div>
  
  {skill_html}
  {ai_html}
  
  <p style="font-size:0.78rem; color:#64748b; margin-bottom:12px; line-height:1.5">
    {desc_preview}{'...' if len(job.description) > 200 else ''}
  </p>
  
  <div class="card-footer">
    <div style="display:flex;gap:6px;align-items:center">
      <span class="source-badge">{job.source}</span>
      {excluded_html}
    </div>
    <a class="apply-btn" href="{job.url}" target="_blank">查看職缺 →</a>
  </div>
</div>"""


def save_html(jobs: List[Job], last_updated: str = "") -> str:
    """生成並儲存 HTML 檔案，回傳檔案路徑"""
    os.makedirs(os.path.dirname(config.OUTPUT_HTML), exist_ok=True)
    
    html = generate_html(jobs, last_updated)
    with open(config.OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    
    print(f"✅ HTML 報告已生成：{config.OUTPUT_HTML}")
    return config.OUTPUT_HTML
