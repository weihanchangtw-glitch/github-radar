#!/usr/bin/env python3
"""
GitHub Radar — Every-3-Day Automated Scanner (Chrome OS x 4 Core Pillars)
Scans GitHub Search API (using zero external dependencies) for:
  1. Rising repos (past 10 days)
  2. AI Tools & Antigravity / Agent Skills (SKILL.md / Plugins / MCP)
  3. Video Creation, Editing & AI Media
  4. Personal Finance, Portfolio & Investing AI
  5. Travel, Interactive Maps & Lifestyle Tools

Strictly filters out macOS-only / Windows-only / empty / joke repos to keep
every recommendation actionable on Chrome OS (Chromebook) + Antigravity Web.
"""

import datetime
import json
import os
import pathlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
RADAR_JSON = DATA_DIR / "radar.json"
HISTORY_JSON = DATA_DIR / "history.json"
DIGEST_MD = ROOT / "LATEST_DIGEST.md"

TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
TZ_TAIPEI = datetime.timezone(datetime.timedelta(hours=8))
NOW_TAIPEI = datetime.datetime.now(TZ_TAIPEI)
TODAY_STR = NOW_TAIPEI.strftime("%Y-%m-%d")
UPDATED_STR = NOW_TAIPEI.strftime("%Y-%m-%d %H:%M (台北時間)")

# Curated Chrome OS-friendly anchor notes (Traditional Chinese, Taiwan phrasing)
CURATED_NOTES = {
    "sickn33/agentic-awesome-skills": "收錄 3,899+ 個跨平台 SKILL.md（前身就是 Antigravity Awesome Skills），找現成 Agent Skill 的首選總目錄。",
    "biTQ-m/awesome-antigravity-plugins": "專為 Google Antigravity 整理的外掛、Sidecar 與省 Token 加速工具清單，適合隨時挖寶升級工作流。",
    "rmyndharis/antigravity-skills": "精選 300+ 個針對 Google Antigravity 整理好的實戰 Agent Skills，可直接挑選導入。",
    "VoltAgent/claude-code-skills": "1,000+ 實戰派開發團隊與社群整理的通用 Agent Skills，格式相容 Antigravity。",
    "garrytan/gstack": "YC 執行長 Garry Tan 的實戰 Agent 工作流：強調自動截圖 QA 驗收與防誤刪護欄。",
    "mattpocock/skills": "工程師實戰 .agents Skill 範本庫，品質極高，適合參考寫法來客製自己的 Skill。",
    "obra/superpowers": "高口碑 Agentic Skills 方法論框架，教 AI 有紀律地規劃、除錯與交付。",
    "heygen-com/hyperframes": "爆紅開源 AI 影片編輯器，讓 AI Agent 直接讀取實拍素材、下指令剪輯與套轉場，適合整理旅遊影片！",
    "OpenMontageInc/OpenMontage": "用自然語言腳本驅動 AI Agent 自動編排與剪輯影片的開源製片工具。",
    "remotion-dev/remotion": "用 React 網頁程式碼產出高質感動畫與旅遊路線回顧影片，Chrome OS 雲端開發超順手。",
    "harry0703/MoneyPrinterTurbo": "輸入主題或關鍵字就能一鍵自動配音、上字幕與剪輯短影音的開源 AI 工作流。",
    "ACE-Music/ACE-Music-V1-Flash": "開源文字生歌模型，生成整首曲子比播放還快，幫旅遊短片做無版權專屬配樂超好玩。",
    "AlphaGBM/skills": "專為個股研究、選擇權與財報分析設計的開源 Agent Skills，可直接改寫裝進 Antigravity！",
    "TauricResearch/TradingAgents": "多角色 AI 金融研究團隊（基本面／情緒／技術／風控分析師自動辯論產出投資報告）。",
    "openbq-org/OpenBB": "開源投資研究與市場數據平台，支援串接 AI Agent 查美股、ETF 與總經指標。",
    "ghostfolio/ghostfolio": "開源多幣別投資組合與淨值追蹤網頁，適合用 Chromebook 瀏覽器管理台美股與 ETF 配置。",
    "actualbudget/actual": "高顏值本地優先個人記帳與預算 PWA，Chrome OS 瀏覽器也能離線順暢使用。",
    "mayswind/ezbookkeeping": "輕量開源個人記帳 Web App，介面清爽且支援多幣別（台幣／日圓／美元）。",
    "liketrek/TREK": "功能完整的多人即時協作開源旅遊規劃網頁（含訂房、預算、打包清單、遊記與離線模式）。",
    "borski/travel-hacking-toolkit": "即插即用的旅遊點數／航空哩程／機票比價 Agent Skills 與 MCP 工具包！",
    "seanmorley15/AdventureLog": "開源自架旅遊足跡與行程規劃 Web App，結合地圖紀錄去過的城市與景點。",
    "Leaflet/Leaflet": "輕量開源互動地圖引擎，免 API Key 就能打造旅遊路線地圖（你的新潟行程網站就是用它！）。",
    "itskovacs/trip": "開源旅遊 POI 口袋名單與 GPX 匯出地圖工具，支援自訂景點分類。",
}

