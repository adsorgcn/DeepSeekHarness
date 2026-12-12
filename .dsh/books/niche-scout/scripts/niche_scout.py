#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DSH-NICHE-SCOUT 1.0 随书脚本：找新词入口（纯标准库）。"""
import argparse
import datetime
import json
import os
import sqlite3
import sys

import dfs_client
import domain_audit
import gate_report

FREE_STEAM = "https://store.steampowered.com/api/featuredcategories"
FREE_STEAM_NAMES = "https://store.steampowered.com/api/storesearch/?term="
FREE_HN = "https://hn.algolia.com/api/v1/search?tags=show_hn"

VOLUME_HEAD = ["keyword", "volume", "cpc", "competition", "source", "extremely_new", "signals"] \
    + ["m%02d" % i for i in range(1, 13)]
SERP_HEAD = ["keyword", "rank", "domain", "url", "title", "kind", "registered_days",
             "first_archive", "referring_domains", "ai_overview"]
COMP_HEAD = ["domain", "source", "keyword", "rank", "etv", "pricing_note"]


def slug(direction):
    return "".join(c if c.isalnum() else "-" for c in (direction or "").lower()).strip("-") or "dir"


def today():
    return datetime.date.today().isoformat()


def build_parser():
    ap = argparse.ArgumentParser(
        prog="niche_scout",
        description="找新词：cards 看五张卡，quote 先报价，run 点头后开跑（--free 探路档，--sandbox 假数据，--mock 夹具，--yes 已经点头）。")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("cards", "quote", "run"):
        p = sub.add_parser(name)
        p.add_argument("--direction")
        p.add_argument("--seeds", nargs="*", default=[])
        p.add_argument("--free", action="store_true")
        p.add_argument("--sandbox", action="store_true")
        p.add_argument("--mock")
        p.add_argument("--out", default=".")
        p.add_argument("--yes", action="store_true")
        p.add_argument("--cache", default="niche-scout/cache.sqlite")
    return ap


def make_client(args):
    return dfs_client.Client(mock_dir=args.mock, sandbox=args.sandbox, free=args.free)


def cards(client, args):
    steam = client.free("steam_featuredcategories", FREE_STEAM)
    hn = client.free("hn_show", FREE_HN)
    result = []
    n = 1
    nr = (steam.get("new_releases") or {}).get("items") or []
    for it in nr[:3]:
        result.append({"n": n, "title": it.get("name") or it.get("id") or "steam item",
                       "source": "steam", "why": "Steam 新品榜的新上架"})
        n += 1
    for hit in (hn.get("hits") or [])[:2]:
        result.append({"n": n, "title": hit.get("title") or hit.get("story_title") or "hn item",
                       "source": "hn", "why": "Show HN 的新项目"})
        n += 1
    sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
    return 0


