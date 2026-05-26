#!/usr/bin/env python3
"""Notify window — starts HTTP server, opens Edge app-mode, handles actions.

Usage:
    pythonw notify.py --date 2026-05-21
"""

import argparse
import glob
import json
import os
import socket
import subprocess
import sys
import threading
import time
from datetime import date
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PORT = 19999
TASK_NAME = "AI-Daily-Report"


def get_item_count(target_date: str) -> int:
    data_file = os.path.join(PROJECT_DIR, "data", f"{target_date}-collector-results.json")
    if not os.path.exists(data_file):
        return 0
    try:
        with open(data_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("_meta", {}).get("total_items", 0)
    except Exception:
        return 0


def open_report(target_date: str):
    report_path = os.path.join(PROJECT_DIR, "output", f"{target_date}-ai-daily-report.html")
    if os.path.exists(report_path):
        os.startfile(report_path)


def open_output_dir():
    os.startfile(os.path.join(PROJECT_DIR, "output"))


def run_schtasks(args: list) -> str:
    result = subprocess.run(
        ["schtasks"] + args, capture_output=True, text=True
    )
    return result.stdout + result.stderr


def is_task_paused() -> bool:
    out = run_schtasks(["/query", "/tn", TASK_NAME, "/fo", "csv", "/v"])
    return "Disabled" in out


def kill_existing_server():
    """Kill any process already listening on PORT."""
    try:
        result = subprocess.run(
            ["netstat", "-ano"], capture_output=True, text=True
        )
        for line in result.stdout.splitlines():
            if f"127.0.0.1:{PORT}" in line and "LISTENING" in line:
                parts = line.split()
                pid = parts[-1]
                subprocess.run(
                    ["taskkill", "/PID", pid, "/F"],
                    capture_output=True,
                )
    except Exception:
        pass


def screen_bounds():
    """Return (x, y) for bottom-right notification window."""
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    root.destroy()
    return sw - 380 - 40, sh - 370 - 60


def build_index_html() -> str:
    """Generate an index page listing all historical daily reports."""
    meta_files = sorted(
        glob.glob(os.path.join(PROJECT_DIR, "data", "*-metadata.json")),
        reverse=True,
    )
    rows = ""
    for mf in meta_files:
        try:
            with open(mf, "r", encoding="utf-8") as f:
                meta = json.load(f)
        except Exception:
            continue
        d = meta.get("date", "")
        headlines = meta.get("headlines", [])[:5]
        hl_html = ""
        for h in headlines:
            title = h.get("title", "")
            url = h.get("url", "")
            hl_html += f'<li><a href="{url}" target="_blank">{title}</a></li>'
        rows += f"""<div class="day-card">
  <div class="day-header">
    <span class="day-date">📅 {d}</span>
    <a class="day-open" href="#" onclick="openReport('{d}');return false;">打开日报 →</a>
  </div>
  <ul class="day-headlines">{hl_html}</ul>
</div>"""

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
  .day-headlines a {{
    color: var(--text-secondary); text-decoration: none; transition: color 0.12s;
  }}
  .day-headlines a:hover {{ color: var(--accent); }}
  .empty {{ text-align: center; color: var(--text-muted); padding: 60px 0; font-size: 0.9em; }}
  footer {{ text-align: center; margin-top: 40px; color: var(--text-muted); font-size: 0.78em; }}
</style>
</head>
<body>
<div class="container">
  <div class="page-header">
    <h1>🤖 AI 日报 · 历史</h1>
    <div class="sub">共 {len(meta_files)} 期</div>
  </div>
  {rows if rows else '<div class="empty">暂无历史日报</div>'}
  <footer>AI 日报 — 每日自动采集生成</footer>
</div>
<script>
function openReport(date) {{
  if (window.location.protocol === 'http:' || window.location.protocol === 'https:') {{
    fetch('/open-report?date=' + date);
  }} else {{
    window.location.href = date + '-ai-daily-report.html';
  }}
}}
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send(self, body: dict, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(body, ensure_ascii=False).encode("utf-8"))

    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/")

        if path == "/open-report":
            qs = urlparse(self.path).query
            params = {}
            for p in qs.split("&"):
                if "=" in p:
                    k, v = p.split("=", 1)
                    params[k] = v
            target = params.get("date", date_str)
            open_report(target)
            self._send({"ok": True})

        elif path == "/open-folder":
            open_output_dir()
            self._send({"ok": True})

        elif path == "/open-index":
            index_path = os.path.join(PROJECT_DIR, "output", "index.html")
            if os.path.exists(index_path):
                os.startfile(index_path)
            self._send({"ok": True})

        elif path == "/pause":
            run_schtasks(["/change", "/tn", TASK_NAME, "/disable"])
            self._send({"ok": True, "paused": True})

        elif path == "/resume":
            run_schtasks(["/change", "/tn", TASK_NAME, "/enable"])
            self._send({"ok": True, "paused": False})

        elif path == "/status":
            paused = is_task_paused()
            self._send({"paused": paused})

        elif path == "/shutdown":
            self._send({"ok": True})
            threading.Thread(target=shutdown_server, daemon=True).start()

        else:
            self._send({"error": "unknown command"}, 404)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.end_headers()


def shutdown_server():
    time.sleep(0.3)
    httpd.shutdown()


def open_app_window(url: str):
    """Open URL in Chrome/Edge app mode at bottom-right corner."""
    browser_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    x, y = screen_bounds()
    for p in browser_paths:
        if os.path.exists(p):
            subprocess.Popen([
                p,
                f"--app={url}",
                f"--window-size=380,370",
                f"--window-position={x},{y}",
            ])
            return
    # Last resort: default browser
    os.startfile(url.replace("http://localhost:" + str(PORT),
                "http://127.0.0.1:" + str(PORT)))


def main():
    global date_str, httpd
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", type=str, default=date.today().isoformat())
    args = parser.parse_args()
    date_str = args.date

    item_count = get_item_count(date_str)

    # Clean up any stale instance
    kill_existing_server()

    # Start HTTP server
    HTTPServer.allow_reuse_address = True
    httpd = HTTPServer(("127.0.0.1", PORT), Handler)

    server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    server_thread.start()

    # Wait until server is accepting connections
    for _ in range(30):
        try:
            s = socket.create_connection(("127.0.0.1", PORT), timeout=0.3)
            s.close()
            break
        except (ConnectionRefusedError, OSError):
            time.sleep(0.1)

    # Generate static index.html for offline access
    try:
        index_html = build_index_html()
        index_path = os.path.join(PROJECT_DIR, "output", "index.html")
        with open(index_path, "w", encoding="utf-8") as f:
            f.write(index_html)
    except Exception:
        pass

    # Monkey-patch handler to also serve the notify HTML page
    original_do_GET = Handler.do_GET

    def do_GET_with_page(self):
        path = urlparse(self.path).path.rstrip("/")
        if path == "/notify":
            html_path = os.path.join(PROJECT_DIR, "notify.html")
            if os.path.exists(html_path):
                with open(html_path, "r", encoding="utf-8") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(content.encode("utf-8"))
            else:
                self._send({"error": "notify.html not found"}, 500)
        elif path == "/index":
            content = build_index_html()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(content.encode("utf-8"))
        else:
            original_do_GET(self)

    Handler.do_GET = do_GET_with_page  # type: ignore

    # Open Edge app window at bottom-right
    notify_url = (
        f"http://localhost:{PORT}/notify"
        f"?date={date_str}&count={item_count}"
    )
    open_app_window(notify_url)

    # Wait for /shutdown
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    except Exception:
        pass


if __name__ == "__main__":
    main()
