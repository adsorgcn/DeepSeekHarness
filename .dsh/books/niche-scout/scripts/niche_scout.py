#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DSH-NICHE-SCOUT 1.0 随书脚本：找新词（纯标准库）。"""
import argparse
import datetime
import json
import math
import os
import re
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import dfs_client          # noqa: E402
import domain_audit        # noqa: E402
import gate_report         # noqa: E402

P = {
    "trends": "keywords_data/google_trends/explore/live",
    "sugg": "dataforseo_labs/google/keyword_suggestions/live",
    "ac": "serp/google/autocomplete/live/advanced",
    "vol": "keywords_data/google_ads/search_volume/live",
    "serp": "serp/google/organic/live/advanced",
    "ranked": "dataforseo_labs/google/ranked_keywords/live",
    "comp": "dataforseo_labs/google/competitors_domain/live",
    "bl": "backlinks/summary/live",
}
SUFFIXES = ("com", "io", "ai", "app", "co", "net", "org")
MONTHS = ["m%02d" % i for i in range(1, 13)]
VOLUME_COLS = ["keyword", "volume", "cpc", "competition", "source"] + MONTHS + ["extremely_new", "signals"]
SERP_COLS = ["keyword", "rank", "domain", "url", "title", "kind", "registered_days", "first_archive", "referring_domains", "ai_overview"]
COMP_COLS = ["domain", "source", "keyword", "rank", "etv", "pricing_note"]
HN_URL = "https://hn.algolia.com/api/v1/search_by_date?query=%s&tags=show_hn"
STEAM_URL = "https://store.steampowered.com/api/featuredcategories"


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "niche"


def _today():
    return datetime.date.today().isoformat()


def _now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def _fnum(x):
    return gate_report.fnum(x)


def write_json(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def write_tsv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(header) + "\n")
        for r in rows:
            f.write("\t".join("" if c is None else str(c) for c in r) + "\n")


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_tsv(path):
    import csv
    if not os.path.isfile(path):
        return [], []
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f, delimiter="\t"))
    if not rows:
        return [], []
    return rows[0], [dict(zip(rows[0], r)) for r in rows[1:] if r]


def resolve_out(args, direction):
    if args.out:
        return args.out
    return os.path.join("niche-scout", "runs", _today() + "-" + _slug(direction))


def get_cache(args):
    d = os.path.dirname(args.cache)
    if d:
        os.makedirs(d, exist_ok=True)
    con = sqlite3.connect(args.cache)
    con.execute("CREATE TABLE IF NOT EXISTS volume_cache (keyword TEXT, month TEXT, volume TEXT, cpc TEXT, competition TEXT, source TEXT, months TEXT, PRIMARY KEY (keyword, month))")
    return con


def build_plan(seeds, prices, vol_tasks):
    m = min(3, len(seeds))
    steps = [
        ("trends", P["trends"], m, 0),
        ("suggestions", P["sugg"], m, 100 * m),
        ("autocomplete", P["ac"], 12, 0),
        ("volume", P["vol"], vol_tasks, 0),
        ("serp", P["serp"], 28, 0),
        ("ranked", P["ranked"], 3, 300),
        ("competitors", P["comp"], 1, 20),
        ("backlinks", P["bl"], 3, 3),
    ]
    plan = []
    for step, path, tasks, items in steps:
        req, item = prices[path]
        plan.append({"step": step, "path": path, "tasks": tasks, "items": items,
                     "unit_request": req, "unit_item": item, "est_cost": round(tasks * req + items * item, 6)})
    return plan


def direction_cached(args, direction):
    if not os.path.isfile(args.cache):
        return False
    con = get_cache(args)
    try:
        row = con.execute("SELECT 1 FROM volume_cache WHERE keyword=? AND month=?", (direction.lower(), datetime.date.today().strftime("%Y-%m"))).fetchone()
    finally:
        con.close()
    return row is not None


