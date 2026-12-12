#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DSH-NICHE-SCOUT 1.0 随书脚本：域名三验、可注册域名、IANA 权威 RDAP 与商店同名（纯标准库）。"""
import datetime
import re
import urllib.parse

SUFFIXES = ("com", "io", "ai", "app", "co", "net", "org")
SECOND_LEVEL = {"co.uk", "org.uk", "ac.uk", "gov.uk", "me.uk", "com.au", "net.au", "org.au", "co.nz", "co.jp", "ne.jp", "or.jp", "co.za",
                "com.br", "com.cn", "com.tw", "com.hk", "co.in", "co.kr", "com.mx", "com.ar", "com.sg", "com.my", "com.tr", "co.id", "com.ua"}
BOOTSTRAP_URL = "https://data.iana.org/rdap/dns.json"
_BOOT = None


def last_token(word):
    toks = re.findall(r"[a-z0-9]+", word.lower())
    return toks[-1] if toks else word.lower()


def domain_name(word):
    return re.sub(r"[^a-z0-9]", "", word.lower())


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


def bootstrap(client):
    global _BOOT
    if _BOOT is None:
        data = client.free("rdap_bootstrap", BOOTSTRAP_URL)
        _BOOT = {}
        for tlds, urls in (data or {}).get("services") or []:
            base = next((u for u in urls if str(u).startswith("https://")), urls[0])
            for t in tlds:
                _BOOT[t.lower()] = base if base.endswith("/") else base + "/"
    return _BOOT


def rdap(client, host):
    """返回注册天数（int）或 'free'（未注册 404）或 'unknown'（后缀无服务器或查不到）。"""
    reg = registrable(host)
    tld = reg.rsplit(".", 1)[-1]
    boot = bootstrap(client)
    if tld not in boot:
        return "unknown"
    data = client.free("rdap_domain", boot[tld] + "domain/" + reg)
    if data is None:
        return "unknown"
    if isinstance(data, dict) and data.get("__status__") == 404:
        return "free"
    events = data.get("events") or []
    reg_ev = [e for e in events if e.get("eventAction") == "registration"]
    if not reg_ev:
        return "unknown"
    try:
        d = datetime.date.fromisoformat(reg_ev[0]["eventDate"][:10])
        return (datetime.date.today() - d).days
    except (ValueError, KeyError, IndexError, TypeError):
        return "unknown"


def first_archive(client, host):
    reg = registrable(host)
    data = client.free("archive_cdx",
                       "https://web.archive.org/cdx/search/cdx?url=" + reg + "&output=json&fl=timestamp&limit=1")
    if data is None:
        return "unknown"
    stamps = [str(r[0]) for r in data[1:]] if isinstance(data, list) and len(data) > 1 else []
    return min(stamps)[:4] if stamps else "none"


def archive_verdict(client, stem):
    vals = [first_archive(client, stem + "." + t) for t in ("com", "io", "ai")]
    if any(v not in ("none", "unknown") for v in vals):
        return "黑历史待看"
    if all(v == "unknown" for v in vals):
        return "unknown"
    return "无"


def porkbun_prices(client):
    data = client.free("porkbun_pricing", "https://api.porkbun.com/api/json/v3/pricing/get")
    if data is None or not isinstance(data, dict):
        return {t: "unknown" for t in SUFFIXES}
    pricing = data.get("pricing") or {}
    out = {}
    for t in SUFFIXES:
        try:
            out[t] = str(pricing[t]["registration"])
        except (KeyError, TypeError):
            out[t] = "unknown"
    return out


def tld_sweep(client, name):
    table = {}
    days = {}
    young = 0
    for t in SUFFIXES:
        r = rdap(client, name + "." + t)
        if r == "free":
            table[t] = "free"
        elif r == "unknown":
            table[t] = "unknown"
        else:
            table[t] = "taken"
            days[t] = r
            if r <= 14:
                young += 1
    return table, young, days


def store_names(client, name):
    steam = client.free("steam_storesearch", "https://store.steampowered.com/api/storesearch/?term=" + name + "&cc=us&l=en")
    itunes = client.free("itunes_search", "https://itunes.apple.com/search?term=" + name + "&entity=software&limit=5")
    s_names = [x.get("name") for x in (steam.get("items") or [])] if isinstance(steam, dict) else []
    i_names = [x.get("trackName") for x in (itunes.get("results") or [])] if isinstance(itunes, dict) else []
    steam_hits = [n for n in s_names if n and re.sub(r"[^a-z0-9]", "", n.lower()) == name]
    itunes_hits = [n for n in i_names if n and re.sub(r"[^a-z0-9]", "", n.lower()) == name]
    return steam_hits, itunes_hits