def quote(client, args):
    direction = args.direction or "direction"
    if args.free:
        q = {"direction": direction, "slug": slug(direction), "mode": "free", "plan": [],
             "est_total_usd": 0, "balance_usd": None, "prices_from": "none", "created": today()}
        os.makedirs(args.out, exist_ok=True)
        with open(os.path.join(args.out, "00-quote.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(q, f, ensure_ascii=False, indent=2)
            f.write("\n")
        return 0
    if not args.mock and not client.has_key():
        return 2
    balance = None
    if args.mock:
        try:
            ud = client.user_data()
            balance = ud["tasks"][0]["result"][0]["money"]["balance"]
        except Exception:
            balance = None
    prices = client.prices()
    plan = []
    for path, (ur, ui) in prices.items():
        tasks = 1
        items = 10
        plan.append({"step": path, "path": path, "tasks": tasks, "items": items,
                     "unit_request": ur, "unit_item": ui,
                     "est_cost": round(ur * tasks + ui * items, 6)})
    est = round(sum(s["est_cost"] for s in plan), 6)
    q = {"direction": direction, "slug": slug(direction), "mode": "paid", "plan": plan,
         "est_total_usd": est, "balance_usd": balance, "prices_from": client.prices_from,
         "created": today()}
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "00-quote.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(q, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return 0


def _write_tsv(out, name, head, rows):
    with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(head) + "\n")
        for r in rows:
            f.write("\t".join(str(c) for c in r) + "\n")


def _cache_volume(cache_path, keyword, volume, cpc, competition, source, months):
    d = os.path.dirname(cache_path)
    if d:
        os.makedirs(d, exist_ok=True)
    con = sqlite3.connect(cache_path)
    try:
        con.execute("create table if not exists volume_cache ("
                    "keyword text not null, month text not null, volume integer, "
                    "cpc real, competition text, source text, months text, "
                    "primary key (keyword, month))")
        month = today()[:7]
        con.execute("insert or replace into volume_cache (keyword, month, volume, cpc, competition, source, months) "
                    "values (?,?,?,?,?,?,?)",
                    (keyword, month, int(volume or 0), float(cpc or 0), str(competition), source, months))
        con.commit()
    finally:
        con.close()


def _result_items(data):
    try:
        return data["tasks"][0]["result"][0].get("items") or []
    except (KeyError, IndexError):
        return []


def run(client, args):
    if not args.yes:
        return 3
    if not gate_report.gate0(args.out):
        return 3
    os.makedirs(args.out, exist_ok=True)
    mode = "free" if args.free else "paid"
    direction = args.direction or "direction"

    # 01-seeds.tsv
    seeds = [(direction, "direction")]
    for s in args.seeds:
        seeds.append((s, "seed"))
    steam = client.free("steam_featuredcategories", FREE_STEAM)
    for it in ((steam.get("new_releases") or {}).get("items") or [])[:2]:
        name = it.get("name") or ""
        if name and direction.lower() in name.lower():
            seeds.append((name, "steam"))
    _write_tsv(args.out, "01-seeds.tsv", ["seed", "source"], seeds)

    if mode == "free":
        # 探路档：不查搜索数据，只落文件骨架。
        _write_tsv(args.out, "02-candidates.tsv", ["keyword", "source", "kept", "reason"], [])
        _write_tsv(args.out, "03-volume.tsv", VOLUME_HEAD, [])
        _write_tsv(args.out, "04-serp-audit.tsv", SERP_HEAD, [])
        _write_tsv(args.out, "05-competitors.tsv", COMP_HEAD, [])
        gate_report.matrix(args.out, [])
        gate_report.decision(args.out, [], "free")
        _write_spend(args.out, mode, client, 0.0, None, None)
        return 0

    # 02-candidates.tsv
    candidates = []
    try:
        trends = client.call("keywords_data/google_trends/explore/live",
                             [{"keywords": [direction], "location_code": 2840, "language_code": "en"}])
        for it in _result_items(trends):
            kw = it.get("query") or it.get("title") or ""
            if kw:
                candidates.append((kw, "trends"))
    except Exception:
        client.errors.append({"path": "keywords_data/google_trends/explore/live", "status": "unknown"})
    try:
        sugg = client.call("dataforseo_labs/google/keyword_suggestions/live",
                           [{"keyword": direction, "location_code": 2840, "language_code": "en", "limit": 100}])
        for it in _result_items(sugg):
            kw = it.get("keyword") or ""
            if kw:
                candidates.append((kw, "suggestions"))
    except Exception:
        client.errors.append({"path": "dataforseo_labs/google/keyword_suggestions/live", "status": "unknown"})
    _write_tsv(args.out, "02-candidates.tsv", ["keyword", "source", "kept", "reason"],
               [(kw, src, "yes", "") for kw, src in candidates])

    # 03-volume.tsv + cache
    volume_rows = []
    months_of = {}
    try:
        sv = client.call("keywords_data/google_ads/search_volume/live",
                         [{"keywords": [kw for kw, _ in candidates][:10] or [direction],
                           "location_code": 2840, "language_code": "en"}])
        for it in _result_items(sv):
            kw = it.get("keyword") or ""
            ms = it.get("monthly_searches") or []
            month_vals = {str(m.get("year", "")) + "-" + str(m.get("month", "")).zfill(2): m.get("search_volume", 0)
                          for m in ms}
            months_of[kw] = month_vals
            volume_rows.append([kw, it.get("search_volume", 0), it.get("cpc", 0), it.get("competition", ""),
                                "google_ads", "no", ""] + [month_vals.get("%s-%02d" % (datetime.date.today().year, i), 0)
                                                          for i in range(1, 13)])
            _cache_volume(args.cache, kw, it.get("search_volume", 0), it.get("cpc", 0),
                          it.get("competition", ""), "google_ads", "|".join(sorted(month_vals)))
    except Exception:
        client.errors.append({"path": "keywords_data/google_ads/search_volume/live", "status": "unknown"})
    if not volume_rows:
        volume_rows = [[kw, 0, 0, "", "labs", "no", ""] + [0] * 12 for kw, _ in candidates[:2]]
        for kw, _ in candidates[:2]:
            _cache_volume(args.cache, kw, 0, 0, "", "labs", "")
    _write_tsv(args.out, "03-volume.tsv", VOLUME_HEAD, volume_rows)

    # 04-serp-audit.tsv
    serp_rows = []
    keywords = [r[0] for r in volume_rows] or [direction]
    try:
        organic = client.call("serp/google/organic/live/advanced",
                              [{"keyword": keywords[0], "location_code": 2840, "language_code": "en",
                                "depth": 20}])
        for it in _result_items(organic):
            serp_rows.append([keywords[0], it.get("rank_absolute", it.get("rank_group", "")),
                              it.get("domain", ""), it.get("url", ""), it.get("title", ""),
                              "", "", "none", "na", ""])
    except Exception:
        client.errors.append({"path": "serp/google/organic/live/advanced", "status": "unknown"})
    _write_tsv(args.out, "04-serp-audit.tsv", SERP_HEAD, serp_rows)

    # 05-competitors.tsv
    comp_rows = []
    try:
        ranked = client.call("dataforseo_labs/google/ranked_keywords/live",
                             [{"target": "example.com", "location_code": 2840, "language_code": "en", "limit": 100}])
        for it in _result_items(ranked):
            kd = it.get("keyword_data") or {}
            kw = kd.get("keyword") or ""
            dom = (it.get("ranked_serp_element") or {}).get("serp_item", {}).get("domain", "")
            if dom:
                comp_rows.append([dom, "ranked_keywords", kw, "", "", ""])
    except Exception:
        client.errors.append({"path": "dataforseo_labs/google/ranked_keywords/live", "status": "unknown"})
    _write_tsv(args.out, "05-competitors.tsv", COMP_HEAD, comp_rows)

    # 06-matrix + 07-decision
    rows = []
    for r in volume_rows:
        kw = r[0]
        cpc = float(r[2] or 0)
        ms = months_of.get(kw, {})
        recent = [v for k, v in ms.items() if k and k[:7] >= (datetime.date.today().replace(day=1) - datetime.timedelta(days=90)).strftime("%Y-%m")]
        base = [v for k, v in ms.items() if k and k[:7] < (datetime.date.today().replace(day=1) - datetime.timedelta(days=90)).strftime("%Y-%m")]
        recent_avg = sum(recent) / len(recent) if recent else 0.0
        base_avg = sum(base) / len(base) if base else recent_avg or 1.0
        dims, total, passed = gate_report.score(
            {"recent_avg": recent_avg, "base_avg": base_avg}, 0, 0, cpc, None, 999, False, False, False, False, False)
        rows.append({"keyword": kw, "dims": dims, "total": total, "passed": passed,
                     "com": "-", "io": "-", "ai": "-", "price": "-", "archive": "-", "store": "-"})
    gate_report.matrix(args.out, rows)
    gate_report.decision(args.out, rows, mode)

    balance_before = None
    balance_after = None
    if mode == "paid":
        balance_before = _read_balance(client)
        if balance_before is not None:
            balance_after = round(balance_before - client.spent, 6)
    _write_spend(args.out, mode, client, client.spent, balance_before, balance_after)
    return 0


def _read_balance(client):
    try:
        ud = client.user_data()
        return float(ud["tasks"][0]["result"][0]["money"]["balance"])
    except Exception:
        return None


def _write_spend(out, mode, client, actual, balance_before, balance_after):
    with open(os.path.join(out, "spend.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"mode": mode, "actual_usd": actual, "balance_before": balance_before,
                   "balance_after": balance_after, "calls": client.calls,
                   "prices_from": client.prices_from}, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open(os.path.join(out, "error.log"), "w", encoding="utf-8", newline="\n") as f:
        for e in client.errors:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def main():
    args = build_parser().parse_args()
    client = make_client(args)
    if args.cmd == "cards":
        return cards(client, args)
    if args.cmd == "quote":
        return quote(client, args)
    if args.cmd == "run":
        return run(client, args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