def cmd_cards(args, client):
    steam = client.free("steam_featuredcategories", STEAM_URL)
    hn = client.free("hn_show", "https://hn.algolia.com/api/v1/search_by_date?query=notebook&tags=show_hn")
    s_names = [it.get("name") for it in ((steam or {}).get("new_releases") or {}).get("items") or []][:3]
    h_titles = [h.get("title") for h in (hn or {}).get("hits") or []][:2]
    cards = []
    for i, name in enumerate(s_names, 1):
        cards.append({"n": i, "title": name, "source": "steam", "why": "Steam 新品推荐"})
    for name in h_titles:
        cards.append({"n": len(cards) + 1, "title": name, "source": "hn", "why": "Show HN 热度贴"})
    sys.stdout.write(json.dumps(cards, ensure_ascii=False) + "\n")
    return 0


def cmd_quote(args, client):
    direction = args.direction
    seeds = [direction] + [s.strip() for s in args.seeds.split(",") if s.strip()]
    out = resolve_out(args, direction)
    os.makedirs(out, exist_ok=True)
    if args.free:
        data = {"direction": direction, "slug": _slug(direction), "mode": "free", "seeds": seeds,
                "plan": [], "est_total_usd": 0, "balance_usd": None, "prices_from": "none", "created": _now()}
    else:
        prices = client.prices()
        balance = client.balance()
        vol_tasks = 0 if direction_cached(args, direction) else 1
        plan = build_plan(seeds, prices, vol_tasks)
        data = {"direction": direction, "slug": _slug(direction), "mode": "paid", "seeds": seeds,
                "plan": plan, "est_total_usd": round(sum(s["est_cost"] for s in plan), 6),
                "balance_usd": balance, "prices_from": client.prices_from, "created": _now()}
    write_json(os.path.join(out, "00-quote.json"), data)
    return 0


def m1_seeds(args, client, direction, seeds):
    tok = gate_report.last_token(direction)
    hn = client.free("hn_show", HN_URL % tok)
    steam = client.free("steam_featuredcategories", STEAM_URL)
    hn_titles = [h.get("title") for h in (hn or {}).get("hits") or [] if h.get("title")]
    steam_names = [it.get("name") for it in ((steam or {}).get("new_releases") or {}).get("items") or [] if it.get("name")]
    rows = [(s, "user") for s in seeds]
    rows += [(t, "hn") for t in hn_titles if tok in t.lower()]
    rows += [(t, "steam") for t in steam_names if tok in t.lower()]
    return rows, hn_titles, steam_names


def m1_expand(args, client, direction, seeds):
    trends_queries = []
    sugg_list = []
    if not args.free:
        for s in seeds[:3]:
            data = client.call(P["trends"], [{"keywords": [s], "location_code": 2840, "language_code": "en",
                                              "type": "web", "time_range": "past_12_months",
                                              "item_types": ["google_trends_queries_list"]}])
            for it in client.items(data):
                if it.get("type") == "google_trends_queries_list":
                    dd = it.get("data") or {}
                    for lst in ("rising", "top"):
                        for q in (dd.get(lst) or []):
                            trends_queries.append(q.get("query") if isinstance(q, dict) else q)
        for s in seeds[:3]:
            data = client.call(P["sugg"], [{"keyword": s, "location_code": 2840, "language_code": "en", "limit": 100}])
            for it in client.items(data):
                sugg_list.append((it.get("keyword"), it.get("keyword_info") or {}))
    return trends_queries, sugg_list


