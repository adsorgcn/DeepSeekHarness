#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DSH-NICHE-SCOUT 1.0 随书脚本：闸门与结论（纯标准库）。"""
import html
import os


def gate0(out):
    return os.path.isfile(os.path.join(out, "00-quote.json"))


def gate2(out):
    p = os.path.join(out, "03-volume.tsv")
    if not os.path.isfile(p):
        return False
    with open(p, "r", encoding="utf-8") as f:
        head = f.readline().rstrip("\r\n").split("\t")
    return "keyword" in head


def gate4(out):
    return os.path.isfile(os.path.join(out, "05-competitors.tsv"))


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def score(volume, autocomplete_count, new14, cpc, youngest_days, referring_domains, com_free, io_free, ai_free, store_hit, is_new):
    """按内层书 M5 第 2 步的算法算五维，各 0 到 2 分，返回 (dims, total, passed)。"""
    dims = {"需求": 0, "竞争": 0, "商业": 0, "新鲜": 0, "可做": 0}
    recent = volume.get("recent_avg", 0.0)
    base = volume.get("base_avg", 0.0)
    if base > 0:
        ratio = recent / base
        if ratio >= 1.3:
            dims["需求"] = 2
        elif ratio >= 0.95:
            dims["需求"] = 1
    if is_new:
        dims["需求"] = max(dims["需求"], 1)
    if youngest_days is not None and youngest_days <= 730 and referring_domains <= 50:
        dims["竞争"] = 2
    elif youngest_days is not None and youngest_days <= 1095:
        dims["竞争"] = 1
    if cpc >= 1.0:
        dims["商业"] = 2
    elif cpc >= 0.3:
        dims["商业"] = 1
    fresh = 0
    if autocomplete_count >= 3:
        fresh += 1
    if new14 >= 1:
        fresh += 1
    dims["新鲜"] = min(fresh, 2)
    free_domains = sum(1 for x in (com_free, io_free, ai_free) if x)
    if free_domains >= 1 and not store_hit:
        dims["可做"] = 2
    elif free_domains >= 1 or not store_hit:
        dims["可做"] = 1
    total = sum(dims.values())
    passed = dims["竞争"] >= 2 and total >= 7
    return dims, total, passed


def matrix(out, rows):
    """写 06-matrix.html：一个文件，内联脚本与样式，不引外部脚本或样式。"""
    dims = ["需求", "竞争", "商业", "新鲜", "可做"]
    head = "".join("<th>%s</th>" % d for d in dims)
    body_rows = []
    for r in rows:
        cells = "".join("<td>%s</td>" % html.escape(str(r["dims"].get(d, 0))) for d in dims)
        body_rows.append(
            "<tr><td>%s</td><td>%s</td>%s</tr>" % (
                html.escape(r["keyword"]), html.escape(str(r["total"])), cells))
    doc = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>niche-scout matrix</title>
<style>table{border-collapse:collapse}td,th{border:1px solid #999;padding:4px 8px}</style>
</head><body>
<table id="mx"><thead><tr><th>词</th><th>总分</th>%s</tr></thead>
<tbody>%s</tbody></table>
<script>
(function(){var t=document.getElementById('mx');var th=[].slice.call(t.querySelectorAll('th'));
th.forEach(function(h,i){h.onclick=function(){var tb=t.tBodies[0];var rs=[].slice.call(tb.rows);
rs.sort(function(a,b){var x=a.cells[i].textContent,y=b.cells[i].textContent;
return isNaN(x-y)?x.localeCompare(y):x-y;});
rs.forEach(function(r){tb.appendChild(r);});};});})();
</script>
</body></html>
""" % (head, "".join(body_rows))
    with open(os.path.join(out, "06-matrix.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(doc)


def decision(out, rows, mode):
    """写 07-decision.md：首行三式之一，之后是事实表、五维表、域名五检表、下一步三句。"""
    passed = [r for r in rows if r.get("passed")]
    passed = passed[:3]
    if mode == "free":
        first = "探路档 没有月搜与前二十名 不押"
    elif passed:
        first = "过线 %d 个 %s" % (len(passed), " ".join("「%s」" % r["keyword"] for r in passed))
    else:
        first = "本轮不买域名不动手 0 个过线"
    dims = ["需求", "竞争", "商业", "新鲜", "可做"]
    lines = [first, "", "## 事实表", ""]
    for r in rows:
        lines.append("- %s：%s" % (r["keyword"], " ".join("%s %s" % (d, r["dims"].get(d, 0)) for d in dims)))
    lines.append("")
    lines.append("## 五维表")
    lines.append("")
    lines.append("| 词 | " + " | ".join(dims) + " | 总分 |")
    lines.append("|---|" + "---|" * len(dims) + "---|")
    for r in rows:
        lines.append("| %s | %s | %s |" % (r["keyword"], " | ".join(str(r["dims"].get(d, 0)) for d in dims), r["total"]))
    lines.append("")
    lines.append("## 域名五检表")
    lines.append("")
    lines.append("| 词 | com | io | ai | 价目 | 存档 | 商店同名 |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in rows:
        lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            r["keyword"], r.get("com", "-"), r.get("io", "-"), r.get("ai", "-"),
            r.get("price", "-"), r.get("archive", "-"), r.get("store", "-")))
    lines.append("")
    lines.append("## 下一步")
    lines.append("")
    lines.append("1. 买域名（用户自己买）")
    lines.append("2. 建站")
    lines.append("3. SEO 体检 或 付费投流")
    with open(os.path.join(out, "07-decision.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