# Pinned high-value trackers per pillar (always refreshed for fresh star counts & update dates)
WATCHLIST = {
    "skills": [
        "sickn33/agentic-awesome-skills",
        "biTQ-m/awesome-antigravity-plugins",
        "rmyndharis/antigravity-skills",
        "VoltAgent/claude-code-skills",
        "garrytan/gstack",
        "mattpocock/skills",
    ],
    "video": [
        "heygen-com/hyperframes",
        "OpenMontageInc/OpenMontage",
        "remotion-dev/remotion",
        "ACE-Music/ACE-Music-V1-Flash",
        "harry0703/MoneyPrinterTurbo",
    ],
    "finance": [
        "AlphaGBM/skills",
        "TauricResearch/TradingAgents",
        "ghostfolio/ghostfolio",
        "actualbudget/actual",
        "mayswind/ezbookkeeping",
    ],
    "travel": [
        "liketrek/TREK",
        "borski/travel-hacking-toolkit",
        "seanmorley15/AdventureLog",
        "Leaflet/Leaflet",
        "itskovacs/trip",
    ],
}

# Strict Chrome OS & quality exclusion filter
EXCLUDE_NAME_RE = re.compile(
    r"(mitnc|awesome-crack|airdrop|pumpfun|solana-sniper|memecoin|bypass|cheat|hack-tool)",
    re.I,
)
MAC_WIN_ONLY_RE = re.compile(
    r"\b(for macos|macos only|mac os only|macos app|osx only|swiftui|xcode|menu bar app for mac|"
    r"windows only|for windows only|win32|winui|uwp|ios app|iphone app|ipad app|android-only|"
    r"you're in ios|macos desktop)\b",
    re.I,
)
MAC_ONLY_LANGS = {"Swift", "Objective-C", "Objective-C++", "AppleScript", "PowerShell"}


def gh_get(path_and_query: str):
    url = f"https://api.github.com/{path_and_query.lstrip('/')}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "weihanchangtw-github-radar/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"[WARN] HTTP {e.code} for {url[:90]}: {e.reason}")
        return None
    except Exception as e:
        print(f"[WARN] Request failed for {url[:90]}: {e}")
        return None


def gh_search_repos(query: str, per_page: int = 12):
    qs = urllib.parse.urlencode({"q": query, "sort": "stars", "order": "desc", "per_page": per_page})
    data = gh_get(f"search/repositories?{qs}")
    time.sleep(0.35)
    return (data or {}).get("items", [])


def is_chromeos_friendly(repo: dict) -> bool:
    full_name = repo.get("full_name", "")
    desc = (repo.get("description") or "").strip()
    lang = repo.get("language") or ""
    topics = " ".join(repo.get("topics") or [])
    blob = f"{full_name} {desc} {topics}"

    if not desc or len(desc) < 12:
        return False
    if EXCLUDE_NAME_RE.search(blob):
        return False
    if lang in MAC_ONLY_LANGS and "web" not in blob.lower() and "skill" not in blob.lower():
        return False
    if MAC_WIN_ONLY_RE.search(desc):
        # Allow explicitly cross-platform tools that also list Linux/Web/ChromeOS
        if not re.search(r"\b(linux|web|browser|chrome|cross-platform|docker|cloud)\b", desc, re.I):
            return False
    return True