def m2_volume(args, client, kept, sugg_list, con):
    month = datetime.date.today().strftime("%Y-%m")
    vol = {}
    to_query = []
    for k in kept:
        row = con.execute("SELECT volume, cpc, competition, source, months FROM volume_cache WHERE keyword=? AND month=?",
                          (k.lower(), month)).fetchone()
        if row:
            vol[k] = {"volume": row[0], "cpc": row[1], "competition": row[2], "source": row[3], "months": json.loads(row[4])}
        else:
            to_query.append(k)
    sv_map = {}
    if to_query and not args.free:
        for i in range(0, len(to_query), 1000):
            data = client.call(P["vol"], [{"keywords": to_query[i:i + 1000], "location_code": 2840, "language_code": "en"}])
            for r in client.results(data):
                if r.get("search_volume") is not None:
                    sv_map[str(r.get("keyword")).lower()] = r
    labs = {k.lower(): ki for k, ki in sugg_list if (ki or {}).get("search_volume") is not None}
    for k in to_query:
        kl = k.lower()
        if kl in sv_map:
            r = sv_map[kl]
            v = {"volume": r["search_volume"], "cpc": r.get("cpc"), "competition": r.get("competition"),
                 "source": "google_ads", "months": gate_report.months_last12(r.get("monthly_searches"))}
        elif kl in labs:
            ki = labs[kl]
            v = {"volume": ki["search_volume"], "cpc": ki.get("cpc"), "competition": ki.get("competition"),
                 "source": "labs", "months": gate_report.months_last12(ki.get("monthly_searches"))}
        else:
            v = {"volume": "", "cpc": "", "competition": "", "source": "none", "months": [""] * 12}
        vol[k] = v
        con.execute("INSERT OR REPLACE INTO volume_cache (keyword, month, volume, cpc, competition, source, months) VALUES (?,?,?,?,?,?,?)",
                    (kl, month, str(v["volume"]), str(v["cpc"]), str(v["competition"]), v["source"], json.dumps(v["months"])))
        con.commit()
    return vol


def m2_signals(args, client, kept, vol, hn_titles, steam_names, tok):
    withvol = sorted([k for k in kept if _fnum(vol[k]["volume"]) and _fnum(vol[k]["volume"]) > 0],
                     key=lambda k: -_fnum(vol[k]["volume"]))
    zero = [k for k in kept if k not in withvol][:5]
    probe = withvol[:12] + zero
    hs = [t.lower() for t in hn_titles if tok in t.lower()] + [t.lower() for t in steam_names if tok in t.lower()]
    ac = {}
    tables = {}
    young = {}
    tld_days = {}
    hos = {}
    for k in probe:
        data = client.call(P["ac"], [{"keyword": k, "location_code": 2840, "language_code": "en"}])
        ac[k] = sum(1 for it in client.items(data) if it.get("type") == "autocomplete")
        table, nyoung, days = domain_audit.tld_sweep(client, domain_audit.domain_name(k))
        tables[k] = table
        young[k] = nyoung
        tld_days[k] = days
        hos[k] = "yes" if any(gate_report.last_token(k) in t for t in hs) else "no"
    new_words = [k for k in zero if ((ac[k] >= 3) + (young[k] >= 2) + (hos[k] == "yes")) >= 2]
    shortlist = (new_words + [k for k in withvol if k not in new_words])[:12]
    return vol, probe, ac, tables, young, tld_days, hos, new_words, shortlist


