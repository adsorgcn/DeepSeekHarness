#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DSH-NICHE-SCOUT 1.0 随书脚本：DataForSEO 客户端（纯标准库）。"""
import base64
import json
import os
import time
import urllib.error
import urllib.request

API = "https://api.dataforseo.com/v3/"
SANDBOX = "https://sandbox.dataforseo.com/v3/"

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
        self.log_path = None

    def _log(self, rec):
        if self.log_path:
            with open(self.log_path, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def has_key(self):
        return bool(os.environ.get("DATAFORSEO_LOGIN") and os.environ.get("DATAFORSEO_PASSWORD"))

    def _auth_header(self):
        login = os.environ.get("DATAFORSEO_LOGIN", "")
        password = os.environ.get("DATAFORSEO_PASSWORD", "")
        token = base64.b64encode((login + ":" + password).encode("utf-8")).decode("ascii")
        return "Basic " + token

    def call(self, path, payload):
        if self.mock_dir:
            with open(os.path.join(self.mock_dir, path.replace("/", "_") + ".json"), "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            try:
                req = urllib.request.Request((SANDBOX if self.sandbox else API) + path,
                                             data=json.dumps(payload).encode("utf-8"), method="POST")
                req.add_header("Content-Type", "application/json")
                req.add_header("Authorization", self._auth_header())
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                data = {"status_code": e.code, "status_message": (e.read().decode("utf-8", "replace") or "")[:300],
                        "cost": 0, "tasks": []}
            except Exception as e:  # noqa: BLE001
                data = {"status_code": 0, "status_message": repr(e), "cost": 0, "tasks": []}
        cost = float(data.get("cost") or 0.0)
        self.spent += cost
        tasks = data.get("tasks") or []
        self.calls.append({"path": path, "cost": cost, "tasks": len(tasks)})
        top_sc = data.get("status_code")
        task_sc = tasks[0].get("status_code") if tasks else None
        if top_sc != 20000:
            self.errors.append({"path": path, "status_code": top_sc, "status_message": data.get("status_message", "")})
        else:
            for t in tasks:
                if t.get("status_code") != 20000:
                    self.errors.append({"path": path, "status_code": t.get("status_code"),
                                        "status_message": t.get("status_message", "")})
        self._log({"kind": "api", "api": path.split("/")[0], "path": path, "payload": payload,
                   "status_code": top_sc, "task_status_code": task_sc, "cost": cost})
        return data

    def results(self, data):
        try:
            return data["tasks"][0].get("result") or []
        except (KeyError, IndexError, TypeError):
            return []

    def items(self, data):
        r = self.results(data)
        return r[0].get("items") or [] if r else []

    def user_data(self):
        if self.mock_dir:
            with open(os.path.join(self.mock_dir, "appendix_user_data.json"), "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            req = urllib.request.Request(API + "appendix/user_data", method="GET")
            req.add_header("Authorization", self._auth_header())
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.loads(r.read().decode("utf-8"))
            except Exception as e:  # noqa: BLE001
                data = {"status_code": 0, "status_message": repr(e), "cost": 0, "tasks": []}
        tasks = data.get("tasks") or []
        self._log({"kind": "api", "api": "appendix", "path": "appendix/user_data", "payload": None,
                   "status_code": data.get("status_code"), "task_status_code": tasks[0].get("status_code") if tasks else None,
                   "cost": float(data.get("cost") or 0.0)})
        return data

    def balance(self):
        try:
            return self.user_data()["tasks"][0]["result"][0]["money"]["balance"]
        except (KeyError, IndexError, TypeError):
            return None

    def prices(self):
        try:
            price = self.user_data()["tasks"][0]["result"][0]["price"]
            out = {}
            for path, keys in PRICE_KEYS.items():
                node = price
                for k in keys:
                    node = node[k]
                entries = node["priority_normal"]
                out[path] = (sum(e["cost"] for e in entries if e["cost_type"] == "per_request"),
                             sum(e["cost"] for e in entries if e["cost_type"] == "per_result"))
            if len(out) == len(PRICE_KEYS):
                self.prices_from = "user_data"
                return out
        except (KeyError, IndexError, TypeError):
            pass
        self.prices_from = "table"
        return dict(TABLE)

    def free(self, name, url, data=None):
        self._log({"kind": "free", "name": name, "url": url})
        if self.mock_dir:
            with open(os.path.join(self.mock_dir, "free_" + name + ".json"), "r", encoding="utf-8") as f:
                return json.load(f)
        time.sleep(0.25)
        for attempt in (1, 2):
            try:
                req = urllib.request.Request(url, data=data, method="POST" if data is not None else "GET",
                                             headers={"User-Agent": "DSH-niche-scout/1.0"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return {"__status__": 404}
                if e.code == 429:
                    wait = 2
                    ra = e.headers.get("Retry-After") if e.headers else None
                    if ra and str(ra).isdigit():
                        wait = int(ra)
                    if attempt == 1:
                        time.sleep(wait)
                        continue
                    self.errors.append({"source": name, "status_code": 429, "status_message": str(e)})
                    return None
                self.errors.append({"source": name, "status_code": e.code, "status_message": str(e)})
                return None
            except Exception as e:  # noqa: BLE001
                self.errors.append({"source": name, "status": "unknown", "status_message": repr(e)})
                return None
        return None
