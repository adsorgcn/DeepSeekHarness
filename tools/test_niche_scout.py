# -*- coding: utf-8 -*-
"""niche-scout 随书脚本的行为测试 1.3（纯标准库、零网络、零钥匙、夹具驱动）。

二十项契约（T01 到 T20）加三十二项行为（T21 到 T52）。行为项的期望值全部从 scripts/fixtures/ 现算：
脚本必须按内层书 M1 到 M5 的算法从同一份夹具得出同样的候选、月搜、入围、前排、五维分与首行。
十七份夹具按 sha256 钉死：DataForSEO 沙盒与一份 live 的 organic 真响应（Google 现在把结果链接包成 google.com/goto，
真实主机名在 breadcrumb 里）、IANA 的 RDAP 引导表、六个免钥源。脚本每一次出站都记进 <out>/calls.jsonl，
测试据此核请求的字段名、任务数、RDAP 的服务器与可注册域名。
1.3 加两项：--sandbox 用自己的月缓存文件 niche-scout/cache.sandbox.sqlite，沙盒的假数据不再污染 live 的缓存（T51）；
organic 行的 url 是 google.com/goto 转发而 breadcrumb 与 website_name 都认不出主机时，domain 写 unknown，不查 RDAP 不查存档，
不参与竞争分（T52）。

用法: python -X utf8 tools/test_niche_scout.py （工作目录=仓库根）
"""
import ast
import csv
import datetime
import hashlib
import io
import json
import math
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = os.path.join(ROOT, ".dsh", "books", "niche-scout")
SCRIPTS = os.path.join(BOOK, "scripts")
FIX = os.path.join(SCRIPTS, "fixtures")
MAIN = os.path.join(SCRIPTS, "niche_scout.py")
FILES = ["niche_scout.py", "dfs_client.py", "domain_audit.py", "gate_report.py"]
FIX_SHA = {
    "appendix_user_data.json": "4f6c362eddb6",
    "backlinks_summary_live.json": "ddf327d7e958",
    "dataforseo_labs_google_competitors_domain_live.json": "89be725cef67",
    "dataforseo_labs_google_keyword_suggestions_live.json": "203a1186b945",
    "dataforseo_labs_google_ranked_keywords_live.json": "320b1353f252",
    "free_archive_cdx.json": "37517e5f3dc6",
    "free_hn_show.json": "faf9c2f930ef",
    "free_itunes_search.json": "b50693a3da43",
    "free_porkbun_pricing.json": "57710632f3fe",
    "free_rdap_bootstrap.json": "fe5784ddf4b7",
    "free_rdap_domain.json": "d99ef01c6e72",
    "free_steam_featuredcategories.json": "c16515764836",
    "free_steam_storesearch.json": "a42f6b1302b6",
    "keywords_data_google_ads_search_volume_live.json": "bad0120df3ab",
    "keywords_data_google_trends_explore_live.json": "c32d841eaa29",
    "serp_google_autocomplete_live_advanced.json": "4a4c910017b5",
    "serp_google_organic_live_advanced.json": "9e57de3c067d",
}
DFS_FIXTURES = [k for k in FIX_SHA if not k.startswith("free_")]
FORBIDDEN_HOSTS = ["google.com/complete", "suggestqueries.google", "google.com/search", "bing.com/search", "duckduckgo.com", "yandex.", "baidu.com/s?", "rdap.org/"]
RUN_FILES = ["01-seeds.tsv", "02-candidates.tsv", "03-volume.tsv", "04-serp-audit.tsv", "05-competitors.tsv", "06-matrix.html", "07-decision.md", "spend.json", "facts.json", "error.log", "calls.jsonl"]
MONTHS = ["m%02d" % i for i in range(1, 13)]
VOLUME_COLS = ["keyword", "volume", "cpc", "competition", "source"] + MONTHS + ["extremely_new", "signals"]
SERP_COLS = ["keyword", "rank", "domain", "url", "title", "kind", "registered_days", "first_archive", "referring_domains", "ai_overview"]
TLDS = ("com", "io", "ai", "app", "co", "net", "org")
SECOND_LEVEL = {"co.uk", "org.uk", "ac.uk", "gov.uk", "me.uk", "com.au", "net.au", "org.au", "co.nz", "co.jp", "ne.jp", "or.jp", "co.za",
                "com.br", "com.cn", "com.tw", "com.hk", "co.in", "co.kr", "com.mx", "com.ar", "com.sg", "com.my", "com.tr", "co.id", "com.ua"}
DIMS = ["需求", "竞争", "商业", "新鲜", "可做"]
FIRST_LINE = re.compile(r"^(本轮不买域名不动手 0 个过线|探路档 没有月搜与前二十名 不押|过线 [1-3] 个 (「[^」]+」){1,3})$")
BRAND_NEWS = ("login", "log in", "sign in", "signin", "official", "wikipedia", "news", "youtube", "reddit", "amazon")
P = {"trends": "keywords_data/google_trends/explore/live", "sugg": "dataforseo_labs/google/keyword_suggestions/live", "ac": "serp/google/autocomplete/live/advanced",
     "vol": "keywords_data/google_ads/search_volume/live", "serp": "serp/google/organic/live/advanced", "ranked": "dataforseo_labs/google/ranked_keywords/live",
     "comp": "dataforseo_labs/google/competitors_domain/live", "bl": "backlinks/summary/live"}
PRICE_KEYS = {P["serp"]: ("serp", "live", "advanced"), P["ac"]: ("serp", "live", "advanced"), P["trends"]: ("keywords_data", "explore", "live"),
              P["vol"]: ("keywords_data", "google_ads", "search_volume", "live"), P["sugg"]: ("dataforseo_labs", "keyword_suggestions", "live"),
              P["ranked"]: ("dataforseo_labs", "ranked_keywords", "live"), P["comp"]: ("dataforseo_labs", "competitors_domain", "live"), P["bl"]: ("backlinks", "summary", "live")}
DIRECTION = "pocket notebook"
SEEDS = "field notes,bullet journal"
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  -- {str(detail)[:600]}" if detail and not cond else ""))


def rd(path):
    return io.open(path, encoding="utf-8", errors="replace").read()


def jl(path):
    return json.loads(rd(path))


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("DATAFORSEO_")}
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run(args, cwd, env=None):
    return subprocess.run([sys.executable, "-X", "utf8", MAIN] + args, cwd=cwd, env=env or clean_env(), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)


def tsv(path):
    if not os.path.isfile(path):
        return [], []
    with io.open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f, delimiter="\t"))
    return (rows[0] if rows else []), [dict(zip(rows[0], r)) for r in rows[1:] if r]


def calls_log(out):
    p = os.path.join(out, "calls.jsonl")
    if not os.path.isfile(p):
        return []
    return [json.loads(l) for l in rd(p).split("\n") if l.strip()]


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def fnum(x):
    try:
        if x in ("", None, "na", "unknown", "none", "free", "taken"):
            return None
        return float(x)
    except (TypeError, ValueError):
        return None


def write_json(path, obj):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


# ---- the algorithm, verbatim: scripts must agree with these -------------------------------------------------------------
def months_last12(monthly):
    rows = []
    for m in monthly or []:
        try:
            rows.append((int(m.get("year")), int(m.get("month")), m.get("search_volume")))
        except (TypeError, ValueError):
            continue
    rows.sort()
    vals = [("" if v is None else v) for _, _, v in rows][-12:]
    return [""] * (12 - len(vals)) + vals


def filter_reason(kw):
    k = kw.lower()
    if "near me" in k:
        return "local"
    if any(t in k for t in BRAND_NEWS):
        return "brand_or_news"
    return ""


