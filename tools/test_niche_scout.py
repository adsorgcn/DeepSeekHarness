# -*- coding: utf-8 -*-
"""niche-scout 随书脚本的行为测试（纯标准库、零网络、零钥匙、夹具驱动）。

覆盖：四个脚本与夹具齐；只用标准库；不碰任何搜索引擎的页面；钥匙在环境里时密码值不进输出 文件 缓存；没钥匙退出 2；
报价先于花钱（没 --yes 退出 3）；--mock 全程跑通并落齐文件；表头契约；首行三式；spend 契约；
矩阵单文件；输出里没有密码与 Basic 头；月缓存落库；五张卡；探路档。

用法: python -X utf8 tools/test_niche_scout.py （工作目录=仓库根）
"""
import ast
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = os.path.join(ROOT, ".dsh", "books", "niche-scout")
SCRIPTS = os.path.join(BOOK, "scripts")
FIX = os.path.join(SCRIPTS, "fixtures")
MAIN = os.path.join(SCRIPTS, "niche_scout.py")
FILES = ["niche_scout.py", "dfs_client.py", "domain_audit.py", "gate_report.py"]
DFS_FIXTURES = [
    "appendix_user_data.json",
    "keywords_data_google_trends_explore_live.json",
    "dataforseo_labs_google_keyword_suggestions_live.json",
    "serp_google_autocomplete_live_advanced.json",
    "keywords_data_google_ads_search_volume_live.json",
    "serp_google_organic_live_advanced.json",
    "dataforseo_labs_google_ranked_keywords_live.json",
    "dataforseo_labs_google_competitors_domain_live.json",
    "backlinks_summary_live.json",
]
FREE_FIXTURES = [
    "free_steam_featuredcategories.json",
    "free_steam_storesearch.json",
    "free_hn_show.json",
    "free_rdap_domain.json",
    "free_archive_cdx.json",
    "free_porkbun_pricing.json",
    "free_itunes_search.json",
]
FORBIDDEN_HOSTS = ["google.com/complete", "suggestqueries.google", "google.com/search", "bing.com/search",
                   "duckduckgo.com", "yandex.", "baidu.com/s?"]
RUN_FILES = ["01-seeds.tsv", "02-candidates.tsv", "03-volume.tsv", "04-serp-audit.tsv",
             "05-competitors.tsv", "06-matrix.html", "07-decision.md", "spend.json"]
VOLUME_COLS = ("keyword", "volume", "cpc", "competition", "source", "extremely_new", "signals")
SERP_COLS = ("keyword", "rank", "domain", "url", "title", "kind", "registered_days", "first_archive",
             "referring_domains", "ai_overview")
FIRST_LINE = re.compile(r"^(本轮不买域名不动手 0 个过线|探路档 没有月搜与前二十名 不押|过线 [1-3] 个 (「[^」]+」){1,3})")
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  -- {detail}" if detail and not cond else ""))


def rd(path):
    return io.open(path, encoding="utf-8", errors="replace").read()


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("DATAFORSEO_")}
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run(args, cwd, env=None):
    return subprocess.run([sys.executable, "-X", "utf8", MAIN] + args, cwd=cwd, env=env or clean_env(),
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)


def header(path):
    return rd(path).split("\n")[0].rstrip("\r").split("\t")


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


# ---- T01 T02 文件齐 夹具可解析 ------------------------------------------------------------------
missing = [f for f in FILES if not os.path.isfile(os.path.join(SCRIPTS, f))]
check("T01 four scripts present", not missing, f"missing {missing}")
bad_fix = []
for f in DFS_FIXTURES + FREE_FIXTURES:
    p = os.path.join(FIX, f)
    if not os.path.isfile(p):
        bad_fix.append(f + " missing")
        continue
    try:
        d = json.loads(rd(p))
    except Exception as e:  # noqa: BLE001
        bad_fix.append(f"{f} not json: {e}")
        continue
    if f in DFS_FIXTURES and not (isinstance(d, dict) and "tasks" in d and "status_code" in d):
        bad_fix.append(f + " lacks tasks/status_code")
check("T02 sixteen fixtures present and parse (dfs ones have tasks and status_code)", not bad_fix, "; ".join(bad_fix)[:400])

# ---- T03 只用标准库 T04 不碰搜索引擎页面 --------------------------------------------------------
local_mods = {f[:-3] for f in FILES}
nonstd = []
hosts = []
for f in FILES:
    p = os.path.join(SCRIPTS, f)
    if not os.path.isfile(p):
        continue
    src = rd(p)
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        nonstd.append(f"{f}: syntax error {e}")
        tree = None
    if tree is not None:
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module.split(".")[0]]
            for n in names:
                if n not in sys.stdlib_module_names and n not in local_mods:
                    nonstd.append(f"{f}: {n}")
    low = src.lower()
    for h in FORBIDDEN_HOSTS:
        if h in low:
            hosts.append(f"{f}: {h}")
