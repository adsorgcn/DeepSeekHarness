#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DSH-NICHE-SCOUT 1.0 随书脚本：域名与商店审计（纯标准库）。"""
import datetime

TLDS = ("com", "io", "ai", "app", "co", "net", "org")


def _rdap(client, domain):
    return client.free("rdap_domain", "https://rdap.org/domain/" + domain)


def rdap(client, domain):
    try:
        data = _rdap(client, domain)
        events = data.get("events") or []
        for ev in events:
            if ev.get("eventAction") == "registration":
                d = ev.get("eventDate", "")
                if d:
                    iso = d[:10]
                    reg = datetime.date.fromisoformat(iso)
                    return (datetime.date.today() - reg).days
        return None
    except Exception:
        client.errors.append({"source": "rdap", "domain": domain, "status": "unknown"})
        return None


def first_archive(client, domain):
    try:
        data = client.free("archive_cdx", "https://web.archive.org/cdx/search/cdx?url=" + domain
                           + "&output=json&limit=1&fl=timestamp")
        rows = data if isinstance(data, list) else []
        stamps = [r[0] for r in rows[1:] if r and r[0] and str(r[0]).isdigit()]
        return str(min(int(s) for s in stamps))[:4] if stamps else "none"
    except Exception:
        client.errors.append({"source": "archive", "domain": domain, "status": "unknown"})
        return "unknown"


def porkbun_price(client, tld):
    try:
        data = client.free("porkbun_pricing", "https://api.porkbun.com/api/json/v3/pricing/get")
        return data.get("pricing", {}).get(tld, {}).get("registration")
    except Exception:
        client.errors.append({"source": "porkbun", "tld": tld, "status": "unknown"})
        return "unknown"


def tld_sweep(client, name):
    table = {}
    new14 = 0
    for tld in TLDS:
        domain = name + "." + tld
        days = rdap(client, domain)
        if days is None:
            table[tld] = "free"
            new14 += 1
        elif days >= 0:
            table[tld] = "taken"
            if days <= 14:
                new14 += 1
        else:
            table[tld] = "unknown"
    return table, new14


def store_names(client, name):
    steam = []
    itunes = []
    try:
        data = client.free("steam_storesearch", "https://store.steampowered.com/api/storesearch/?term="
                           + name + "&l=english&cc=US")
        steam = [it.get("name", "") for it in (data.get("items") or [])]
    except Exception:
        client.errors.append({"source": "steam_storesearch", "name": name, "status": "unknown"})
    try:
        data = client.free("itunes_search", "https://itunes.apple.com/search?term=" + name + "&entity=software&limit=5")
        itunes = [r.get("trackName", "") for r in (data.get("results") or [])]
    except Exception:
        client.errors.append({"source": "itunes_search", "name": name, "status": "unknown"})
    return steam, itunes