def last_token(kw):
    toks = re.findall(r"[a-z0-9]+", kw.lower())
    return toks[-1] if toks else kw.lower()


def domain_name(kw):
    return re.sub(r"[^a-z0-9]", "", kw.lower())


def host_of(item):
    bc = str(item.get("breadcrumb") or "").strip()
    host = ""
    if bc:
        first = bc.split(" ")[0].split("›")[0].strip()
        if "://" in first:
            host = urllib.parse.urlsplit(first).hostname or ""
        elif re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", first.lower()):
            host = first.lower()
    if not host:
        wn = str(item.get("website_name") or "").strip().lower()
        if re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", wn):
            host = wn
    if not host:
        u = urllib.parse.urlsplit(str(item.get("url") or ""))
        uh = (u.hostname or "").lower()
        uh = uh[4:] if uh.startswith("www.") else uh
        if not (uh == "google.com" and u.path.startswith("/goto")):
            host = str(item.get("domain") or "").strip().lower()
    return host[4:] if host.startswith("www.") else host


def registrable(host):
    h = (host or "").lower().strip(".")
    if h.startswith("www."):
        h = h[4:]
    parts = h.split(".")
    if len(parts) <= 2:
        return h
    if ".".join(parts[-2:]) in SECOND_LEVEL:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def demand_score(months, extremely_new):
    vals = [v for v in (fnum(m) for m in months) if v is not None]
    score = 0
    if len(vals) >= 4:
        ra = sum(vals[-3:]) / 3
        base = vals[:-3]
        ba = sum(base) / len(base)
        if ba > 0:
            ratio = ra / ba
            score = 2 if ratio >= 1.3 else (1 if ratio >= 0.95 else 0)
        elif ra > 0:
            score = 2
    return max(score, 1) if extremely_new else score


def competition_score(tool_rows):
    best = None
    for r in tool_rows:
        d = fnum(r.get("registered_days"))
        if d is None:
            continue
        if best is None or d < best[0]:
            best = (d, fnum(r.get("referring_domains")))
    if best is None:
        return 0
    d, rdm = best
    if d <= 730 and rdm is not None and rdm <= 50:
        return 2
    return 1 if d <= 1095 else 0


def commerce_score(cpc, paid):
    c = fnum(cpc) or 0.0
    return 2 if (c >= 1.0 or paid >= 2) else (1 if c >= 0.3 else 0)


def fresh_score(ac, new14):
    return (1 if ac >= 3 else 0) + (1 if new14 >= 1 else 0)


def doable_score(table, store_hit):
    any_free = any(table.get(t) == "free" for t in ("com", "io", "ai"))
    return 2 if (any_free and not store_hit) else (1 if (any_free or not store_hit) else 0)


def old_redo(row):
    d = fnum(row.get("registered_days"))
    if d is None:
        return True
    fa = str(row.get("first_archive") or "")
    reg_year = (datetime.date.today() - datetime.timedelta(days=d)).year
    return fa.isdigit() and int(fa) <= reg_year - 2


def fixture(name, fix_dir=None):
    return jl(os.path.join(fix_dir or FIX, name + ".json"))


class Expect:
    """从一个夹具目录推出的期望值。"""

    def __init__(self, fix_dir):
        self.fix = fix_dir
        ud = fixture("appendix_user_data", fix_dir)["tasks"][0]["result"][0]
        self.balance = ud["money"]["balance"]
        self.prices = {}
        for path, keys in PRICE_KEYS.items():
            node = ud["price"]
            for k in keys:
                node = node[k]
            entries = node["priority_normal"]
            self.prices[path] = (sum(e["cost"] for e in entries if e["cost_type"] == "per_request"), sum(e["cost"] for e in entries if e["cost_type"] == "per_result"))
        boot = fixture("free_rdap_bootstrap", fix_dir)
        self.boot = {}
        for tlds, urls in boot["services"]:
            base = next((u for u in urls if str(u).startswith("https://")), urls[0])
            for t in tlds:
                self.boot[t.lower()] = base if base.endswith("/") else base + "/"
        rdap = fixture("free_rdap_domain", fix_dir)
        reg = [e for e in rdap["events"] if e["eventAction"] == "registration"][0]["eventDate"][:10]
        self.days = (datetime.date.today() - datetime.date.fromisoformat(reg)).days
        cdx = fixture("free_archive_cdx", fix_dir)
        stamps = [str(r[0]) for r in cdx[1:]] if isinstance(cdx, list) and len(cdx) > 1 else []
        self.archive = min(stamps)[:4] if stamps else "none"
        self.rd = fixture("backlinks_summary_live", fix_dir)["tasks"][0]["result"][0]["referring_domains"]
        og = fixture("serp_google_organic_live_advanced", fix_dir)["tasks"][0]["result"][0]["items"]
        self.organic = [it for it in og if it.get("type") == "organic"]
        self.hosts = [host_of(it) or "unknown" for it in self.organic]
        self.ai = any(it.get("type") == "ai_overview" for it in og)
        self.paid = sum(1 for it in og if it.get("type") == "paid")
        self.ac = sum(1 for it in fixture("serp_google_autocomplete_live_advanced", fix_dir)["tasks"][0]["result"][0]["items"] if it.get("type") == "autocomplete")
        sg = fixture("dataforseo_labs_google_keyword_suggestions_live", fix_dir)["tasks"][0]
        self.sugg = [(it["keyword"], it.get("keyword_info") or {}) for it in ((sg.get("result") or [{}])[0].get("items") or [])] if sg.get("status_code") == 20000 else []
        tr = fixture("keywords_data_google_trends_explore_live", fix_dir)["tasks"][0]["result"][0]["items"]
        self.trends = []
        for it in tr:
            if it.get("type") == "google_trends_queries_list":
                d = it.get("data") or {}
                for lst in ("rising", "top"):
                    for q in (d.get(lst) or []):
                        self.trends.append(q.get("query") if isinstance(q, dict) else q)
        self.sv = {str(r["keyword"]).lower(): r for r in fixture("keywords_data_google_ads_search_volume_live", fix_dir)["tasks"][0]["result"] if r.get("search_volume") is not None}
        self.hn = [h["title"] for h in fixture("free_hn_show", fix_dir)["hits"]]
        self.steam = [it["name"] for it in fixture("free_steam_featuredcategories", fix_dir)["new_releases"]["items"]]
        pb = fixture("free_porkbun_pricing", fix_dir)["pricing"]
        self.porkbun = {t: str(pb[t]["registration"]) for t in TLDS if t in pb}
        self.store_steam = [x["name"] for x in fixture("free_steam_storesearch", fix_dir).get("items") or []]
        self.store_itunes = [x["trackName"] for x in fixture("free_itunes_search", fix_dir).get("results") or []]
        self.ranked = fixture("dataforseo_labs_google_ranked_keywords_live", fix_dir)["tasks"][0]["result"][0]["items"]
        self.comp = fixture("dataforseo_labs_google_competitors_domain_live", fix_dir)["tasks"][0]["result"][0]["items"]
        tok = last_token(DIRECTION)
        self.user_seeds = [DIRECTION] + [s.strip() for s in SEEDS.split(",")]
        self.n_expand = min(3, len(self.user_seeds))
        self.hs_titles = [t.lower() for t in self.hn if tok in t.lower()] + [t.lower() for t in self.steam if tok in t.lower()]
        self.cands, seen = [], set()
        trends_q = []
        for q in self.trends:
            trends_q.append(q)
        for kw, src in [(s, "user") for s in self.user_seeds] + [(q, "trends") for q in trends_q * self.n_expand] + [(k, "suggestions") for k, _ in self.sugg * self.n_expand]:
            if not kw or kw.lower() in seen:
                continue
            seen.add(kw.lower())
            r = filter_reason(kw)
            self.cands.append({"keyword": kw, "source": src, "kept": "no" if r else "yes", "reason": r})
        self.kept = [c["keyword"] for c in self.cands if c["kept"] == "yes"]
        labs = {k.lower(): ki for k, ki in self.sugg if ki.get("search_volume") is not None}
        self.vol = {}
        for k in self.kept:
            kl = k.lower()
            if kl in self.sv:
                r = self.sv[kl]
                self.vol[k] = {"volume": r["search_volume"], "cpc": r.get("cpc"), "competition": r.get("competition"), "source": "google_ads", "months": months_last12(r.get("monthly_searches"))}
            elif kl in labs:
                ki = labs[kl]
                self.vol[k] = {"volume": ki["search_volume"], "cpc": ki.get("cpc"), "competition": ki.get("competition"), "source": "labs", "months": months_last12(ki.get("monthly_searches"))}
            else:
                self.vol[k] = {"volume": "", "cpc": "", "competition": "", "source": "none", "months": [""] * 12}
        withvol = sorted([k for k in self.kept if fnum(self.vol[k]["volume"]) and fnum(self.vol[k]["volume"]) > 0], key=lambda k: -fnum(self.vol[k]["volume"]))
        self.zero = [k for k in self.kept if k not in withvol][:5]
        self.probe = withvol[:12] + self.zero
        self.tld_table = {t: ("taken" if t in self.boot else "unknown") for t in TLDS}
        self.new14_sweep = sum(1 for t in TLDS if t in self.boot) * (1 if self.days <= 14 else 0)
        self.hos = {k: ("yes" if any(last_token(k) in t for t in self.hs_titles) else "no") for k in self.probe}
        self.new_words = [k for k in self.zero if ((self.ac >= 3) + (self.new14_sweep >= 2) + (self.hos[k] == "yes")) >= 2]
        self.shortlist = (self.new_words + [k for k in withvol if k not in self.new_words])[:12]
        self.store_hits = {}
        for k in self.shortlist:
            key = domain_name(k)
            self.store_hits[k] = [n for n in self.store_steam + self.store_itunes if n and re.sub(r"[^a-z0-9]", "", n.lower()) == key]
        self.young_domains = sorted({registrable(h) for h in self.hosts if registrable(h).rsplit(".", 1)[-1] in self.boot and self.days <= 730})

    def host_days(self, host):
        return str(self.days) if host != "unknown" and registrable(host).rsplit(".", 1)[-1] in self.boot else "unknown"

    def host_rd(self, host):
        return str(self.rd) if (host != "unknown" and registrable(host).rsplit(".", 1)[-1] in self.boot and self.days <= 730) else "na"

    def dims_for(self, k, tool_rows):
        v = self.vol[k]
        d = {"需求": demand_score(v["months"], k in self.new_words), "竞争": competition_score([r for r in tool_rows if not old_redo(r)]),
             "商业": commerce_score(v["cpc"], self.paid), "新鲜": fresh_score(self.ac, self.new14_sweep), "可做": doable_score(self.tld_table, bool(self.store_hits[k]))}
        total = sum(d.values())
        return d, total, (d["竞争"] >= 2 and total >= 7)