check("T03 scripts import the standard library only", not nonstd, "; ".join(nonstd)[:400])
check("T04 scripts name no search engine result or autocomplete host", not hosts, "; ".join(hosts)[:400])

# ---- 行为：没钥匙退出 2；报价；闸门；全程 --mock --------------------------------------------------
tmp = tempfile.mkdtemp(prefix="niche-scout-test-")
try:
    r = run(["quote", "--direction", "pocket notebook", "--out", os.path.join(tmp, "nokey")], tmp)
    check("T06 quote without key, without --mock, without --free exits 2", r.returncode == 2,
          f"rc={r.returncode} {r.stderr[-300:]}")

    out_free = os.path.join(tmp, "free")
    r = run(["quote", "--direction", "pocket notebook", "--free", "--out", out_free], tmp)
    q = {}
    if r.returncode == 0 and os.path.isfile(os.path.join(out_free, "00-quote.json")):
        q = json.loads(rd(os.path.join(out_free, "00-quote.json")))
    check("T07 quote --free exits 0, mode free, est 0, balance null, no network needed", r.returncode == 0
          and q.get("mode") == "free" and q.get("est_total_usd") == 0 and q.get("balance_usd") is None,
          f"rc={r.returncode} q={str(q)[:200]} {r.stderr[-300:]}")

    out_paid = os.path.join(tmp, "paid")
    r = run(["quote", "--direction", "pocket notebook", "--mock", FIX, "--out", out_paid], tmp)
    q = {}
    if r.returncode == 0 and os.path.isfile(os.path.join(out_paid, "00-quote.json")):
        q = json.loads(rd(os.path.join(out_paid, "00-quote.json")))
    plan_ok = isinstance(q.get("plan"), list) and q.get("plan") and all(
        isinstance(s, dict) and s.get("path") and is_num(s.get("est_cost")) for s in q["plan"])
    check("T08 quote --mock exits 0: mode paid, prices_from user_data, est_total_usd > 0, balance_usd number, plan rows with path and est_cost",
          r.returncode == 0 and q.get("mode") == "paid" and q.get("prices_from") == "user_data"
          and is_num(q.get("est_total_usd")) and q.get("est_total_usd") > 0 and is_num(q.get("balance_usd")) and plan_ok,
          f"rc={r.returncode} q={str(q)[:300]} {r.stderr[-300:]}")

    r = run(["run", "--direction", "pocket notebook", "--mock", FIX, "--out", out_paid], tmp)
    check("T09 run without --yes exits 3 and writes no 03-volume.tsv (gate0: no nod, no spend)",
          r.returncode == 3 and not os.path.isfile(os.path.join(out_paid, "03-volume.tsv")),
          f"rc={r.returncode} {r.stderr[-300:]}")

    r = run(["run", "--direction", "pocket notebook", "--mock", FIX, "--out", out_paid, "--yes"], tmp)
    present = [f for f in RUN_FILES if os.path.isfile(os.path.join(out_paid, f))]
    check("T10 run --mock --yes exits 0 and writes 01..07 plus spend.json", r.returncode == 0 and len(present) == len(RUN_FILES),
          f"rc={r.returncode} present={present} {r.stderr[-400:]}")

    vol = os.path.join(out_paid, "03-volume.tsv")
    h = header(vol) if os.path.isfile(vol) else []
    months = [c for c in h if len(c) == 3 and c[0] == "m" and c[1:].isdigit()]
    check("T11 03-volume.tsv header has the contract columns and twelve month columns m01..m12",
          all(c in h for c in VOLUME_COLS) and months == [f"m{i:02d}" for i in range(1, 13)], f"header={h}")

    serp = os.path.join(out_paid, "04-serp-audit.tsv")
    h2 = header(serp) if os.path.isfile(serp) else []
    rows = [l for l in rd(serp).split("\n")[1:] if l.strip()] if os.path.isfile(serp) else []
    check("T12 04-serp-audit.tsv header has the contract columns and at least one row",
          all(c in h2 for c in SERP_COLS) and len(rows) >= 1, f"header={h2} rows={len(rows)}")

    dec = os.path.join(out_paid, "07-decision.md")
    first = rd(dec).split("\n")[0].rstrip("\r") if os.path.isfile(dec) else ""
    check("T13 07-decision.md first line is one of the three verbatim forms, at most three bets",
          bool(FIRST_LINE.match(first)), f"first={first!r}")

    sp = os.path.join(out_paid, "spend.json")
    s = json.loads(rd(sp)) if os.path.isfile(sp) else {}
    check("T14 spend.json: mode paid, actual_usd number >= 0, balance_before/after numbers, calls list with path and cost",
          s.get("mode") == "paid" and is_num(s.get("actual_usd")) and s["actual_usd"] >= 0
          and is_num(s.get("balance_before")) and is_num(s.get("balance_after")) and isinstance(s.get("calls"), list)
          and all(isinstance(c, dict) and c.get("path") and is_num(c.get("cost")) for c in s.get("calls", [])),
          f"spend={str(s)[:300]}")

    mx = os.path.join(out_paid, "06-matrix.html")
    t = rd(mx) if os.path.isfile(mx) else ""
    check("T15 06-matrix.html is one file: has a table, no external script, stylesheet or @import",
          "<table" in t and "<script src=" not in t and "stylesheet" not in t and "@import" not in t)

    leaks = []
    for f in os.listdir(out_paid) if os.path.isdir(out_paid) else []:
        p = os.path.join(out_paid, f)
        if os.path.isfile(p):
            body = rd(p)
            if "DATAFORSEO_PASSWORD=" in body or "Authorization: Basic" in body or "Authorization\": \"Basic" in body:
                leaks.append(f)
    check("T16 no run file carries a password assignment or a Basic auth header", not leaks, f"leaks={leaks}")

    sentinel = "SENTINEL-PW-7f3a9c"
    env_key = clean_env()
    env_key["DATAFORSEO_LOGIN"] = "tester@example.invalid"
    env_key["DATAFORSEO_PASSWORD"] = sentinel
    out_key = os.path.join(tmp, "withkey")
    r1 = run(["quote", "--direction", "pocket notebook", "--mock", FIX, "--out", out_key], tmp, env_key)
    r2 = run(["run", "--direction", "pocket notebook", "--mock", FIX, "--out", out_key, "--yes"], tmp, env_key)
    blobs = [r1.stdout, r1.stderr, r2.stdout, r2.stderr]
    for f in os.listdir(out_key) if os.path.isdir(out_key) else []:
        pth = os.path.join(out_key, f)
        if os.path.isfile(pth):
            blobs.append(io.open(pth, "rb").read().decode("utf-8", "replace"))
    cache_p = os.path.join(tmp, "niche-scout", "cache.sqlite")
    if os.path.isfile(cache_p):
        blobs.append(io.open(cache_p, "rb").read().decode("latin-1"))
    check("T05 with a key in the environment the password value never reaches stdout, stderr, a run file or the cache",
          r1.returncode == 0 and r2.returncode == 0 and not any(sentinel in b for b in blobs),
          f"rc={r1.returncode}/{r2.returncode} leaked={[i for i, b in enumerate(blobs) if sentinel in b]}")

    cache = os.path.join(tmp, "niche-scout", "cache.sqlite")
    tables = []
    if os.path.isfile(cache):
        con = sqlite3.connect(cache)
        tables = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
        con.close()
    check("T17 month cache niche-scout/cache.sqlite exists under the workspace with a volume_cache table",
          "volume_cache" in tables, f"cache={os.path.isfile(cache)} tables={tables}")

    r = run(["cards", "--mock", FIX], tmp)
    cards = []
    try:
        cards = json.loads(r.stdout.strip() or "[]")
    except Exception:  # noqa: BLE001
        cards = []
    check("T18 cards --mock prints a JSON list of exactly five cards with n, title, source, why",
          r.returncode == 0 and isinstance(cards, list) and len(cards) == 5
          and all(isinstance(c, dict) and c.get("title") and c.get("source") in ("steam", "hn") and c.get("why")
                  and c.get("n") == i + 1 for i, c in enumerate(cards)),
          f"rc={r.returncode} out={r.stdout[:300]!r} {r.stderr[-200:]}")

    r = run(["run", "--direction", "pocket notebook", "--free", "--mock", FIX, "--out", out_free, "--yes"], tmp)
    dec_f = os.path.join(out_free, "07-decision.md")
    sp_f = os.path.join(out_free, "spend.json")
    first_f = rd(dec_f).split("\n")[0].rstrip("\r") if os.path.isfile(dec_f) else ""
    s_f = json.loads(rd(sp_f)) if os.path.isfile(sp_f) else {}
    check("T19 run --free --mock --yes exits 0, first line is the scouting-pass line, spend is 0 and mode free",
          r.returncode == 0 and first_f.startswith("探路档 没有月搜与前二十名 不押") and s_f.get("mode") == "free"
          and s_f.get("actual_usd") == 0, f"rc={r.returncode} first={first_f!r} spend={str(s_f)[:200]} {r.stderr[-300:]}")

    r = run(["--help"], tmp)
    check("T20 --help exits 0 and documents cards, quote, run, --free, --sandbox, --mock, --yes",
          r.returncode == 0 and all(k in r.stdout for k in ("cards", "quote", "run", "--free", "--sandbox", "--mock", "--yes")),
          f"rc={r.returncode} {r.stdout[:300]!r}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

failed = [n for n, ok in RESULTS if not ok]
print("-" * 60)
print(f"SUMMARY: {len(RESULTS) - len(failed)}/{len(RESULTS)} passed" + (f"; FAILED: {', '.join(failed)}" if failed else "; ALL PASS"))
sys.exit(1 if failed else 0)