def detect_chromeos_badge(repo: dict) -> str:
    blob = f"{repo.get('full_name','')} {repo.get('description','')} {' '.join(repo.get('topics') or [])}".lower()
    lang = (repo.get("language") or "").lower()
    if any(k in blob for k in ["skill", "antigravity", "mcp", "claude-code", "agent-skills", "plugin"]):
        return "🧩 Skill / 外掛"
    if lang in ("typescript", "javascript", "html", "vue", "svelte", "css") or any(
        k in blob for k in ["web app", "browser", "pwa", "react", "next.js", "self-host", "dashboard", "map", "leaflet"]
    ):
        return "🌐 Web / 瀏覽器"
    if lang in ("python", "jupyter notebook") or any(k in blob for k in ["ai agent", "llm", "model", "agentic"]):
        return "🤖 AI 雲端工具"
    return "🐧 Linux / CLI"


def build_zh_note(repo: dict, pillar: str) -> str:
    fn = repo["full_name"]
    if fn in CURATED_NOTES:
        return CURATED_NOTES[fn]
    desc = (repo.get("description") or "").strip()
    badge = detect_chromeos_badge(repo)
    pillar_hint = {
        "rising": "近期快速竄紅的開源新專案，建議點進 README 評估能否串進 Antigravity 或 Chrome OS 工作流。",
        "skills": "活躍更新的 AI Agent Skill／工作流專案，可挑實用步驟轉成你的 Antigravity SKILL.md。",
        "video": "影音製作與剪輯開源工具，可搭配旅遊實拍素材或雲端環境自動產片／上字幕。",
        "finance": "開源投資研究或個人理財工具，適合在 Chromebook 瀏覽器或雲端輔助整理資產與研究。",
        "travel": "旅遊規劃與地圖開源專案，適合擷取互動功能或直接拿來規劃下趟旅行。",
    }.get(pillar, "")
    return f"{badge}｜{pillar_hint}"


def normalize_repo(repo: dict, pillar: str, prev_stars: dict, seen_ever: set) -> dict:
    fn = repo["full_name"]
    stars = int(repo.get("stargazers_count") or 0)
    created = (repo.get("created_at") or "")[:10]
    pushed = (repo.get("pushed_at") or "")[:10]
    days_old = 999
    if created:
        try:
            d0 = datetime.date.fromisoformat(created)
            days_old = (NOW_TAIPEI.date() - d0).days
        except ValueError:
            pass
    delta = (stars - prev_stars[fn]) if fn in prev_stars else None
    is_new = (len(seen_ever) > 0 and fn not in seen_ever) or (days_old <= 14)

    return {
        "full_name": fn,
        "url": repo.get("html_url") or f"https://github.com/{fn}",
        "stars": stars,
        "star_delta": delta,
        "language": repo.get("language") or "Other",
        "created_at": created,
        "pushed_at": pushed,
        "days_old": days_old,
        "is_new": is_new,
        "is_rising_star": days_old <= 14,
        "pillar": pillar,
        "chromeos_badge": detect_chromeos_badge(repo),
        "description": (repo.get("description") or "").strip()[:220],
        "note_zh": build_zh_note(repo, pillar),
        "topics": (repo.get("topics") or [])[:5],
    }