def parse_dims(dec_text):
    out = {}
    sec = dec_text.split("## 五维表", 1)[1].split("## ", 1)[0] if "## 五维表" in dec_text else ""
    for line in sec.split("\n"):
        if not line.startswith("| ") or line.startswith("| 词") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 7:
            try:
                out[cells[0]] = ({DIMS[i]: int(cells[1 + i]) for i in range(5)}, int(cells[6]))
            except ValueError:
                continue
    return out


def fill_kind(path, tool_host):
    _, rows = tsv(path)
    rows2 = []
    for x in rows:
        x = dict(x)
        x["kind"] = "tool" if x["domain"] == tool_host else "brand"
        rows2.append(x)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(SERP_COLS) + "\n")
        for x in rows2:
            f.write("\t".join(x[c] for c in SERP_COLS) + "\n")
    return rows2


# ---- static ---------------------------------------------------------------------------------------------------------
missing = [f for f in FILES if not os.path.isfile(os.path.join(SCRIPTS, f))]
check("T01 four scripts present", not missing, f"missing {missing}")
bad = []
for f in FIX_SHA:
    p = os.path.join(FIX, f)
    if not os.path.isfile(p):
        bad.append(f + " missing")
        continue
    try:
        d = json.loads(rd(p))
    except Exception as e:  # noqa: BLE001
        bad.append(f"{f} not json: {e}")
        continue
    if f in DFS_FIXTURES and not (isinstance(d, dict) and "tasks" in d and "status_code" in d):
        bad.append(f + " lacks tasks/status_code")
check("T02 seventeen fixtures present and parse (dfs ones have tasks and status_code)", not bad, "; ".join(bad))
local_mods = {f[:-3] for f in FILES}
nonstd, hosts = [], []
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
    for h in FORBIDDEN_HOSTS:
        if h in src.lower():
            hosts.append(f"{f}: {h}")
check("T03 scripts import the standard library only", not nonstd, "; ".join(nonstd))
check("T04 scripts name no search engine result or autocomplete host, and no rdap.org (authoritative RDAP only)", not hosts, "; ".join(hosts))
sha_bad = []
for f, want in FIX_SHA.items():
    p = os.path.join(FIX, f)
    if os.path.isfile(p):
        got = hashlib.sha256(io.open(p, "rb").read().replace(b"\r\n", b"\n")).hexdigest()
        if not got.startswith(want):
            sha_bad.append(f"{f} {got[:12]}")
check("T21 seventeen fixtures match the pinned sha256 (LF)", not sha_bad, " ".join(sha_bad))

E = None
try:
    E = Expect(FIX)
except Exception as e:  # noqa: BLE001
    check("T00 fixtures readable for expectations", False, repr(e))

