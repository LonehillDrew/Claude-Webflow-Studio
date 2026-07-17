#!/usr/bin/env python3
"""
Tandem Flow Studio — test runner.

Serves the repo over HTTP and executes the real application code in headless
Chrome. The test page POSTs its results back to /__results, so the runner waits
for genuine completion rather than racing the load event.

Each suite runs its assertions twice inside the browser (two independent passes),
and the runner launches each suite twice as a separate browser process.
Delivery requires 2/2.

  Test 1  backend   — data model, _builtIn conversion, persistence, backup
  Test 2  frontend  — real DOM, tools, canvas render, dashboard, vault

Usage:  python3 tests/run-tests.py [backend|frontend]
Needs:  Google Chrome. No Node, no npm, no network.
"""
from __future__ import annotations

import http.server
import json
import queue
import socketserver
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]

GREEN, RED, DIM, BOLD, RESET = "\033[32m", "\033[31m", "\033[2m", "\033[1m", "\033[0m"

RESULTS: "queue.Queue[dict]" = queue.Queue()


def find_chrome() -> str:
    for c in CHROME_CANDIDATES:
        if Path(c).exists():
            return c
    print("Chrome not found. Install Google Chrome to run the suite.")
    sys.exit(2)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def log_message(self, *a):
        pass

    def do_POST(self):
        if self.path != "/__results":
            self.send_error(404)
            return
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n).decode("utf-8", "replace")
        try:
            RESULTS.put(json.loads(body))
        except json.JSONDecodeError as e:
            RESULTS.put({"state": "error", "error": f"bad JSON from page: {e}"})
        self.send_response(204)
        self.end_headers()


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def serve():
    httpd = Server(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def run_page(chrome: str, url: str, timeout: int = 180) -> dict:
    """Launch Chrome on a test page and wait for it to POST results back."""
    while not RESULTS.empty():
        RESULTS.get_nowait()

    proc = subprocess.Popen(
        [
            chrome,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            "--no-first-run",
            "--disable-extensions",
            "--hide-scrollbars",
            "--window-size=1440,900",
            url,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        return RESULTS.get(timeout=timeout)
    except queue.Empty:
        return {"state": "error", "error": f"no results posted within {timeout}s"}
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def report(res: dict, run_label: str) -> bool:
    if res.get("state") != "done":
        print(f"  {RED}RUN ERROR{RESET} {res.get('error')}")
        partial = res.get("partial")
        if partial:
            for f in partial.get("failures", []):
                print(f"      {RED}✗{RESET} {f}")
            print(f"      {DIM}(reached {partial.get('passed')} passing assertions){RESET}")
        return False

    good = True
    for key in ("pass1", "pass2"):
        p = res[key]
        total = p["passed"] + p["failed"]
        mark = f"{GREEN}ok{RESET}" if p["failed"] == 0 else f"{RED}FAIL{RESET}"
        print(f"  {run_label} {key}: {p['passed']}/{total} {mark}")
        for f in p["failures"]:
            print(f"      {RED}✗{RESET} {f}")
        if p["failed"]:
            good = False

    if not res.get("deterministic", True):
        print(f"  {RED}✗ non-deterministic between passes{RESET}")
        good = False
    return good


def run_suite(name: str, chrome: str, port: int) -> bool:
    url = f"http://127.0.0.1:{port}/tests/{name}.html"
    print(f"\n{BOLD}TEST — {name}{RESET}  {DIM}{url}{RESET}")
    all_ok = True
    for run_i in (1, 2):
        res = run_page(chrome, url)
        if not report(res, f"run{run_i}"):
            all_ok = False
    print(f"  → {name}: {GREEN + '2/2 PASS' + RESET if all_ok else RED + 'FAIL' + RESET}")
    return all_ok


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    chrome = find_chrome()
    httpd, port = serve()
    try:
        suites = ["backend", "frontend"] if which == "all" else [which]
        results = {s: run_suite(s, chrome, port) for s in suites}
    finally:
        httpd.shutdown()

    print(f"\n{BOLD}{'=' * 52}{RESET}")
    for s, okv in results.items():
        print(f"  {s:<10} {GREEN + '2/2 PASS' + RESET if okv else RED + 'FAIL' + RESET}")
    print(f"{BOLD}{'=' * 52}{RESET}")
    sys.exit(0 if all(results.values()) else 1)


if __name__ == "__main__":
    main()
