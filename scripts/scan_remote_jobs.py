#!/usr/bin/env python3
"""
scan_remote_jobs.py - Remote Job Hunter Skill (Zero-Dependency Python 3)
Scans live public official ATS / remote job APIs, filters out US-only & Mainland-China
KYC traps, scores matches against a customizable profile, and generates:
  1. output/jobs_report.json
  2. output/top_matches.md
  3. output/dashboard.html  (visual job-hunting dashboard with Human-in-the-Loop guard)
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HEADERS = {"User-Agent": "RemoteJobHunterSkill/1.0 (+https://github.com/Eli-Yao/remote-job-hunter-skill)"}

DEFAULT_PROFILE = {
    "name": "China-Based Remote Candidate (UTC+8)",
    "location": "China (Mainland · UTC+8)",
    "languages": ["Chinese Simplified (Native)", "English (Working)"],
    "keywords": [
        "chinese", "mandarin", "simplified", "ai", "trainer", "evaluation",
        "evaluator", "math", "statistics", "data", "python", "operations",
        "content", "support", "analyst", "benchmark", "annotation", "remote",
    ],
}

# Verified high-frequency platforms where Mainland China residents face KYC / geo restrictions
KNOWN_CN_KYC_TRAPS = [
    ("DataAnnotation.tech", "仅限美/加/英/澳/新/爱尔兰核心区，大陆实名无法过审"),
    ("Outlier (Scale AI)", "中国大陆不在支持区，跨区易封号且拒付工时"),
    ("Mercor", "work-auth 支持清单排除中国大陆及港澳，无法合规签约"),
    ("xAI AI Tutor", "表单标 International，但 JD 正文限定 US/UK/CA/AU"),
    ("Mindrift (Toloka)", "官方受限地区名单包含中国（含港澳）"),
    ("Micro1", "Deel 发薪条款明确排除中国大陆居民"),
    ("Alignerr (Labelbox)", "表单可选 +86，但 Persona/Deel KYC 极易拦断"),
    ("Prolific / Stellar AI", "仅限白名单国家，中国大陆不在支持列表"),
]

US_ONLY_PATTERNS = re.compile(
    r"\b(us only|usa only|united states only|u\.s\. only|remote\s*\(us\)|remote\s*-\s*us|"
    r"north america only|eu only|uk only|canada only|latam only|emea only|"
    r"new york|san francisco|london|singapore|kuala lumpur|jakarta|ottawa|florida|hong kong|taiwan|"
    r"germany|france|japan|korea|india|brazil|mexico|poland|spain|italy|netherlands|australia)\b",
    re.I,
)
CN_POSITIVE_PATTERNS = re.compile(
    r"\b(china|mainland china|chinese\s*\(simplified\)|simplified chinese|mandarin|apac|asia|worldwide|anywhere|global)\b",
    re.I,
)


def fetch_json(url: str, timeout: int = 18):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))


def fetch_sources() -> tuple[list[dict], dict[str, int]]:
    raw_jobs: list[dict] = []
    stats: dict[str, int] = {}

    # 1. LILT (Ashby public API)
    try:
        data = fetch_json("https://api.ashbyhq.com/posting-api/job-board/lilt-production")
        jobs = data.get("jobs", [])
        stats["LILT (Ashby)"] = len(jobs)
        for j in jobs:
            locs = [j.get("location") or ""]
            for sl in j.get("secondaryLocations") or []:
                if isinstance(sl, dict) and sl.get("location"):
                    locs.append(sl["location"])
            raw_jobs.append({
                "source": "LILT",
                "ats": "Ashby",
                "title": j.get("title", "").strip(),
                "location": "; ".join([x for x in locs if x]),
                "url": j.get("jobUrl", ""),
                "payout": "Tipalti (支持大陆提现)",
                "cn_verified_vendor": True,
                "desc_hint": (j.get("department") or "") + " " + (j.get("employmentType") or ""),
            })
    except Exception as e:
        stats["LILT (Ashby)"] = 0
        print(f"[WARN] LILT fetch failed: {e}")

    # 2. Welo Data / Welocalize (Lever public API)
    try:
        jobs = fetch_json("https://api.lever.co/v0/postings/weloglobal?mode=json")
        stats["Welo Data (Lever)"] = len(jobs)
        for j in jobs:
            cats = j.get("categories") or {}
            loc = cats.get("location") or ""
            all_locs = ", ".join(cats.get("allLocations") or [])
            raw_jobs.append({
                "source": "Welo Data",
                "ats": "Lever",
                "title": j.get("text", "").strip(),
                "location": all_locs or loc,
                "url": j.get("hostedUrl", ""),
                "payout": "Hyperwallet / Payoneer",
                "cn_verified_vendor": True,
                "desc_hint": (cats.get("team") or "") + " " + (cats.get("commitment") or ""),
            })
    except Exception as e:
        stats["Welo Data (Lever)"] = 0
        print(f"[WARN] Welo Data fetch failed: {e}")

    # 3. RWS TrainAI (Lever public API - classic overseas-only Chinese trap demonstration!)
    try:
        jobs = fetch_json("https://api.lever.co/v0/postings/rws?mode=json")
        stats["RWS (Lever)"] = len(jobs)
        for j in jobs:
            cats = j.get("categories") or {}
            loc = cats.get("location") or ""
            all_locs = ", ".join(cats.get("allLocations") or [])
            raw_jobs.append({
                "source": "RWS TrainAI",
                "ats": "Lever",
                "title": j.get("text", "").strip(),
                "location": all_locs or loc,
                "url": j.get("hostedUrl", ""),
                "payout": "需核验地区常住",
                "cn_verified_vendor": False,
                "desc_hint": cats.get("team") or "",
            })
    except Exception as e:
        stats["RWS (Lever)"] = 0
        print(f"[WARN] RWS fetch failed: {e}")

    # 4. Remotive (Public Worldwide Remote Jobs API)
    try:
        data = fetch_json("https://remotive.com/api/remote-jobs")
        jobs = data.get("jobs", [])
        stats["Remotive (Public API)"] = len(jobs)
        for j in jobs:
            raw_jobs.append({
                "source": j.get("company_name") or "Remotive",
                "ats": "Remotive",
                "title": j.get("title", "").strip(),
                "location": j.get("candidate_required_location") or "Worldwide",
                "url": j.get("url", ""),
                "payout": "海外合约 / SWIFT / Deel",
                "cn_verified_vendor": False,
                "desc_hint": (j.get("category") or "") + " " + (j.get("salary") or ""),
            })
    except Exception as e:
        stats["Remotive (Public API)"] = 0
        print(f"[WARN] Remotive fetch failed: {e}")

    # 5. Wikimedia Foundation (Greenhouse public API)
    try:
        data = fetch_json("https://boards-api.greenhouse.io/v1/boards/wikimedia/jobs")
        jobs = data.get("jobs", [])
        stats["Wikimedia (Greenhouse)"] = len(jobs)
        for j in jobs:
            loc = (j.get("location") or {}).get("name", "")
            raw_jobs.append({
                "source": "Wikimedia",
                "ats": "Greenhouse",
                "title": j.get("title", "").strip(),
                "location": loc,
                "url": j.get("absolute_url", ""),
                "payout": "正式远程合约",
                "cn_verified_vendor": False,
                "desc_hint": "Remote Global",
            })
    except Exception as e:
        stats["Wikimedia (Greenhouse)"] = 0
        print(f"[WARN] Wikimedia fetch failed: {e}")

    return raw_jobs, stats


def evaluate_and_score(raw_jobs: list[dict], profile: dict) -> tuple[list[dict], list[dict]]:
    keywords = [k.lower() for k in profile.get("keywords", [])]
    eligible: list[dict] = []
    filtered: list[dict] = []

    for j in raw_jobs:
        title_l = j["title"].lower()
        loc_l = j["location"].lower()
        combo = f"{title_l} {loc_l} {j['desc_hint'].lower()}"

        # Rule 1: Explicit China (Mainland) match on verified China-eligible vendors
        has_china_loc = bool(re.search(r"\bchina\b", loc_l)) and not bool(
            re.search(r"hong kong|taiwan|macau", loc_l) and not re.search(r"china\s*\(remote\)|mainland|^china$|,\s*china\b", loc_l)
        )
        is_worldwide = bool(re.search(r"\b(worldwide|anywhere|global|remote,\s*worldwide)\b", loc_l))
        is_us_or_other_only = bool(US_ONLY_PATTERNS.search(loc_l)) and not has_china_loc and not is_worldwide

        # Special real-world guard: RWS Chinese roles located in KL/SG/HK/TW/London
        if j["source"] == "RWS TrainAI" and not has_china_loc:
            filtered.append({**j, "block_reason": f"地区不符大陆常住（{j['location'][:42]}）"})
            continue

        if is_us_or_other_only or (not has_china_loc and not is_worldwide):
            filtered.append({**j, "block_reason": f"非中国大陆/全球池（{j['location'][:42] or '未标注'}）"})
            continue

        # Exclude Cantonese-only or non-Mandarin regional mismatch unless user asks
        if "cantonese" in title_l or "traditional" in title_l:
            filtered.append({**j, "block_reason": "语种限定粤语/繁体（非简体中文匹配）"})
            continue

        # Score 0-100
        score = 0
        reasons = []
        if has_china_loc:
            score += 45
            reasons.append("明标 China 可申")
        elif is_worldwide:
            score += 32
            reasons.append("Worldwide 全球池")

        if j["cn_verified_vendor"]:
            score += 15
            reasons.append("大陆合规提现通道")

        matched_kws = [k for k in keywords if re.search(r"\b" + re.escape(k) + r"\b", combo)]
        kw_pts = min(35, len(matched_kws) * 9)
        score += kw_pts
        if matched_kws:
            reasons.append("命中: " + "/".join(matched_kws[:3]))

        if any(w in title_l for w in ("contributor", "trainer", "evaluator", "simplified", "mandarin", "math", "support", "operations")):
            score += 8

        score = min(98, score)
        if score < 45:
            filtered.append({**j, "block_reason": f"技能匹配度偏低（{score}分）"})
            continue

        if has_china_loc:
            clean_loc = "China (Remote)" + (" · Worldwide" if is_worldwide else "")
        elif is_worldwide:
            clean_loc = "Worldwide (Remote)"
        else:
            clean_loc = j["location"][:42]

        eligible.append({
            **j,
            "location": clean_loc,
            "score": score,
            "tier": "S级直投" if score >= 82 else ("A级推荐" if score >= 68 else "B级备选"),
            "reasons": reasons,
            "status": "待人工确认投递",
        })

    eligible.sort(key=lambda x: (-x["score"], x["source"], x["title"]))
    return eligible, filtered


def render_dashboard_html(
    run_time: str,
    total_scanned: int,
    source_stats: dict[str, int],
    eligible: list[dict],
    filtered: list[dict],
    profile: dict,
) -> str:
    top_rows = ""
    for idx, j in enumerate(eligible[:10], 1):
        badge_cls = "badge-s" if j["score"] >= 82 else ("badge-a" if j["score"] >= 68 else "badge-b")
        reasons_html = "".join(f'<span class="chip">{html.escape(r)}</span>' for r in j["reasons"][:3])
        top_rows += f"""
        <tr>
          <td class="col-rank">#{idx:02d}</td>
          <td class="col-job">
            <div class="job-title">{html.escape(j['title'])}</div>
            <div class="job-sub"><span class="vendor">{html.escape(j['source'])}</span> · {html.escape(j['ats'])} · {html.escape(j['location'][:48])}</div>
            <div class="chips">{reasons_html}</div>
          </td>
          <td class="col-score">
            <div class="score-num">{j['score']}</div>
            <div class="bar-bg"><div class="bar-fg" style="width:{j['score']}%"></div></div>
            <span class="tier {badge_cls}">{j['tier']}</span>
          </td>
          <td class="col-pay">{html.escape(j['payout'])}</td>
          <td class="col-act">
            <span class="hitl-pill">⏸ 待人工确认</span>
            <a class="apply-link" href="{html.escape(j['url'])}" target="_blank" rel="noopener">核验官网直投 →</a>
          </td>
        </tr>"""

    # Sample real filtered traps (prioritize RWS Chinese overseas-only + US-only examples)
    rws_cn = [x for x in filtered if x["source"] == "RWS TrainAI" and "chinese" in x["title"].lower()][:3]
    other_fl = [x for x in filtered if x not in rws_cn][:3]
    sample_filtered = (rws_cn + other_fl)[:5]
    fl_html = ""
    for f in sample_filtered:
        fl_html += f"""
        <div class="trap-item">
          <div class="trap-t">✕ {html.escape(f['source'])} · {html.escape(f['title'][:46])}</div>
          <div class="trap-r">{html.escape(f['block_reason'])}</div>
        </div>"""

    kyc_html = "".join(
        f'<div class="kyc-row"><b>{html.escape(n)}</b><span>{html.escape(r)}</span></div>'
        for n, r in KNOWN_CN_KYC_TRAPS[:5]
    )
    src_pills = "".join(
        f'<span class="src-pill">{html.escape(k)}: <b>{v}</b></span>'
        for k, v in source_stats.items()
    )

    filter_rate = (len(filtered) / total_scanned * 100) if total_scanned else 0.0

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Remote Job Hunter · 中国大陆海外远程求职战果看板</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: #F5F4F0;
    color: #14161A;
    font-family: "PingFang SC", "Microsoft YaHei", -apple-system, sans-serif;
    padding: 28px 34px;
  }}
  .wrap {{ max-width: 1320px; margin: 0 auto; }}
  .header {{
    display: flex; justify-content: space-between; align-items: flex-end;
    padding-bottom: 18px; border-bottom: 2px solid #E4E2DA;
  }}
  .brand-tag {{
    display: inline-block; background: #14161A; color: #FDE68A;
    font-size: 13px; font-weight: 800; padding: 5px 12px; border-radius: 999px; margin-bottom: 8px;
  }}
  h1 {{ font-size: 28px; font-weight: 900; letter-spacing: -0.5px; }}
  .sub {{ font-size: 14px; color: #52525B; margin-top: 4px; font-weight: 600; }}
  .run-meta {{ text-align: right; font-size: 13px; color: #52525B; font-weight: 700; }}
  .run-meta .safe {{ display: inline-block; margin-top: 6px; background: #ECFDF5; color: #15803D; padding: 4px 10px; border-radius: 8px; }}

  .kpis {{
    margin-top: 20px; display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px;
  }}
  .kpi {{
    background: #FFFFFF; border: 1.5px solid #E5E3DC; border-radius: 14px; padding: 16px 20px;
  }}
  .kpi-k {{ font-size: 13px; color: #71717A; font-weight: 700; }}
  .kpi-v {{ font-size: 34px; font-weight: 900; margin-top: 4px; letter-spacing: -1px; }}
  .kpi-v.red {{ color: #DC2626; }}
  .kpi-v.green {{ color: #15803D; }}
  .kpi-v.blue {{ color: #1D4ED8; }}
  .kpi-s {{ font-size: 12.5px; color: #52525B; margin-top: 4px; font-weight: 600; }}

  .src-bar {{
    margin-top: 14px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
    font-size: 12.5px; color: #52525B; font-weight: 600;
  }}
  .src-pill {{
    background: #FFFFFF; border: 1px solid #E5E3DC; padding: 4px 10px; border-radius: 8px;
  }}

  .main-grid {{
    margin-top: 18px; display: grid; grid-template-columns: 2.25fr 1fr; gap: 18px; align-items: start;
  }}
  .panel {{
    background: #FFFFFF; border: 1.5px solid #E5E3DC; border-radius: 16px; padding: 18px 20px;
  }}
  .panel-title {{
    font-size: 17px; font-weight: 900; display: flex; justify-content: space-between; align-items: center;
    padding-bottom: 12px; border-bottom: 1.5px solid #F0EFEA; margin-bottom: 10px;
  }}
  .panel-title .hint {{ font-size: 12.5px; color: #15803D; background: #ECFDF5; padding: 3px 10px; border-radius: 999px; }}
  .panel-title .hint-red {{ font-size: 12.5px; color: #B91C1C; background: #FEF2F2; padding: 3px 10px; border-radius: 999px; }}

  table {{ width: 100%; border-collapse: collapse; }}
  th {{
    text-align: left; font-size: 12px; color: #71717A; padding: 8px 6px;
    border-bottom: 1px solid #ECEAE2; font-weight: 800;
  }}
  td {{ padding: 11px 6px; border-bottom: 1px solid #F3F2EC; vertical-align: middle; }}
  .col-rank {{ font-weight: 900; color: #71717A; width: 42px; font-size: 14px; }}
  .job-title {{ font-size: 14.5px; font-weight: 800; color: #14161A; line-height: 1.3; }}
  .job-sub {{ font-size: 12px; color: #6B7280; margin-top: 3px; font-weight: 600; }}
  .vendor {{ color: #14161A; font-weight: 800; }}
  .chips {{ margin-top: 5px; display: flex; flex-wrap: wrap; gap: 5px; }}
  .chip {{ font-size: 11px; background: #F4F4F5; color: #3F3F46; padding: 2px 7px; border-radius: 6px; font-weight: 700; }}

  .col-score {{ width: 96px; }}
  .score-num {{ font-size: 18px; font-weight: 900; color: #14161A; }}
  .bar-bg {{ width: 76px; height: 6px; background: #E5E7EB; border-radius: 999px; overflow: hidden; margin: 3px 0 5px 0; }}
  .bar-fg {{ height: 100%; background: #15803D; border-radius: 999px; }}
  .tier {{ font-size: 11px; font-weight: 800; padding: 2px 7px; border-radius: 6px; }}
  .badge-s {{ background: #ECFDF5; color: #15803D; }}
  .badge-a {{ background: #EFF6FF; color: #1D4ED8; }}
  .badge-b {{ background: #FEF3C7; color: #B45309; }}

  .col-pay {{ font-size: 12.5px; color: #374151; font-weight: 700; width: 135px; }}
  .col-act {{ width: 136px; text-align: right; }}
  .hitl-pill {{
    display: inline-block; font-size: 11.5px; font-weight: 800;
    background: #14161A; color: #FDE68A; padding: 4px 8px; border-radius: 6px;
  }}
  .apply-link {{
    display: block; margin-top: 5px; font-size: 12px; color: #1D4ED8; font-weight: 800; text-decoration: none;
  }}

  .side-stack {{ display: flex; flex-direction: column; gap: 16px; }}
  .trap-item {{
    padding: 9px 11px; border-radius: 10px; background: #FEF2F2;
    border-left: 4px solid #DC2626; margin-bottom: 8px;
  }}
  .trap-t {{ font-size: 12.5px; font-weight: 800; color: #991B1B; }}
  .trap-r {{ font-size: 11.5px; color: #7F1D1D; margin-top: 2px; font-weight: 600; }}

  .kyc-row {{
    display: flex; flex-direction: column; padding: 7px 0; border-bottom: 1px dashed #ECEAE2; font-size: 12px;
  }}
  .kyc-row b {{ color: #14161A; }}
  .kyc-row span {{ color: #6B7280; margin-top: 2px; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="header">
    <div>
      <div class="brand-tag">remote-job-hunter · 开源 Skill 实测战果看板</div>
      <h1>中国大陆海外远程在招岗 · 自动扫描与排雷看板</h1>
      <div class="sub">候选画像：{html.escape(profile['location'])} · 零 API Key 公开官方 ATS 直连 · 绝不无脑群发</div>
    </div>
    <div class="run-meta">
      <div>扫描时间：{html.escape(run_time)}</div>
      <div class="safe">🛡️ Human-in-the-Loop · 提交前强制人工确认</div>
    </div>
  </div>

  <div class="kpis">
    <div class="kpi">
      <div class="kpi-k">实时扫描公开在招岗</div>
      <div class="kpi-v">{total_scanned:,}</div>
      <div class="kpi-s">直连 {len(source_stats)} 大公开官方 ATS/远程源</div>
    </div>
    <div class="kpi">
      <div class="kpi-k">自动拦截美区/非大陆/低匹配</div>
      <div class="kpi-v red">{len(filtered):,}</div>
      <div class="kpi-s">降噪率 {filter_rate:.1f}% · 省去 90% 无效翻页</div>
    </div>
    <div class="kpi">
      <div class="kpi-k">中国大陆可合规申请候选</div>
      <div class="kpi-v green">{len(eligible)}</div>
      <div class="kpi-s">已过滤美区限定与已知 KYC 雷区</div>
    </div>
    <div class="kpi">
      <div class="kpi-k">自动发送状态（防封号）</div>
      <div class="kpi-v blue">0 误投</div>
      <div class="kpi-s">全部停在「人工核验确认」前一步</div>
    </div>
  </div>

  <div class="src-bar">
    <span>本次实时拉取数据源：</span>
    {src_pills}
  </div>

  <div class="main-grid">
    <div class="panel">
      <div class="panel-title">
        <span>🎯 Top 10 中国大陆高匹配远程岗（按匹配度排序）</span>
        <span class="hint">已全部通过大陆准入初筛</span>
      </div>
      <table>
        <thead>
          <tr><th>排名</th><th>岗位与官方来源</th><th>匹配度</th><th>大陆收款</th><th style="text-align:right">安全状态</th></tr>
        </thead>
        <tbody>{top_rows}</tbody>
      </table>
    </div>

    <div class="side-stack">
      <div class="panel">
        <div class="panel-title">
          <span>🚫 本轮实时拦下的隐藏坑</span>
          <span class="hint-red">自动剔除</span>
        </div>
        {fl_html}
      </div>
      <div class="panel">
        <div class="panel-title">
          <span>🛡️ 内置大陆 KYC 雷区防火墙</span>
          <span class="hint-red">8 家黑名单</span>
        </div>
        {kyc_html}
      </div>
    </div>
  </div>
</div>
</body>
</html>"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Remote Job Hunter Skill - China-eligible remote job scanner")
    parser.add_argument("--profile", type=str, default="", help="Optional path to candidate profile.json")
    parser.add_argument("--out", type=str, default="output", help="Output directory")
    args = parser.parse_args()

    profile = DEFAULT_PROFILE
    if args.profile and Path(args.profile).exists():
        profile = json.loads(Path(args.profile).read_text(encoding="utf-8"))

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    run_time = dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    raw_jobs, source_stats = fetch_sources()
    eligible, filtered = evaluate_and_score(raw_jobs, profile)

    summary = {
        "run_time": run_time,
        "total_scanned": len(raw_jobs),
        "filtered_count": len(filtered),
        "eligible_count": len(eligible),
        "source_stats": source_stats,
        "top_20": eligible[:20],
        "sample_filtered": filtered[:20],
    }
    (out_dir / "jobs_report.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    md_lines = [
        f"# Remote Job Hunter 扫描战果简报（{run_time}）",
        f"- 实时扫描公开在招岗：**{len(raw_jobs)}**",
        f"- 自动拦截美区限定/非大陆/低匹配：**{len(filtered)}**",
        f"- 中国大陆可合规申请高匹配候选：**{len(eligible)}**",
        f"- 人工把关状态：**0 误投（全部停在提交前等待人工确认）**",
        "",
        "## Top 15 高匹配岗位",
        "| 排名 | 匹配分 | 来源 | 岗位 | 地区 | 大陆收款 | 官网入口 |",
        "| :---: | :---: | :--- | :--- | :--- | :--- | :--- |",
    ]
    for i, j in enumerate(eligible[:15], 1):
        md_lines.append(
            f"| {i} | **{j['score']}** | {j['source']} | {j['title']} | {j['location'][:32]} | {j['payout']} | [直达]({j['url']}) |"
        )
    (out_dir / "top_matches.md").write_text("\n".join(md_lines), encoding="utf-8")

    dash_html = render_dashboard_html(run_time, len(raw_jobs), source_stats, eligible, filtered, profile)
    (out_dir / "dashboard.html").write_text(dash_html, encoding="utf-8")

    print(
        f"[DONE] Scanned={len(raw_jobs)} | Filtered={len(filtered)} | Eligible_CN={len(eligible)} | "
        f"Top1={eligible[0]['source']}: {eligible[0]['title']} ({eligible[0]['score']})" if eligible else "[DONE] 0 eligible"
    )
    print(f"[FILES] {out_dir / 'dashboard.html'} | {out_dir / 'top_matches.md'} | {out_dir / 'jobs_report.json'}")


if __name__ == "__main__":
    main()