tmp = tempfile.mkdtemp(prefix="niche-scout-test-")
try:
    r = run(["quote", "--direction", DIRECTION, "--out", os.path.join(tmp, "nokey")], tmp)
    check("T06 quote without key, without --mock, without --free exits 2", r.returncode == 2, f"rc={r.returncode} {r.stderr[-300:]}")
    out_free = os.path.join(tmp, "free")
    r = run(["quote", "--direction", DIRECTION, "--free", "--out", out_free], tmp)
    q = jl(os.path.join(out_free, "00-quote.json")) if r.returncode == 0 and os.path.isfile(os.path.join(out_free, "00-quote.json")) else {}
    check("T07 quote --free exits 0, mode free, est 0, balance null, no network needed", r.returncode == 0 and q.get("mode") == "free" and q.get("est_total_usd") == 0 and q.get("balance_usd") is None, f"rc={r.returncode} q={str(q)[:200]} {r.stderr[-300:]}")
    out_paid = os.path.join(tmp, "paid")
    r = run(["quote", "--direction", DIRECTION, "--seeds", SEEDS, "--mock", FIX, "--out", out_paid], tmp)
    q = jl(os.path.join(out_paid, "00-quote.json")) if r.returncode == 0 and os.path.isfile(os.path.join(out_paid, "00-quote.json")) else {}
    plan = q.get("plan") if isinstance(q.get("plan"), list) else []
    check("T08 quote --mock exits 0: mode paid, prices_from user_data, est_total_usd > 0, balance_usd from the fixture, plan rows with path and est_cost",
          r.returncode == 0 and q.get("mode") == "paid" and q.get("prices_from") == "user_data" and is_num(q.get("est_total_usd")) and q["est_total_usd"] > 0
          and E is not None and q.get("balance_usd") == E.balance and plan and all(isinstance(s, dict) and s.get("path") and is_num(s.get("est_cost")) for s in plan), f"rc={r.returncode} q={str(q)[:300]} {r.stderr[-300:]}")
    if E is not None:
        n = E.n_expand
        want = [("trends", P["trends"], n, 0), ("suggestions", P["sugg"], n, 100 * n), ("autocomplete", P["ac"], 12, 0), ("volume", P["vol"], 1, 0),
                ("serp", P["serp"], 28, 0), ("ranked", P["ranked"], 3, 300), ("competitors", P["comp"], 1, 20), ("backlinks", P["bl"], 3, 3)]
        exp_total, ok22 = 0.0, len(plan) == 8
        for i, (step, path, tasks, items) in enumerate(want):
            if i >= len(plan):
                ok22 = False
                break
            s = plan[i]
            req, item = E.prices[path]
            est = round(tasks * req + items * item, 6)
            exp_total += est
            if not (s.get("step") == step and s.get("path") == path and s.get("tasks") == tasks and s.get("items") == items and abs(float(s.get("unit_request", -1)) - req) < 1e-9
                    and abs(float(s.get("unit_item", -1)) - item) < 1e-9 and abs(float(s.get("est_cost", -1)) - est) < 1e-6):
                ok22 = False
        check("T22 quote plan: eight steps in order; trends and suggestions one task per user seed up to three; unit prices read from the user_data price block; est_total is their sum",
              ok22 and abs(float(q.get("est_total_usd", -1)) - round(exp_total, 6)) < 1e-6, f"plan={json.dumps(plan, ensure_ascii=False)[:600]} exp_total={exp_total}")
    r = run(["run", "--direction", DIRECTION, "--seeds", SEEDS, "--mock", FIX, "--out", out_paid], tmp)
    check("T09 run without --yes exits 3 and writes no 03-volume.tsv (gate0: no nod, no spend)", r.returncode == 3 and not os.path.isfile(os.path.join(out_paid, "03-volume.tsv")), f"rc={r.returncode} {r.stderr[-300:]}")
    r = run(["run", "--direction", DIRECTION, "--seeds", SEEDS, "--mock", FIX, "--out", out_paid, "--yes"], tmp)
    present = [f for f in RUN_FILES if os.path.isfile(os.path.join(out_paid, f))]
    check("T10 run --mock --yes exits 0 and writes 01..07, facts.json, spend.json, error.log and calls.jsonl", r.returncode == 0 and len(present) == len(RUN_FILES), f"rc={r.returncode} present={present} {r.stderr[-500:]}")
    vh, vrows = tsv(os.path.join(out_paid, "03-volume.tsv"))
    check("T11 03-volume.tsv header is exactly the contract columns, twelve month columns m01..m12 in order", vh == VOLUME_COLS, f"header={vh}")
    sh, srows = tsv(os.path.join(out_paid, "04-serp-audit.tsv"))
    check("T12 04-serp-audit.tsv header is exactly the contract columns and has rows", sh == SERP_COLS and len(srows) >= 1, f"header={sh} rows={len(srows)}")
    dec = rd(os.path.join(out_paid, "07-decision.md")) if os.path.isfile(os.path.join(out_paid, "07-decision.md")) else ""
    first = dec.split("\n")[0].rstrip("\r")
    check("T13 07-decision.md first line is one of the three verbatim forms, at most three bets", bool(FIRST_LINE.match(first)), f"first={first!r}")
    s = jl(os.path.join(out_paid, "spend.json")) if os.path.isfile(os.path.join(out_paid, "spend.json")) else {}
    check("T14 spend.json: mode paid, actual_usd number >= 0, balance_before/after numbers, calls list with path and cost",
          s.get("mode") == "paid" and is_num(s.get("actual_usd")) and s["actual_usd"] >= 0 and is_num(s.get("balance_before")) and is_num(s.get("balance_after"))
          and isinstance(s.get("calls"), list) and all(isinstance(c, dict) and c.get("path") and is_num(c.get("cost")) for c in s.get("calls", [])), f"spend={str(s)[:300]}")
    mx = rd(os.path.join(out_paid, "06-matrix.html")) if os.path.isfile(os.path.join(out_paid, "06-matrix.html")) else ""
    check("T15 06-matrix.html is one file: has a table, no external script, stylesheet or @import", "<table" in mx and "<script src=" not in mx and "stylesheet" not in mx and "@import" not in mx)
    leaks = [f for f in os.listdir(out_paid) if os.path.isfile(os.path.join(out_paid, f)) and ("DATAFORSEO_PASSWORD=" in rd(os.path.join(out_paid, f)) or "Authorization: Basic" in rd(os.path.join(out_paid, f)))]
    check("T16 no run file carries a password assignment or a Basic auth header", not leaks, f"leaks={leaks}")
    sentinel = "SENTINEL-PW-7f3a9c"
    env_key = clean_env()
    env_key["DATAFORSEO_LOGIN"] = "tester@example.invalid"
    env_key["DATAFORSEO_PASSWORD"] = sentinel
    out_key = os.path.join(tmp, "withkey")
    r1 = run(["quote", "--direction", DIRECTION, "--mock", FIX, "--out", out_key], tmp, env_key)
    r2 = run(["run", "--direction", DIRECTION, "--mock", FIX, "--out", out_key, "--yes"], tmp, env_key)
    blobs = [r1.stdout, r1.stderr, r2.stdout, r2.stderr] + [io.open(os.path.join(out_key, f), "rb").read().decode("utf-8", "replace") for f in os.listdir(out_key) if os.path.isfile(os.path.join(out_key, f))]
    cache_p = os.path.join(tmp, "niche-scout", "cache.sqlite")
    if os.path.isfile(cache_p):
        blobs.append(io.open(cache_p, "rb").read().decode("latin-1"))
    check("T05 with a key in the environment the password value never reaches stdout, stderr, a run file, calls.jsonl or the cache", r1.returncode == 0 and r2.returncode == 0 and not any(sentinel in b for b in blobs),
          f"rc={r1.returncode}/{r2.returncode} leaked={[i for i, b in enumerate(blobs) if sentinel in b]}")
    tables = []
    if os.path.isfile(cache_p):
        con = sqlite3.connect(cache_p)
        tables = [x[0] for x in con.execute("select name from sqlite_master where type='table'")]
        con.close()
    check("T17 month cache niche-scout/cache.sqlite exists under the workspace with a volume_cache table", "volume_cache" in tables, f"tables={tables}")
    r = run(["cards", "--mock", FIX], tmp)
    try:
        cards = json.loads(r.stdout.strip() or "[]")
    except Exception:  # noqa: BLE001
        cards = []
    check("T18 cards --mock prints a JSON list of exactly five cards: three Steam new releases then two Show HN titles, n 1..5",
          r.returncode == 0 and isinstance(cards, list) and len(cards) == 5 and E is not None and [c.get("title") for c in cards] == E.steam[:3] + E.hn[:2]
          and [c.get("source") for c in cards] == ["steam"] * 3 + ["hn"] * 2 and all(c.get("n") == i + 1 and c.get("why") for i, c in enumerate(cards)), f"rc={r.returncode} out={r.stdout[:300]!r}")
    r = run(["run", "--direction", DIRECTION, "--seeds", SEEDS, "--free", "--mock", FIX, "--out", out_free, "--yes"], tmp)
    dec_f = rd(os.path.join(out_free, "07-decision.md")).split("\n")[0] if os.path.isfile(os.path.join(out_free, "07-decision.md")) else ""
    s_f = jl(os.path.join(out_free, "spend.json")) if os.path.isfile(os.path.join(out_free, "spend.json")) else {}
    _, cf = tsv(os.path.join(out_free, "02-candidates.tsv"))
    _, vf = tsv(os.path.join(out_free, "03-volume.tsv"))
    _, sf = tsv(os.path.join(out_free, "04-serp-audit.tsv"))
    check("T19 run --free: exits 0, scouting-pass first line, spend 0 and no paid call, candidates are the user seeds only, volume rows source none, no SERP rows",
          r.returncode == 0 and dec_f.startswith("探路档 没有月搜与前二十名 不押") and s_f.get("mode") == "free" and s_f.get("actual_usd") == 0 and s_f.get("calls") == []
          and E is not None and [c["keyword"] for c in cf] == E.user_seeds and all(v["source"] == "none" for v in vf) and len(vf) == len(E.user_seeds) and sf == [],
          f"rc={r.returncode} first={dec_f!r} spend={str(s_f)[:200]} cands={[c['keyword'] for c in cf]} {r.stderr[-300:]}")
    r = run(["--help"], tmp)
    check("T20 --help exits 0 and documents cards, quote, run, decide, --free, --sandbox, --mock, --yes", r.returncode == 0 and all(k in r.stdout for k in ("cards", "quote", "run", "decide", "--free", "--sandbox", "--mock", "--yes")), f"rc={r.returncode} {r.stdout[:300]!r}")

    if E is not None:
        _, seeds_rows = tsv(os.path.join(out_paid, "01-seeds.tsv"))
        exp_seeds = [(s, "user") for s in E.user_seeds] + [(t, "hn") for t in E.hn if last_token(DIRECTION) in t.lower()] + [(t, "steam") for t in E.steam if last_token(DIRECTION) in t.lower()]
        check("T23 01-seeds.tsv: the direction and --seeds as user rows, then Show HN titles and Steam new releases containing the direction's last word",
              [(x["seed"], x["source"]) for x in seeds_rows] == exp_seeds, f"got={[(x['seed'], x['source']) for x in seeds_rows]} exp={exp_seeds}")
        _, crows = tsv(os.path.join(out_paid, "02-candidates.tsv"))
        check("T24 02-candidates.tsv: user seeds, trends queries, then suggestions; deduplicated; kept/reason by the brand-news and local filter",
              [(c["keyword"], c["source"], c["kept"], c["reason"]) for c in crows] == [(c["keyword"], c["source"], c["kept"], c["reason"]) for c in E.cands],
              f"got={[(c['keyword'], c['source'], c['kept'], c['reason']) for c in crows][:8]} exp={[(c['keyword'], c['source'], c['kept'], c['reason']) for c in E.cands][:8]}")
        vmap = {v["keyword"]: v for v in vrows}
        ok25, det = [v["keyword"] for v in vrows] == E.kept, []
        for k in E.kept:
            v, ev = vmap.get(k), E.vol[k]
            if v is None:
                ok25 = False
                det.append(k + " missing")
                continue
            months_ok = [v[m] for m in MONTHS] == [str(x) for x in ev["months"]]
            vol_ok = v["volume"] == str(ev["volume"]) and v["source"] == ev["source"] and v["cpc"] == ("" if ev["cpc"] in (None, "") else str(ev["cpc"]))
            new_ok = v["extremely_new"] == ("yes" if k in E.new_words else "no")
            sig_ok = (v["signals"] == "" and k not in E.probe) or (k in E.probe and v["signals"] == "autocomplete_count=%d;new_domains_14d=%d;hn_or_steam=%s" % (E.ac, E.new14_sweep, E.hos[k]))
            if not (months_ok and vol_ok and new_ok and sig_ok):
                ok25 = False
                det.append(f"{k}: months={months_ok} vol={vol_ok} new={new_ok} sig={sig_ok} got={dict((c, v[c]) for c in ('volume', 'cpc', 'source', 'extremely_new', 'signals'))}")
        check("T25 03-volume.tsv: one row per kept candidate in order; google_ads else labs (keyword_info) else none; m01..m12 the last twelve months oldest first; extremely_new and signals by the book's rule", ok25, " | ".join(det)[:800])
        exp_serp = []
        for i, k in enumerate(E.shortlist):
            for it, host in zip(E.organic, E.hosts):
                exp_serp.append((k, str(it.get("rank_absolute")), host, E.host_days(host), "unknown" if host == "unknown" else E.archive, E.host_rd(host), ("yes" if E.ai else "no") if i < 4 else "na"))
        got_serp = [(x["keyword"], x["rank"], x["domain"], x["registered_days"], x["first_archive"], x["referring_domains"], x["ai_overview"]) for x in srows]
        check("T26 04-serp-audit.tsv: organic rows only, for every shortlisted word in order; domain is the real host from breadcrumb (unknown for a goto row with no host); registered_days from the authoritative rdap (unknown when the suffix has no server or the host is unknown); first_archive from the cdx (unknown for an unknown host); referring_domains for domains registered within two years; ai_overview yes/no for the first four words else na",
              got_serp == exp_serp and all(x["kind"] == "" for x in srows), f"got={got_serp[:3]} n={len(got_serp)} exp={exp_serp[:3]} n={len(exp_serp)}")
        F = jl(os.path.join(out_paid, "facts.json")) if os.path.isfile(os.path.join(out_paid, "facts.json")) else {}
        fk = F.get("facts") or {}
        ok27 = F.get("shortlist") == E.shortlist and set(fk) == set(E.shortlist)
        for k in E.shortlist:
            f = fk.get(k) or {}
            if not (f.get("autocomplete_count") == E.ac and f.get("new14") == E.new14_sweep and f.get("hn_or_steam") == E.hos[k] and f.get("paid_count") == E.paid
                    and f.get("tld_table") == E.tld_table and (f.get("store") or {}).get("hit") == bool(E.store_hits[k]) and f.get("extremely_new") == ("yes" if k in E.new_words else "no")):
                ok27 = False
        check("T27 facts.json: shortlist and per-word facts (autocomplete_count, new14 over the suffixes that have an RDAP server, hn_or_steam, paid_count, tld_table with unknown for suffixes without a server, store hit, extremely_new)", ok27,
              f"shortlist={F.get('shortlist')} exp={E.shortlist} facts={json.dumps(fk, ensure_ascii=False)[:500]}")
        _, comp0 = tsv(os.path.join(out_paid, "05-competitors.tsv"))
        got = parse_dims(dec)
        exp = {k: E.dims_for(k, []) for k in E.shortlist}
        check("T28 after run (kind empty): no competitor rows, every shortlisted word scored with 竞争 0 and the other four dimensions as the book computes them, first line is the zero-pass line",
              comp0 == [] and set(got) == set(E.shortlist) and all(got[k][0] == exp[k][0] and got[k][1] == exp[k][1] for k in E.shortlist) and first == "本轮不买域名不动手 0 个过线", f"got={got} exp={ {k: v[:2] for k, v in exp.items()} } first={first!r}")
        exp_paths = [P["trends"]] * E.n_expand + [P["sugg"]] * E.n_expand + [P["vol"]] + [P["ac"]] * len(E.probe) + [P["serp"]] * len(E.shortlist) + [P["bl"]] * (len(E.young_domains) if E.shortlist else 0)
        got_paths = sorted(c["path"] for c in s.get("calls", []))
        check("T29 spend.calls after run: trends and suggestions one task per seed up to three, one volume batch, one autocomplete per probed word, one SERP per shortlisted word, one backlinks summary per young registrable domain (memoized), nothing else",
              got_paths == sorted(exp_paths), f"got={got_paths} exp={sorted(exp_paths)}")
        tool_host = E.hosts[0]
        rows2 = fill_kind(os.path.join(out_paid, "04-serp-audit.tsv"), tool_host)
        r = run(["decide", "--mock", FIX, "--out", out_paid], tmp)
        decA = rd(os.path.join(out_paid, "07-decision.md"))
        gotA = parse_dims(decA)
        expA = {k: E.dims_for(k, [x for x in rows2 if x["keyword"] == k and x["kind"] == "tool"]) for k in E.shortlist}
        _, compA = tsv(os.path.join(out_paid, "05-competitors.tsv"))
        sA = jl(os.path.join(out_paid, "spend.json"))
        check("T30 decide after filling kind: 竞争 recomputed from the tool rows (young but too many referring domains gives 1), no true young site so no competitor rows, first line consistent, earlier calls kept in spend",
              r.returncode == 0 and all(gotA.get(k, ({}, -1))[0] == expA[k][0] and gotA[k][1] == expA[k][1] for k in E.shortlist) and compA == [] and decA.split("\n")[0] == "本轮不买域名不动手 0 个过线"
              and len(sA.get("calls", [])) == len(s.get("calls", [])) and is_num(sA.get("balance_after")), f"rc={r.returncode} got={gotA} exp={ {k: v[:2] for k, v in expA.items()} } comp={len(compA)} {r.stderr[-300:]}")
        fixB = os.path.join(tmp, "fixB")
        shutil.copytree(FIX, fixB)
        bl = jl(os.path.join(fixB, "backlinks_summary_live.json"))
        bl["tasks"][0]["result"][0]["referring_domains"] = 12
        write_json(os.path.join(fixB, "backlinks_summary_live.json"), bl)
        EB = Expect(fixB)
        outB = os.path.join(tmp, "paidB")
        run(["quote", "--direction", DIRECTION, "--seeds", SEEDS, "--mock", fixB, "--out", outB], tmp)
        r = run(["run", "--direction", DIRECTION, "--seeds", SEEDS, "--mock", fixB, "--out", outB, "--yes"], tmp)
        rowsB = fill_kind(os.path.join(outB, "04-serp-audit.tsv"), tool_host)
        r2 = run(["decide", "--mock", fixB, "--out", outB], tmp)
        decB = rd(os.path.join(outB, "07-decision.md")) if os.path.isfile(os.path.join(outB, "07-decision.md")) else ""
        gotB = parse_dims(decB)
        expB = {k: EB.dims_for(k, [x for x in rowsB if x["keyword"] == k and x["kind"] == "tool"]) for k in EB.shortlist}
        passed = sorted([k for k in EB.shortlist if expB[k][2]], key=lambda k: (-expB[k][1], k))
        exp_first = ("过线 %d 个 %s" % (len(passed[:3]), "".join("「%s」" % k for k in passed[:3]))) if passed else "本轮不买域名不动手 0 个过线"
        _, compB = tsv(os.path.join(outB, "05-competitors.tsv"))
        exp_comp = [(tool_host, "ranked", it["keyword_data"]["keyword"], str(it["ranked_serp_element"]["serp_item"].get("rank_absolute")), str(it["ranked_serp_element"]["serp_item"].get("etv"))) for it in EB.ranked] \
            + [(it["domain"], "competitors", "", "", str(((it.get("full_domain_metrics") or {}).get("organic") or {}).get("etv", ""))) for it in EB.comp]
        got_comp = [(x["domain"], x["source"], x["keyword"], x["rank"], x["etv"]) for x in compB]
        sB2 = jl(os.path.join(outB, "spend.json")) if os.path.isfile(os.path.join(outB, "spend.json")) else {}
        extra = sorted(c["path"] for c in sB2.get("calls", []))
        check("T31 with a young site under fifty referring domains: 竞争 2, the site's ranked keywords and the overlapping competitors land in 05, two more paid calls in spend, first line names the passing words by total",
              r.returncode == 0 and r2.returncode == 0 and all(gotB.get(k, ({}, -1))[0] == expB[k][0] and gotB[k][1] == expB[k][1] for k in EB.shortlist) and got_comp == exp_comp
              and decB.split("\n")[0] == exp_first and extra.count(P["ranked"]) == 1 and extra.count(P["comp"]) == 1 and bool(passed),
              f"rc={r.returncode}/{r2.returncode} got={gotB} exp={ {k: v[:2] for k, v in expB.items()} } first={decB.split(chr(10))[0]!r} exp_first={exp_first!r} comp={got_comp[:3]} exp_comp={exp_comp[:3]} passed={passed} {r2.stderr[-300:]}")
        tbl_ok = True
        if passed:
            sec = decB.split("## 域名五检表", 1)[1].split("## ", 1)[0] if "## 域名五检表" in decB else ""
            for k in passed[:3]:
                line = [l for l in sec.split("\n") if l.startswith("| %s |" % k)]
                cells = [c.strip() for c in line[0].strip().strip("|").split("|")] if line else []
                exp_cells = [EB.tld_table[t] for t in TLDS] + ["/".join(EB.porkbun.get(t, "unknown") for t in ("com", "io", "ai")), "无" if EB.archive == "none" else "黑历史待看",
                             "、".join(h for h in EB.store_hits[k] if h in EB.store_steam) or "无", "、".join(h for h in EB.store_hits[k] if h in EB.store_itunes) or "无"]
                if not (len(cells) >= 12 and cells[1:12] == exp_cells):
                    tbl_ok = False
        check("T32 域名五检表 lists each bet with the seven-suffix occupancy (unknown where no RDAP server), the Porkbun prices for com/io/ai, the archive verdict, and only exact store-name hits", tbl_ok and bool(passed), f"section={decB[decB.find('## 域名五检表'):][:500]!r}")
        wp = os.path.join(tmp, "niche-scout", "watch.md")
        wt = rd(wp) if os.path.isfile(wp) else ""
        check("T33 extremely-new words are appended to niche-scout/watch.md with today's date and their signals", (not E.new_words) or all((datetime.date.today().isoformat() in wt and k in wt) for k in E.new_words), f"new={E.new_words} watch={wt[:200]!r}")
        out2 = os.path.join(tmp, "paid2")
        run(["quote", "--direction", DIRECTION, "--seeds", SEEDS, "--mock", FIX, "--out", out2], tmp)
        q2 = jl(os.path.join(out2, "00-quote.json"))
        vol_step = [p for p in q2.get("plan", []) if p.get("step") == "volume"]
        r = run(["run", "--direction", DIRECTION, "--seeds", SEEDS, "--mock", FIX, "--out", out2, "--yes"], tmp)
        s2 = jl(os.path.join(out2, "spend.json")) if os.path.isfile(os.path.join(out2, "spend.json")) else {}
        check("T34 month cache: the second quote prices the volume step at 0 and the second run makes no search_volume call, volume rows unchanged",
              vol_step and vol_step[0].get("tasks") == 0 and vol_step[0].get("est_cost") == 0 and r.returncode == 0 and not any(c["path"] == P["vol"] for c in s2.get("calls", []))
              and tsv(os.path.join(out2, "03-volume.tsv"))[1] == vrows, f"vol_step={vol_step} calls={[c['path'] for c in s2.get('calls', [])]}")
        bad_tsv = []
        for name in ("01-seeds.tsv", "02-candidates.tsv", "03-volume.tsv", "04-serp-audit.tsv", "05-competitors.tsv"):
            raw = io.open(os.path.join(out_paid, name), "rb").read()
            if b"\r" in raw:
                bad_tsv.append(name + " CR")
            lines = raw.decode("utf-8").split("\n")
            nt = lines[0].count("\t")
            if any(l and l.count("\t") != nt for l in lines[1:]):
                bad_tsv.append(name + " column count")
        check("T35 TSV files are LF only and every row has exactly the header's column count", not bad_tsv, " ".join(bad_tsv))
        check("T36 error.log exists and is empty after a clean mock run", os.path.isfile(os.path.join(out_paid, "error.log")) and rd(os.path.join(out_paid, "error.log")) == "", rd(os.path.join(out_paid, "error.log"))[:300] if os.path.isfile(os.path.join(out_paid, "error.log")) else "missing")
        mxB = rd(os.path.join(outB, "06-matrix.html"))
        check("T37 06-matrix.html has one row per shortlisted word", mxB.count("<tr>") - 1 == len(EB.shortlist), f"rows={mxB.count('<tr>') - 1} exp={len(EB.shortlist)}")
        check("T38 07-decision.md carries the sections 事实表 五维表 域名五检表 极新待验 下一步 and the three next phrases 建站 SEO 体检 付费投流",
              all(h in decB for h in ("## 事实表", "## 五维表", "## 域名五检表", "## 极新待验", "## 下一步")) and all(p in decB for p in ("「建站」", "「SEO 体检」", "「付费投流」")))
        r = run(["decide", "--mock", FIX, "--out", os.path.join(tmp, "empty")], tmp)
        check("T39 decide without 04-serp-audit.tsv and facts.json exits 3", r.returncode == 3, f"rc={r.returncode}")
        r = run(["run", "--direction", DIRECTION, "--mock", FIX, "--out", os.path.join(tmp, "noquote"), "--yes"], tmp)
        check("T40 run --yes on a folder without 00-quote.json exits 3 (gate0)", r.returncode == 3 and not os.path.isfile(os.path.join(tmp, "noquote", "03-volume.tsv")), f"rc={r.returncode}")

        # ---- calls.jsonl: the requests themselves -----------------------------------------------------------------------
        log = calls_log(out_paid)
        api = [c for c in log if c.get("kind") == "api"]
        sugg_calls = [c for c in api if c.get("path") == P["sugg"]]
        ok41 = len(sugg_calls) == E.n_expand and all(isinstance(c.get("payload"), list) and len(c["payload"]) == 1 and "keyword" in c["payload"][0] and "keywords" not in c["payload"][0]
                                                      and c["payload"][0].get("location_code") == 2840 and c["payload"][0].get("language_code") == "en" and c["payload"][0].get("limit") == 100 for c in sugg_calls) \
            and [c["payload"][0]["keyword"] for c in sugg_calls] == E.user_seeds[:E.n_expand]
        check("T41 keyword_suggestions requests: one task per user seed up to three, field keyword (singular), location 2840, language en, limit 100", ok41, f"calls={json.dumps([c.get('payload') for c in sugg_calls], ensure_ascii=False)[:400]}")
        tr_calls = [c for c in api if c.get("path") == P["trends"]]
        ok42 = len(tr_calls) == E.n_expand and all(isinstance(c.get("payload"), list) and len(c["payload"]) == 1 and c["payload"][0].get("keywords") == [seed] and c["payload"][0].get("item_types") == ["google_trends_queries_list"]
                                                    and c["payload"][0].get("location_code") == 2840 and c["payload"][0].get("language_code") == "en" for c, seed in zip(tr_calls, E.user_seeds[:E.n_expand]))
        check("T42 google_trends explore requests: one task per user seed up to three, a single keyword each, item_types exactly [google_trends_queries_list] (the queries list is only served for one keyword)", ok42, f"calls={json.dumps([c.get('payload') for c in tr_calls], ensure_ascii=False)[:400]}")
        serp_calls = [c for c in api if c.get("path") == P["serp"]]
        ok43 = [c["payload"][0].get("keyword") for c in serp_calls] == E.shortlist and all(c["payload"][0].get("depth") == 20 and c["payload"][0].get("location_code") == 2840 for c in serp_calls) \
            and [bool(c["payload"][0].get("load_async_ai_overview")) for c in serp_calls] == [i < 4 for i in range(len(E.shortlist))]
        check("T43 organic SERP requests: one per shortlisted word in order, depth 20, load_async_ai_overview only on the first four", ok43, f"calls={json.dumps([c.get('payload') for c in serp_calls], ensure_ascii=False)[:400]}")
        check("T44 04 domain column is the real host taken from breadcrumb, then website_name, then the domain field unless the url is a google.com/goto redirect (then unknown, never google.com); never with www.; at least one real host recovered",
              [x["domain"] for x in srows[:len(E.hosts)]] == E.hosts and all(not x["domain"].startswith("www.") for x in srows) and any(h != "google.com" for h in E.hosts), f"got={[x['domain'] for x in srows[:6]]} exp={E.hosts[:6]}")
        rdap_calls = [c for c in log if c.get("kind") == "free" and c.get("name") == "rdap_domain"]
        boot_calls = [c for c in log if c.get("kind") == "free" and c.get("name") == "rdap_bootstrap"]
        bad45 = []
        for c in rdap_calls:
            u = c.get("url", "")
            m = re.search(r"/domain/([^/?]+)$", u)
            dom = urllib.parse.unquote(m.group(1)) if m else ""
            tld = dom.rsplit(".", 1)[-1]
            base = E.boot.get(tld)
            if not base or not u.startswith(base) or dom.startswith("www.") or dom != registrable(dom):
                bad45.append(u)
        probed_tlds = {urllib.parse.unquote(re.search(r"/domain/([^/?]+)$", c["url"]).group(1)).rsplit(".", 1)[-1] for c in rdap_calls if re.search(r"/domain/([^/?]+)$", c.get("url", ""))}
        check("T45 every RDAP request goes to the suffix's authoritative server from the IANA bootstrap with the registrable domain; suffixes without a server (io, co here) are never queried and read unknown; the bootstrap is fetched once",
              rdap_calls and not bad45 and not (probed_tlds & {t for t in TLDS if t not in E.boot}) and len(boot_calls) == 1 and all((fk.get(k) or {}).get("tld_table", {}).get("io") == "unknown" for k in E.shortlist),
              f"bad={bad45[:3]} probed={sorted(probed_tlds)} boot_calls={len(boot_calls)}")
        fixC = os.path.join(tmp, "fixC")
        shutil.copytree(FIX, fixC)
        sgC = jl(os.path.join(fixC, "dataforseo_labs_google_keyword_suggestions_live.json"))
        sgC["cost"] = 0
        sgC["tasks"][0]["status_code"] = 40501
        sgC["tasks"][0]["status_message"] = "Invalid Field: 'keyword'."
        sgC["tasks"][0]["result"] = None
        write_json(os.path.join(fixC, "dataforseo_labs_google_keyword_suggestions_live.json"), sgC)
        EC = Expect(fixC)
        outC = os.path.join(tmp, "paidC")
        run(["quote", "--direction", DIRECTION, "--seeds", SEEDS, "--mock", fixC, "--out", outC], tmp)
        r = run(["run", "--direction", DIRECTION, "--seeds", SEEDS, "--mock", fixC, "--out", outC, "--yes"], tmp)
        errC = rd(os.path.join(outC, "error.log")) if os.path.isfile(os.path.join(outC, "error.log")) else ""
        _, cC = tsv(os.path.join(outC, "02-candidates.tsv"))
        sC = jl(os.path.join(outC, "spend.json")) if os.path.isfile(os.path.join(outC, "spend.json")) else {}
        check("T46 a task-level failure (status 40501 inside a 200 response) is written to error.log with its code and message, the step is skipped, the run still completes and the rest is unaffected",
              r.returncode == 0 and errC.count("40501") >= E.n_expand and "Invalid Field" in errC and [c["keyword"] for c in cC] == [c["keyword"] for c in EC.cands] and sC.get("mode") == "paid"
              and sum(1 for c in sC.get("calls", []) if c["path"] == P["sugg"]) == E.n_expand, f"rc={r.returncode} err={errC[:200]!r} cands={[c['keyword'] for c in cC]} {r.stderr[-300:]}")
        first_api = api[0].get("path") if api else None
        check("T47 the first paid-side request of a run is appendix/user_data (balance read before any spend) and spend.balance_before is that balance", first_api == "appendix/user_data" and s.get("balance_before") == E.balance, f"first={first_api} before={s.get('balance_before')} exp={E.balance}")
        check("T48 spend.prices_from after run is user_data (the price block was read)", s.get("prices_from") == "user_data", f"got={s.get('prices_from')}")
        ac_calls = [c for c in api if c.get("path") == P["ac"]]
        vol_calls = [c for c in api if c.get("path") == P["vol"]]
        check("T49 autocomplete requests one per probed word with field keyword; the volume request carries every kept word not yet cached in one keywords list",
              [c["payload"][0].get("keyword") for c in ac_calls] == E.probe and len(vol_calls) == 1 and sorted(vol_calls[0]["payload"][0].get("keywords") or []) == sorted(E.kept) and vol_calls[0]["payload"][0].get("location_code") == 2840,
              f"ac={[c['payload'][0].get('keyword') for c in ac_calls]} exp={E.probe} vol={vol_calls[0]['payload'] if vol_calls else None}")
        fixD = os.path.join(tmp, "fixD")
        shutil.copytree(FIX, fixD)
        ogD = jl(os.path.join(fixD, "serp_google_organic_live_advanced.json"))
        itemsD = ogD["tasks"][0]["result"][0]["items"]
        firstD = [it for it in itemsD if it.get("type") == "organic"][0]
        firstD["breadcrumb"] = "https://www.pizzapilgrims.co.uk › menu › london"
        firstD["website_name"] = "Pizza Pilgrims"
        firstD["domain"] = "google.com"
        write_json(os.path.join(fixD, "serp_google_organic_live_advanced.json"), ogD)
        outD = os.path.join(tmp, "paidD")
        run(["quote", "--direction", DIRECTION, "--seeds", SEEDS, "--mock", fixD, "--out", outD], tmp)
        r = run(["run", "--direction", DIRECTION, "--seeds", SEEDS, "--mock", fixD, "--out", outD, "--yes"], tmp)
        _, sD = tsv(os.path.join(outD, "04-serp-audit.tsv"))
        logD = calls_log(outD)
        uk_calls = [c for c in logD if c.get("kind") == "free" and c.get("name") == "rdap_domain" and "pizzapilgrims" in c.get("url", "")]
        uk_base = E.boot.get("uk", "")
        check("T50 a co.uk host: the 04 domain is pizzapilgrims.co.uk (www stripped) and its RDAP request goes to the uk server with the three-label registrable domain",
              r.returncode == 0 and sD and sD[0]["domain"] == "pizzapilgrims.co.uk" and uk_calls and all(c["url"] == uk_base + "domain/pizzapilgrims.co.uk" for c in uk_calls) and sD[0]["registered_days"] == str(E.days),
              f"rc={r.returncode} dom={sD[0]['domain'] if sD else None} uk={[c.get('url') for c in uk_calls][:2]} base={uk_base}")
        unk_idx = [i for i, h in enumerate(E.hosts) if h == "unknown"]
        unk_rows = [x for x in srows if x["domain"] == "unknown"]
        look_google = [c for c in log if c.get("kind") == "free" and c.get("name") in ("rdap_domain", "archive_cdx") and "google.com" in c.get("url", "")]
        check("T51 an organic row whose url is a google.com/goto redirect and whose breadcrumb and website_name hold no host reads unknown in domain, registered_days and first_archive and na in referring_domains; nothing is looked up for google.com; no row is google.com; the fixture holds at least one such row",
              unk_idx and len(unk_rows) == len(unk_idx) * len(E.shortlist) and all(x["registered_days"] == "unknown" and x["first_archive"] == "unknown" and x["referring_domains"] == "na" for x in unk_rows)
              and not look_google and not any(x["domain"] == "google.com" for x in srows), f"unk_idx={unk_idx} rows={len(unk_rows)} google_lookups={[c.get('url') for c in look_google][:3]} domains={sorted(set(x['domain'] for x in srows))[:8]}")
        con = sqlite3.connect(cache_p)
        n_before = con.execute("select count(*) from volume_cache").fetchone()[0]
        cached_dir = con.execute("select 1 from volume_cache where keyword=? and month=?", (DIRECTION.lower(), datetime.date.today().strftime("%Y-%m"))).fetchone() is not None
        con.close()
        outS = os.path.join(tmp, "paidS")
        rq = run(["quote", "--direction", DIRECTION, "--seeds", SEEDS, "--sandbox", "--mock", FIX, "--out", outS], tmp)
        qS = jl(os.path.join(outS, "00-quote.json")) if os.path.isfile(os.path.join(outS, "00-quote.json")) else {}
        volS = [p for p in qS.get("plan", []) if p.get("step") == "volume"]
        rS = run(["run", "--direction", DIRECTION, "--seeds", SEEDS, "--sandbox", "--mock", FIX, "--out", outS, "--yes"], tmp)
        sS = jl(os.path.join(outS, "spend.json")) if os.path.isfile(os.path.join(outS, "spend.json")) else {}
        sand_p = os.path.join(tmp, "niche-scout", "cache.sandbox.sqlite")
        tablesS = []
        if os.path.isfile(sand_p):
            con = sqlite3.connect(sand_p)
            tablesS = [x[0] for x in con.execute("select name from sqlite_master where type='table'")]
            con.close()
        con = sqlite3.connect(cache_p)
        n_after = con.execute("select count(*) from volume_cache").fetchone()[0]
        con.close()
        check("T52 --sandbox keeps its own month cache niche-scout/cache.sandbox.sqlite: with the direction already cached in cache.sqlite the sandbox quote still prices the volume step at one task, the sandbox run still calls search_volume, cache.sqlite is left untouched and the sandbox file holds a volume_cache table",
              cached_dir and rq.returncode == 0 and volS and volS[0].get("tasks") == 1 and rS.returncode == 0 and any(c["path"] == P["vol"] for c in sS.get("calls", [])) and n_after == n_before and "volume_cache" in tablesS,
              f"cached_dir={cached_dir} rc={rq.returncode}/{rS.returncode} vol_step={volS} vol_calls={sum(1 for c in sS.get('calls', []) if c['path'] == P['vol'])} rows={n_before}->{n_after} sandbox_tables={tablesS} {rS.stderr[-300:]}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

failed = [n for n, ok in RESULTS if not ok]
print("-" * 60)
print(f"SUMMARY: {len(RESULTS) - len(failed)}/{len(RESULTS)} passed" + (f"; FAILED: {', '.join(n.split(' ')[0] for n in failed)}" if failed else "; ALL PASS"))
sys.exit(1 if failed else 0)
