#!/usr/bin/env python3
"""Tự tìm đề trên mạng bằng Tavily rồi giao cho tong_hop.py xử lý."""
import json, os, sys, urllib.parse, urllib.request
import tong_hop as t

SEEN = t.HERE / "da_tim.json"


def lines(name):
    f = t.HERE / name
    if not f.exists():
        return []
    return [x.strip() for x in f.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]


def search(query, key):
    body = {"query": query, "max_results": 20, "search_depth": "basic"}
    req = urllib.request.Request("https://api.tavily.com/search", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=60) as r:
        return [x["url"] for x in json.load(r)["results"]]


def trusted(url, domains):
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in domains)


def find():
    key = os.environ.get("TAVILY_API_KEY")
    if not key:
        sys.exit("Chưa có TAVILY_API_KEY")
    domains = [d.lower() for d in lines("nguon_tin_cay.txt")]
    old = set(json.loads(SEEN.read_text(encoding="utf-8"))) if SEEN.exists() else set()
    found, failed, queries = [], 0, lines("tu_khoa.txt")
    for q in queries:
        try:
            for u in search(q, key):
                if u not in old and u not in found and trusted(u, domains):
                    found.append(u)
        except Exception as e:
            failed += 1
            print("Lỗi tìm kiếm:", q, "->", e)
    if queries and failed == len(queries):
        sys.exit("Mọi lượt tìm đều lỗi, kiểm tra TAVILY_API_KEY")
    found.sort(key=lambda u: not urllib.parse.urlsplit(u).path.lower().endswith((".pdf", ".docx", ".doc")))
    picked = found[:int(os.environ.get("MAX_LINKS", "20"))]
    print(f"Tìm thấy {len(found)} link mới, dùng {len(picked)}")
    for u in picked:
        print("  nguồn:", u)
    return picked, old


if __name__ == "__main__":
    picked, old = find()
    if t.main(picked):  # còn lỗi hoặc còn file dở thì lần sau lấy lại
        SEEN.write_text(json.dumps(sorted(old | set(picked)), ensure_ascii=False, indent=1), encoding="utf-8")