def main():
    # Load previous history for delta & new-pick detection
    history = {"scans": [], "last_stars": {}, "seen_repos": []}
    if HISTORY_JSON.exists():
        try:
            history = json.loads(HISTORY_JSON.read_text(encoding="utf-8"))
        except Exception:
            pass

    prev_stars = history.get("last_stars", {})
    seen_ever = set(history.get("seen_repos", []))

    d10 = (NOW_TAIPEI.date() - datetime.timedelta(days=10)).isoformat()
    d21 = (NOW_TAIPEI.date() - datetime.timedelta(days=21)).isoformat()
    d45 = (NOW_TAIPEI.date() - datetime.timedelta(days=45)).isoformat()

    raw_buckets = {
        "rising": [],
        "skills": [],
        "video": [],
        "finance": [],
        "travel": [],
    }

    # 1. Live dynamic discovery queries
    print("[1/5] Scanning newly rising repos (last 10–21 days)...")
    raw_buckets["rising"].extend(gh_search_repos(f"created:>={d10} stars:>150", per_page=15))
    raw_buckets["rising"].extend(gh_search_repos(f"created:>={d21} (ai OR agent OR web OR video OR finance OR travel) stars:>400", per_page=10))

    print("[2/5] Scanning AI Tools & Antigravity / Agent Skills...")
    raw_buckets["skills"].extend(gh_search_repos(f"antigravity skills OR plugins pushed:>={d45} stars:>80", per_page=10))
    raw_buckets["skills"].extend(gh_search_repos(f"agent-skills OR SKILL.md pushed:>={d21} stars:>500", per_page=12))

    print("[3/5] Scanning Video & AI Media tools...")
    raw_buckets["video"].extend(gh_search_repos(f"(video-editor OR remotion OR subtitle OR ai-video) pushed:>={d45} stars:>1500", per_page=12))

    print("[4/5] Scanning Finance & Investing tools...")
    raw_buckets["finance"].extend(gh_search_repos(f"topic:finance pushed:>={d45} stars:>3000", per_page=10))
    raw_buckets["finance"].extend(gh_search_repos(f"topic:personal-finance pushed:>={d45} stars:>2500", per_page=10))
    raw_buckets["finance"].extend(gh_search_repos(f"stock finance skills OR agent pushed:>={d45} stars:>1000", per_page=8))

    print("[5/5] Scanning Travel & Interactive Map tools...")
    raw_buckets["travel"].extend(gh_search_repos(f"topic:travel pushed:>={d45} stars:>800", per_page=10))
    raw_buckets["travel"].extend(gh_search_repos(f"itinerary OR trip-planner OR gpx map pushed:>={d45} stars:>500", per_page=8))

    # Fetch live stats for pinned high-signal watchlist repos so they're always fresh
    print("[+] Refreshing curated watchlist repos...")
    for pillar, repo_names in WATCHLIST.items():
        for rname in repo_names:
            d = gh_get(f"repos/{rname}")
            time.sleep(0.15)
            if d and d.get("full_name"):
                raw_buckets[pillar].append(d)

    # Deduplicate and filter per pillar
    curated_pillars = {}
    global_seen = set()
    limits = {"rising": 8, "skills": 8, "video": 6, "finance": 6, "travel": 6}

    # Process rising first (prefer freshest & highest momentum), then each pillar
    for pillar in ["rising", "skills", "video", "finance", "travel"]:
        seen_local = set()
        candidates = []
        for r in raw_buckets[pillar]:
            fn = r.get("full_name")
            if not fn or fn in seen_local:
                continue
            seen_local.add(fn)
            if not is_chromeos_friendly(r):
                continue
            item = normalize_repo(r, pillar, prev_stars, seen_ever)
            candidates.append(item)

        if pillar == "rising":
            # Sort by velocity: stars / max(days_old, 1)
            candidates.sort(key=lambda x: (x["stars"] / max(x["days_old"], 1)), reverse=True)
        else:
            # Prefer curated watchlist + recently pushed + stars
            watch_set = set(WATCHLIST.get(pillar, []))
            candidates.sort(
                key=lambda x: (
                    1 if x["full_name"] in watch_set else 0,
                    1 if x["days_old"] <= 30 else 0,
                    x["stars"],
                ),
                reverse=True,
            )

        picked = []
        for c in candidates:
            if pillar != "rising" and c["full_name"] in global_seen and c["full_name"] not in WATCHLIST.get(pillar, []):
                continue
            picked.append(c)
            global_seen.add(c["full_name"])
            if len(picked) >= limits[pillar]:
                break
        curated_pillars[pillar] = picked

    all_items = []
    for p in ["rising", "skills", "video", "finance", "travel"]:
        all_items.extend(curated_pillars[p])

    # Build radar.json payload
    next_run_dt = (NOW_TAIPEI + datetime.timedelta(days=3)).replace(hour=9, minute=0, second=0, microsecond=0)
    radar_payload = {
        "generated_date": TODAY_STR,
        "updated_label": UPDATED_STR,
        "next_scan_iso": next_run_dt.isoformat(),
        "profile": {
            "os": "Chrome OS (Chromebook)",
            "cadence": "每 3 天 09:00（台北時間）自動掃描",
            "pillars": ["AI 工具與 Skills", "影片製作剪輯", "理財投資", "旅遊生活"],
        },
        "stats": {
            "total_picks": len(all_items),
            "new_this_run": sum(1 for x in all_items if x["is_new"]),
            "rising_count": len(curated_pillars["rising"]),
            "skills_count": len(curated_pillars["skills"]),
        },
        "pillars": curated_pillars,
        "scan_history": ([
            {
                "date": TODAY_STR,
                "updated_label": UPDATED_STR,
                "total": len(all_items),
                "top_rising": [x["full_name"] for x in curated_pillars["rising"][:3]],
            }
        ] + [h for h in history.get("scans", []) if h.get("date") != TODAY_STR])[:15],
    }

    RADAR_JSON.write_text(json.dumps(radar_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # Update history.json
    new_last_stars = dict(prev_stars)
    for it in all_items:
        new_last_stars[it["full_name"]] = it["stars"]
        seen_ever.add(it["full_name"])
    history_out = {
        "scans": radar_payload["scan_history"],
        "last_stars": new_last_stars,
        "seen_repos": sorted(seen_ever),
    }
    HISTORY_JSON.write_text(json.dumps(history_out, ensure_ascii=False, indent=2), encoding="utf-8")

    # Generate LATEST_DIGEST.md (for GitHub Issue notification & quick reading)
    pillar_meta = [
        ("rising", "🔥 近 10 天 GitHub 爆紅新星（Chrome OS 友善過濾）"),
        ("skills", "🧩 AI 工具 & Antigravity / Agent Skills"),
        ("video", "🎬 影片製作、剪輯與影音 AI"),
        ("finance", "📈 理財投資與個人資產看板"),
        ("travel", "✈️ 旅遊生活與互動地圖"),
    ]
    md_lines = [
        f"# 📡 GitHub 三日精選雷達｜{TODAY_STR}",
        "",
        f"> 更新時間：`{UPDATED_STR}`｜適用環境：**Chrome OS (Chromebook) × Antigravity Web**",
        "> 🌐 互動看板網頁（支援分類篩選、收藏＆一鍵複製給 Antigravity 研究）：https://weihanchangtw-glitch.github.io/github-radar/",
        "",
    ]
    for key, heading in pillar_meta:
        items = curated_pillars.get(key, [])
        if not items:
            continue
        md_lines.append(f"## {heading}")
        md_lines.append("")
        for it in items[:5]:
            delta_txt = f"（`+{it['star_delta']:,}★`）" if it["star_delta"] and it["star_delta"] > 0 else ""
            new_tag = " 🆕" if it["is_new"] else ""
            md_lines.append(
                f"- **[{it['full_name']}]({it['url']})**{new_tag}｜`★{it['stars']:,}`{delta_txt}｜{it['chromeos_badge']}｜更新 `{it['pushed_at']}`"
            )
            md_lines.append(f"  - {it['note_zh']}")
            md_lines.append(f"  - 原文簡介：{it['description']}")
        md_lines.append("")

    md_lines.append("---")
    md_lines.append("💡 看到有興趣的專案，直接到[互動雷達網頁](https://weihanchangtw-glitch.github.io/github-radar/)點「**複製給 Antigravity 研究**」，貼到 Antigravity 就能直接幫你深度分析或轉成 Skill！")
    DIGEST_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(f"Done! Total curated picks: {len(all_items)} (saved to {RADAR_JSON} & {DIGEST_MD})")


if __name__ == "__main__":
    main()
