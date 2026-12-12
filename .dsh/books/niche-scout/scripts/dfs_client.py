#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DSH-NICHE-SCOUT 1.0 随书脚本：DataForSEO 客户端（纯标准库）。"""
import base64
import json
import os
import urllib.error
import urllib.request

API = "https://api.dataforseo.com/v3/"
SANDBOX = "https://sandbox.dataforseo.com/v3/"

# 2026-12-11 官网价目页与账号实价两处一致的兜底价目表：单价（每次）与（每条的加价）。
TABLE = {
    "serp/google/organic/live/advanced": (0.002, 0.0),
    "serp/google/autocomplete/live/advanced": (0.002, 0.0),
    "keywords_data/google_trends/explore/live": (0.011, 0.0),
    "keywords_data/google_ads/search_volume/live": (0.09, 0.0),
    "dataforseo_labs/google/keyword_suggestions/live": (0.012, 0.00012),
    "dataforseo_labs/google/ranked_keywords/live": (0.012, 0.00012),
    "dataforseo_labs/google/competitors_domain/live": (0.012, 0.00012),
    "backlinks/summary/live": (0.024, 0.000036),
}

# 接口路径 -> price 块里的键路径。
PRICE_KEYS = {
    "serp/google/organic/live/advanced": ("serp", "live", "advanced"),
    "serp/google/autocomplete/live/advanced": ("serp", "live", "advanced"),
    "keywords_data/google_trends/explore/live": ("keywords_data", "explore", "live"),
    "keywords_data/google_ads/search_volume/live": ("keywords_data", "google_ads", "search_volume", "live"),
    "dataforseo_labs/google/keyword_suggestions/live": ("dataforseo_labs", "keyword_suggestions", "live"),
    "dataforseo_labs/google/ranked_keywords/live": ("dataforseo_labs", "ranked_keywords", "live"),
    "dataforseo_labs/google/competitors_domain/live": ("dataforseo_labs", "competitors_domain", "live"),
    "backlinks/summary/live": ("backlinks", "summary", "live"),
}


class Client:
    def __init__(self, mock_dir=None, sandbox=False, free=False):
        self.mock_dir = mock_dir
        self.sandbox = sandbox
        self.free_mode = free
        self.calls = []
        self.spent = 0.0
        self.errors = []
        self.prices_from = "none"

    def has_key(self):
        return bool(os.environ.get("DATAFORSEO_LOGIN") and os.environ.get("DATAFORSEO_PASSWORD"))

    def _auth_header(self):
        login = os.environ.get("DATAFORSEO_LOGIN", "")
        password = os.environ.get("DATAFORSEO_PASSWORD", "")
        token = base64.b64encode((login + ":" + password).encode("utf-8")).decode("ascii")
        return "Basic " + token

    def _record(self, path, data):
        cost = float(data.get("cost") or 0.0)
        self.spent += cost
        self.calls.append({"path": path, "cost": cost, "tasks": len(data.get("tasks") or [])})
        sc = data.get("status_code")
        if sc != 20000:
            self.errors.append({"path": path, "status_code": sc,
                                "status_message": data.get("status_message", "")})

    def call(self, path, payload):
        if self.mock_dir:
            fname = path.replace("/", "_") + ".json"
            with open(os.path.join(self.mock_dir, fname), "r", encoding="utf-8") as f:
                data = json.load(f)
            self._record(path, data)
            return data
        url = (SANDBOX if self.sandbox else API) + path
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", self._auth_header())
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode("utf-8"))
        self._record(path, data)
        return data

    def user_data(self):
        if self.mock_dir:
            with open(os.path.join(self.mock_dir, "appendix_user_data.json"), "r", encoding="utf-8") as f:
                return json.load(f)
        req = urllib.request.Request(API + "appendix/user_data", method="GET")
        req.add_header("Authorization", self._auth_header())
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))

    def prices(self):
        try:
            data = self.user_data()
            price = data["tasks"][0]["result"][0]["price"]
            out = {}
            for path, keys in PRICE_KEYS.items():
                node = price
                ok = True
                for k in keys:
                    if not isinstance(node, dict) or k not in node:
                        ok = False
                        break
                    node = node[k]
                if ok and isinstance(node, (int, float)):
                    out[path] = (float(node), 0.0)
            if out:
                self.prices_from = "user_data"
                return out
        except (KeyError, IndexError, TypeError):
            pass
        self.prices_from = "table"
        return dict(TABLE)

    def free(self, name, url):
        if self.mock_dir:
            with open(os.path.join(self.mock_dir, "free_" + name + ".json"), "r", encoding="utf-8") as f:
                return json.load(f)
        req = urllib.request.Request(url, headers={"User-Agent": "DSH-niche-scout/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
