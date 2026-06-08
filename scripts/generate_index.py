#!/usr/bin/env python3
"""Generate output/index.html — daily report history index page.

Scans output/ directory for all daily reports, extracts headlines from
narration.json (or the report HTML), and builds a clean index page.

Usage:
    python generate_index.py           # scan output/, regenerate index.html
    python generate_index.py --dry-run # print what would be generated
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(os.path.dirname(os.path.abspath(__file__)))


def find_reports(output_dir: Path) -> list[str]:
    """Return sorted list of dates that have report HTML files (newest first)."""
    dates = []
    pattern = re.compile(r"^(\d{4}-\d{2}-\d{2})-ai-daily-report\.html$")
    for f in sorted(output_dir.iterdir()):
        m = pattern.match(f.name)
        if m:
            dates.append(m.group(1))
    return sorted(dates, reverse=True)


def extract_headlines_from_narration(data_dir: Path, date_str: str) -> list[dict]:
    """Extract article titles from narration.json. Returns list of {title, url, section}."""
    narration_path = data_dir / f"{date_str}-narration.json"
    if not narration_path.exists():
        return []

    try:
        with open(narration_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, IOError):
        return []

    headlines = []
    for para in data.get("paragraphs", []):
        if para.get("type") == "article" and para.get("title"):
            headlines.append({
                "title": para["title"],
                "ref": para.get("ref", ""),
                "section": para.get("section", ""),
            })
    return headlines


def extract_headlines_from_html(report_path: Path) -> list[dict]:
    """Fallback: extract card titles from report HTML."""
    if not report_path.exists():
        return []
    try:
        html = report_path.read_text(encoding="utf-8")
    except IOError:
        return []

    # Look for card-title patterns in the HTML
    titles = []
    for m in re.finditer(r'class="[^"]*card-title[^"]*"[^>]*>([^<]+)', html):
        titles.append({"title": m.group(1).strip(), "ref": "", "section": ""})
    return titles[:10]  # limit to top 10


def generate_index(output_dir: Path, data_dir: Path) -> str:
    """Generate the full index.html content."""
    dates = find_reports(output_dir)
    if not dates:
        return _render_template([], 0)

    days = []
    for date_str in dates:
        headlines = extract_headlines_from_narration(data_dir, date_str)
        if not headlines:
            report_path = output_dir / f"{date_str}-ai-daily-report.html"
            headlines = extract_headlines_from_html(report_path)

        # Format date for display
        try:
            dt = datetime.fromisoformat(date_str)
            weekday = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][dt.weekday()]
            display_date = f"{dt.year}年{dt.month}月{dt.day}日 {weekday}"
        except ValueError:
            display_date = date_str

        days.append({
            "date": date_str,
            "display_date": display_date,
            "headlines": headlines[:8],  # max 8 per day
        })

    return _render_template(days, len(days))


def _render_template(days: list[dict], total: int) -> str:
    """Render the index HTML."""
    day_cards = []
    for day in days:
        headlines_html = ""
        if day["headlines"]:
            items = []
            for h in day["headlines"]:
                items.append(f'<li>{_escape(h["title"])}</li>')
            headlines_html = '<ul class="day-headlines">' + "".join(items) + "</ul>"
        else:
            headlines_html = '<div style="color:#9ca3af;font-size:0.83em;padding:4px 0;">（暂无摘要）</div>'

        day_cards.append(f"""  <div class="day-card">
    <div class="day-header">
      <span class="day-date">📅 {_escape(day['display_date'])}</span>
      <a class="day-open" href="{day['date']}-ai-daily-report.html">打开日报 →</a>
    </div>
    {headlines_html}
  </div>""")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI 日报 · 历史</title>
<style>
  :root {{
    --bg: #f3f4f6; --card-bg: #fff; --text: #111827; --text-secondary: #6b7280;
    --text-muted: #9ca3af; --accent: #2563eb; --accent-light: #eff6ff;
    --border: #e5e7eb;
  }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    background: var(--bg); color: var(--text); line-height: 1.75; font-size: 15px;
    padding: 40px 0 80px;
  }}
  .container {{ max-width: 720px; margin: 0 auto; padding: 0 24px; }}
  .page-header {{ text-align: center; margin-bottom: 32px; }}
  .page-header h1 {{ font-size: 1.6em; font-weight: 800; letter-spacing: -0.3px; }}
  .page-header .sub {{ color: var(--text-muted); font-size: 0.85em; margin-top: 4px; }}
  .day-card {{
    background: var(--card-bg); border: 1px solid var(--border); border-radius: 12px;
    padding: 20px 24px; margin-bottom: 14px; transition: box-shadow 0.15s;
  }}
  .day-card:hover {{ box-shadow: 0 2px 12px rgba(0,0,0,0.06); }}
  .day-header {{ display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }}
  .day-date {{ font-weight: 700; font-size: 1.05em; }}
  .day-open {{
    color: var(--accent); text-decoration: none; font-size: 0.83em; font-weight: 600;
    padding: 4px 12px; border-radius: 6px; background: var(--accent-light);
    transition: background 0.12s;
  }}
  .day-open:hover {{ background: #dbeafe; }}
  .day-headlines {{ list-style: none; }}
  .day-headlines li {{
    font-size: 0.88em; color: var(--text-secondary); padding: 4px 0;
    border-bottom: 1px solid #f9fafb;
  }}
  .day-headlines li:last-child {{ border-bottom: none; }}
  .empty {{ text-align: center; color: var(--text-muted); padding: 60px 0; font-size: 0.9em; }}
  footer {{ text-align: center; margin-top: 40px; color: var(--text-muted); font-size: 0.78em; }}
</style>
</head>
<body>
<div class="container">
  <div class="page-header">
    <h1>🤖 AI 日报 · 历史</h1>
    <div class="sub">共 {total} 期</div>
  </div>
{"".join(day_cards)}
  <footer>AI 日报 — 每日自动采集生成 · 更新于 {datetime.now().strftime('%Y-%m-%d %H:%M')}</footer>
</div>
</body>
</html>"""


def _escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def main():
    parser = argparse.ArgumentParser(description="Generate AI daily report index page")
    parser.add_argument("--output-dir", default=None, help="Output directory (default: output/)")
    parser.add_argument("--data-dir", default=None, help="Data directory (default: data/)")
    parser.add_argument("--dry-run", action="store_true", help="Print what would be generated")
    args = parser.parse_args()

    output_dir = Path(args.output_dir) if args.output_dir else PROJECT_DIR.parent / "output"
    data_dir = Path(args.data_dir) if args.data_dir else PROJECT_DIR.parent / "data"

    dates = find_reports(output_dir)
    html = generate_index(output_dir, data_dir)

    if args.dry_run:
        print(f"Would write index.html covering {len(dates)} days")
        return

    index_path = output_dir / "index.html"
    index_path.write_text(html, encoding="utf-8")
    print(f"  [index] Generated index.html covering {len(dates)} days → {index_path}")


if __name__ == "__main__":
    main()
