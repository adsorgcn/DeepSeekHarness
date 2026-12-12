#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DSH-NICHE-SCOUT 1.0 随书脚本：闸门、五维算分、结论与矩阵（纯标准库）。"""
import datetime
import html
import re

DIMS = ["需求", "竞争", "商业", "新鲜", "可做"]
BRAND_NEWS = ("login", "log in", "sign in", "signin", "official", "wikipedia", "news", "youtube", "reddit", "amazon")
FIRST_LINE = re.compile(r"^(本轮不买域名不动手 0 个过线|探路档 没有月搜与前二十名 不押|过线 [1-3] 个 (「[^」]+」){1,3})$")


def last_token(word):
    toks = re.findall(r"[a-z0-9]+", word.lower())
    return toks[-1] if toks else word.lower()


def filter_reason(kw):
    k = kw.lower()
    if "near me" in k:
        return "local"
    if any(t in k for t in BRAND_NEWS):
        return "brand_or_news"
    return ""


def fnum(x):
    try:
        if x in ("", None, "na", "unknown", "none", "free", "taken"):
            return None
        return float(x)
    except (TypeError, ValueError):
        return None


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


def demand_score(months, extremely_new):
    vals = [fnum(m) for m in months]
    vals = [v for v in vals if v is not None]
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


def score_word(fact, tool_rows, paid_count):
    """返回 (五维 dict, 总分, 是否过线)。"""
    months = fact.get("months") or []
    new = fact.get("extremely_new") == "yes"
    d = {
        "需求": demand_score(months, new),
        "竞争": competition_score([r for r in tool_rows if not old_redo(r)]),
        "商业": commerce_score(fact.get("cpc"), paid_count),
        "新鲜": fresh_score(fact.get("autocomplete_count") or 0, fact.get("new14") or 0),
        "可做": doable_score(fact.get("tld_table") or {}, (fact.get("store") or {}).get("hit", False)),
    }
    total = sum(d.values())
    return d, total, (d["竞争"] >= 2 and total >= 7)


def matrix(shortlist, dims_map):
    """返回 06-matrix.html 正文。"""
    rows = []
    for k in shortlist:
        d, total, passed = dims_map[k]
        cells = "".join("<td>%s</td>" % d[dim] for dim in DIMS)
        rows.append("<tr><td>%s</td>%s<td>%d</td><td>%s</td></tr>" % (html.escape(k), cells, total, "是" if passed else "否"))
    return """<!doctype html>
<html lang="zh"><head><meta charset="utf-8"><title>找新词矩阵</title>
<style>body{font-family:system-ui,sans-serif;margin:24px}table{border-collapse:collapse}th,td{border:1px solid #ccc;padding:6px 10px}th{cursor:pointer}</style>
<script>function s(n){var t=document.querySelector('table'),r=[].slice.call(t.querySelectorAll('tr')).slice(1);r.sort(function(a,b){var x=a.cells[n].textContent,y=b.cells[n].textContent;return isNaN(x-y)?x.localeCompare(y):x-y});r.forEach(function(x){t.appendChild(x)})}</script></head>
<body><h1>找新词矩阵</h1><table><thead><tr><th onclick="s(0)">词</th><th>需求</th><th>竞争</th><th>商业</th><th>新鲜</th><th>可做</th><th onclick="s(6)">总分</th><th>过线</th></tr></thead><tbody>%s</tbody></table></body></html>
""" % "".join(rows)


def decision(direction, mode, shortlist, dims_map, passed, facts, tld_prices):
    """返回 07-decision.md 正文。"""
    lines = []
    if mode == "free":
        lines.append("探路档 没有月搜与前二十名 不押")
    elif passed:
        lines.append("过线 %d 个 %s" % (len(passed), "".join("「%s」" % k for k in passed)))
    else:
        lines.append("本轮不买域名不动手 0 个过线")
    lines.append("")
    lines.append("## 事实表")
    lines.append("")
    for k in shortlist:
        f = facts.get(k) or {}
        lines.append("- %s：月搜 %s，CPC %s，竞争 %s，来源 %s，极新 %s，自动补全 %d，新域14天 %s，HN/Steam %s" % (
            k, f.get("volume", ""), f.get("cpc", ""), f.get("competition", ""), f.get("source", ""),
            f.get("extremely_new", "no"), f.get("autocomplete_count") or 0, f.get("new14") or 0, f.get("hn_or_steam", "no")))
    lines.append("")
    lines.append("## 五维表")
    lines.append("")
    lines.append("| 词 | 需求 | 竞争 | 商业 | 新鲜 | 可做 | 总分 | 过线 |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for k in shortlist:
        d, total, ok = dims_map[k]
        lines.append("| %s | %d | %d | %d | %d | %d | %d | %s |" % (k, d["需求"], d["竞争"], d["商业"], d["新鲜"], d["可做"], total, "是" if ok else "否"))
    lines.append("")
    lines.append("## 域名五检表")
    lines.append("")
    if passed:
        lines.append("| 词 | com | io | ai | app | co | net | org | 普通注册价(com/io/ai) | 旧存档 | Steam 同名 | iTunes 同名 |")
        lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for k in passed:
            f = facts.get(k) or {}
            table = f.get("tld_table") or {}
            price = "/".join(str(tld_prices.get(t, "unknown")) for t in ("com", "io", "ai"))
            store = f.get("store") or {}
            steam_hits = "、".join(store.get("steam") or []) or "无"
            itunes_hits = "、".join(store.get("itunes") or []) or "无"
            archive = f.get("archive_verdict") or "无"
            lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                k, table.get("com", ""), table.get("io", ""), table.get("ai", ""), table.get("app", ""),
                table.get("co", ""), table.get("net", ""), table.get("org", ""), price, archive, steam_hits, itunes_hits))
    else:
        lines.append("没有过线词 不建议买任何域名")
    lines.append("")
    lines.append("## 极新待验")
    lines.append("")
    for k in shortlist:
        f = facts.get(k) or {}
        if f.get("extremely_new") == "yes":
            lines.append("- %s：%s" % (k, f.get("signals", "")))
    lines.append("")
    lines.append("## 下一步")
    lines.append("")
    lines.append("- 「建站」")
    lines.append("- 「SEO 体检」")
    lines.append("- 「付费投流」")
    return "\n".join(lines) + "\n"
