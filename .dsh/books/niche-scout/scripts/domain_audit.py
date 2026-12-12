#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DSH-NICHE-SCOUT 1.0 随书脚本：域名三验与商店同名（纯标准库）。"""
import datetime
import re

SUFFIXES = ("com", "io", "ai", "app", "co", "net", "org")


def last_token(word):
    toks = re.findall(r"[a-z0-9]+", word.lower())
    return toks[-1] if toks else word.lower()


def stem(word):
    return re.sub(r"[^a-z0-9]", "", word.lower())


def rdap(client, domain):
    """返回注册天数（int）或 'free'（未注册 404）或 'unknown'。"""
    data = client.free("rdap_domain", "https://rdap.org/domain/" + domain)
    if data is None:
        return "unknown"
    if isinstance(data, dict) and data.get("__status__") == 404:
        return "free"
    events = data.get("events") or []
    reg = [e for e in events if e.get("eventAction") == "registration"]
    if not reg:
        return "unknown"
    try:
        d = datetime.date.fromisoformat(reg[0]["eventDate"][:10])
        return (datetime.date.today() - d).days
    except (ValueError, KeyError, IndexError, TypeError):
        return "unknown"


def first_archive(client, domain):
    """返回最早存档年份或 'none'（无存档）或 'unknown'。"""
    data = client.free("archive_cdx",
                       "https://web.archive.org/cdx/search/cdx?url=" + domain + "&output=json&fl=timestamp&limit=1")
    if data is None:
        return "unknown"
    stamps = [str(r[0]) for r in data[1:]] if isinstance(data, list) and len(data) > 1 else []
    return min(stamps)[:4] if stamps else "none"


def porkbun_prices(client):
    """返回七个后缀的注册价表 {tld: str}，查不到为 'unknown'。"""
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
    """七个后缀各 rdap 一次。返回 (占用表, 注册天数不超 14 的个数, 各后缀注册天数)。"""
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
    """Steam 商店搜索与 iTunes 搜索各一次。返回 (steam 名列表, itunes 名列表, 是否同名)。"""
    steam = client.free("steam_storesearch", "https://store.steampowered.com/api/storesearch/?term=" + name + "&cc=us&l=en")
    itunes = client.free("itunes_search", "https://itunes.apple.com/search?term=" + name + "&entity=software&limit=5")
    s_names = [x.get("name") for x in (steam.get("items") or [])] if isinstance(steam, dict) else []
    i_names = [x.get("trackName") for x in (itunes.get("results") or [])] if isinstance(itunes, dict) else []
    hit = any(stem(n) == name for n in s_names + i_names if n)
    return s_names, i_names, hit