def m3_serp(args, client, shortlist):
    serp_rows = []
    memo = {}
    paid_counts = {}
    ai_flags = {}
    boot = domain_audit.bootstrap(client)
    for wi, word in enumerate(shortlist):
        payload = [{"keyword": word, "depth": 20, "location_code": 2840, "language_code": "en"}]
        if wi < 4:
            payload[0]["load_async_ai_overview"] = True
        data = client.call(P["serp"], payload)
        items = client.items(data)
        organic = [it for it in items if it.get("type") == "organic"]
        has_ai = any(it.get("type") == "ai_overview" for it in items)
        paid_counts[word] = sum(1 for it in items if it.get("type") == "paid")
        ai_flags[word] = ("yes" if has_ai else "no") if wi < 4 else "na"
        for it in organic:
            host = domain_audit.host_of(it)
            if not host:
                serp_rows.append((word, str(it.get("rank_absolute")), "unknown", it.get("url") or "", it.get("title") or "",
                                  "", "unknown", "unknown", "na", ai_flags[word]))
                continue
            reg = domain_audit.registrable(host)
            if reg not in memo:
                days = domain_audit.rdap(client, host)
                archive = domain_audit.first_archive(client, host)
                rd = "na"
                if isinstance(days, int) and days <= 730 and reg.rsplit(".", 1)[-1] in boot:
                    bl = client.call(P["bl"], [{"target": reg}])
                    res = client.results(bl)
                    rd = str(res[0].get("referring_domains")) if res else "na"
                memo[reg] = (days, archive, rd)
            days, archive, rd = memo[reg]
            reg_str = str(days) if isinstance(days, int) else days
            serp_rows.append((word, str(it.get("rank_absolute")), host, it.get("url") or "", it.get("title") or "",
                              "", reg_str, archive, rd, ai_flags[word]))
    return serp_rows, paid_counts


def cmd_run(args, client):
    direction = args.direction
    out = resolve_out(args, direction)
    if not args.yes or not os.path.isfile(os.path.join(out, "00-quote.json")):
        return 3
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "error.log"), "w", encoding="utf-8").close()
    client.log_path = os.path.join(out, "calls.jsonl")
    open(client.log_path, "w", encoding="utf-8").close()
    seeds = [direction] + [s.strip() for s in args.seeds.split(",") if s.strip()]
    con = get_cache(args)

    balance_before = None
    prices_from = "none"
    if not args.free:
        balance_before = client.balance()
        client.prices()
        prices_from = client.prices_from

    seed_rows, hn_titles, steam_names = m1_seeds(args, client, direction, seeds)
    write_tsv(os.path.join(out, "01-seeds.tsv"), ["seed", "source"], seed_rows)

    trends_queries, sugg_list = m1_expand(args, client, direction, seeds)
    cands, seen = [], set()
    for kw, src in [(s, "user") for s in seeds] + [(q, "trends") for q in trends_queries] + [(k, "suggestions") for k, _ in sugg_list]:
        if not kw or kw.lower() in seen:
            continue
        seen.add(kw.lower())
        r = gate_report.filter_reason(kw)
        cands.append({"keyword": kw, "source": src, "kept": "no" if r else "yes", "reason": r})
    write_tsv(os.path.join(out, "02-candidates.tsv"), ["keyword", "source", "kept", "reason"],
              [(c["keyword"], c["source"], c["kept"], c["reason"]) for c in cands])
    kept = [c["keyword"] for c in cands if c["kept"] == "yes"]

    vol = m2_volume(args, client, kept, sugg_list, con)

    if args.free:
        shortlist = []
        ac, tables, young, tld_days, hos, new_words = {}, {}, {}, {}, {}, []
        probe = []
        paid_counts = {}
    else:
        _, probe, ac, tables, young, tld_days, hos, new_words, shortlist = m2_signals(
            args, client, kept, vol, hn_titles, steam_names, gate_report.last_token(direction))

    vol_rows = []
    for k in kept:
        v = vol[k]
        is_probe = k in probe
        signals = "autocomplete_count=%d;new_domains_14d=%d;hn_or_steam=%s" % (ac[k], young[k], hos[k]) if is_probe else ""
        extremely_new = "yes" if k in new_words else "no"
        row = [k, str(v["volume"]), str(v["cpc"]), str(v["competition"]), v["source"]] + [str(x) for x in v["months"]] + [extremely_new, signals]
        vol_rows.append(row)
    write_tsv(os.path.join(out, "03-volume.tsv"), VOLUME_COLS, vol_rows)

    serp_rows, paid_counts = m3_serp(args, client, shortlist)
    write_tsv(os.path.join(out, "04-serp-audit.tsv"), SERP_COLS, serp_rows)

    porkbun = domain_audit.porkbun_prices(client)
    facts = {}
    for k in shortlist:
        steam_hits, itunes_hits = domain_audit.store_names(client, domain_audit.domain_name(k))
        v = vol[k]
        facts[k] = {
            "autocomplete_count": ac.get(k, 0), "new14": young.get(k, 0), "hn_or_steam": hos.get(k, "no"),
            "tld_table": tables.get(k, {}), "tld_days": tld_days.get(k, {}),
            "paid_count": paid_counts.get(k, 0),
            "store": {"steam": steam_hits, "itunes": itunes_hits, "hit": bool(steam_hits or itunes_hits), "hits": steam_hits + itunes_hits},
            "volume": v["volume"], "cpc": v["cpc"], "competition": v["competition"], "source": v["source"],
            "months": v["months"], "extremely_new": "yes" if k in new_words else "no",
            "signals": "" if k not in probe else "autocomplete_count=%d;new_domains_14d=%d;hn_or_steam=%s" % (ac[k], young[k], hos[k]),
            "porkbun": porkbun, "archive_verdict": domain_audit.archive_verdict(client, domain_audit.domain_name(k)),
        }
    facts_doc = {"direction": direction, "mode": "free" if args.free else "paid",
                 "shortlist": shortlist, "new_words": new_words, "facts": facts}
    write_json(os.path.join(out, "facts.json"), facts_doc)

    watch_dir = os.path.join("niche-scout")
    os.makedirs(watch_dir, exist_ok=True)
    for k in new_words:
        with open(os.path.join(watch_dir, "watch.md"), "a", encoding="utf-8", newline="\n") as f:
            f.write("%s\t%s\t%s\n" % (_today(), k, "autocomplete_count=%d;new_domains_14d=%d;hn_or_steam=%s" % (ac[k], young[k], hos[k])))

    con.close()
    return cmd_decide(args, client, balance_before, prices_from)


def _true_sites(serp_rows):
    tool_rows = [r for r in serp_rows if r.get("kind") == "tool"]
    fresh = [r for r in tool_rows if not gate_report.old_redo(r)]
    sites, seen = [], set()
    for r in sorted(fresh, key=lambda r: (_fnum(r.get("registered_days")) is None, _fnum(r.get("registered_days")) or 0)):
        domain = r.get("domain")
        if domain in seen:
            continue
        d = _fnum(r.get("registered_days"))
        rdm = _fnum(r.get("referring_domains"))
        if d is not None and d <= 730 and rdm is not None and rdm <= 50:
            seen.add(domain)
            sites.append(domain)
            if len(sites) >= 3:
                break
    return sites


def cmd_decide(args, client, balance_before=None, prices_from=None):
    direction = args.direction
    out = resolve_out(args, direction)
    if not os.path.isfile(os.path.join(out, "04-serp-audit.tsv")) or not os.path.isfile(os.path.join(out, "facts.json")):
        return 3
    facts_doc = read_json(os.path.join(out, "facts.json"))
    shortlist = facts_doc.get("shortlist") or []
    facts = facts_doc.get("facts") or {}
    mode = facts_doc.get("mode", "paid")
    _, serp_rows = read_tsv(os.path.join(out, "04-serp-audit.tsv"))

    comp_rows = []
    if mode != "free" and serp_rows:
        sites = _true_sites(serp_rows)
        for domain in sites:
            reg = domain_audit.registrable(domain)
            data = client.call(P["ranked"], [{"target": reg, "location_code": 2840, "language_code": "en", "limit": 100}])
            for it in client.items(data):
                kd = it.get("keyword_data") or {}
                si = (it.get("ranked_serp_element") or {}).get("serp_item") or {}
                comp_rows.append((domain, "ranked", kd.get("keyword") or "", str(si.get("rank_absolute")), str(si.get("etv")), ""))
        for domain in sites[:1]:
            reg = domain_audit.registrable(domain)
            data = client.call(P["comp"], [{"target": reg, "location_code": 2840, "language_code": "en", "limit": 20}])
            for it in client.items(data):
                etv = ((it.get("full_domain_metrics") or {}).get("organic") or {}).get("etv", "")
                comp_rows.append((it.get("domain") or "", "competitors", "", "", str(etv), ""))
    write_tsv(os.path.join(out, "05-competitors.tsv"), COMP_COLS, comp_rows)

    tool_rows = [r for r in serp_rows if r.get("kind") == "tool"]
    dims_map = {}
    for k in shortlist:
        f = facts.get(k) or {}
        d, total, ok = gate_report.score_word(f, tool_rows, f.get("paid_count") or 0)
        dims_map[k] = (d, total, ok)
    passed = sorted([k for k in shortlist if dims_map[k][2]], key=lambda k: (-dims_map[k][1], k))[:3]

    with open(os.path.join(out, "06-matrix.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(gate_report.matrix(shortlist, dims_map))

    porkbun = {}
    for k in facts:
        if isinstance(facts[k].get("porkbun"), dict):
            porkbun = facts[k]["porkbun"]
            break
    with open(os.path.join(out, "07-decision.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(gate_report.decision(direction, mode, shortlist, dims_map, passed, facts, porkbun))

    prev_calls = []
    prev_balance_before = None
    prev_prices_from = "none"
    prev_spend_path = os.path.join(out, "spend.json")
    if os.path.isfile(prev_spend_path):
        prev = read_json(prev_spend_path)
        prev_calls = prev.get("calls") or []
        prev_balance_before = prev.get("balance_before")
        prev_prices_from = prev.get("prices_from", "none")
    all_calls = prev_calls + client.calls
    actual = sum(float(c.get("cost") or 0) for c in all_calls)
    if balance_before is None:
        balance_before = prev_balance_before if prev_balance_before is not None else (client.balance() if mode != "free" else None)
    if prices_from is None:
        prices_from = prev_prices_from if prev_prices_from != "none" else client.prices_from
    balance_after = client.balance() if mode != "free" else None
    spend = {"mode": mode, "actual_usd": actual, "balance_before": balance_before, "balance_after": balance_after,
             "calls": all_calls, "prices_from": prices_from}
    write_json(os.path.join(out, "spend.json"), spend)

    if client.errors:
        with open(os.path.join(out, "error.log"), "a", encoding="utf-8", newline="\n") as f:
            for e in client.errors:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="niche-scout",
        description="找新词工具：子命令 cards quote run decide，通用参数 --direction --seeds --free --sandbox --mock --out --yes --cache（默认 niche-scout/cache.sqlite --sandbox 时 niche-scout/cache.sandbox.sqlite）。")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("cards", "quote", "run", "decide"):
        sp = sub.add_parser(name)
        sp.add_argument("--direction", default="")
        sp.add_argument("--seeds", default="")
        sp.add_argument("--free", action="store_true")
        sp.add_argument("--sandbox", action="store_true")
        sp.add_argument("--mock", default=None)
        sp.add_argument("--out", default=None)
        sp.add_argument("--yes", action="store_true")
        sp.add_argument("--cache", default=None)
    args = p.parse_args(argv)
    if args.cache is None:
        args.cache = "niche-scout/cache.sandbox.sqlite" if args.sandbox else "niche-scout/cache.sqlite"

    client = dfs_client.Client(args.mock, args.sandbox, args.free)
    if not (args.free or args.mock or client.has_key()):
        sys.stderr.write("no DataForSEO key and neither --free nor --mock\n")
        return 2

    if args.cmd == "cards":
        return cmd_cards(args, client)
    if args.cmd == "quote":
        return cmd_quote(args, client)
    if args.cmd == "run":
        return cmd_run(args, client)
    if args.cmd == "decide":
        return cmd_decide(args, client)
    return 1


if __name__ == "__main__":
    sys.exit(main())
