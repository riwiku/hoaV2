#!/usr/bin/env python3
"""Tự tìm đề trên mạng bằng Tavily rồi giao cho tong_hop.py xử lý."""
import itertools, json, os, sys, urllib.parse, urllib.request
import tong_hop as t

SEEN = t.HERE / "da_tim.json"


def lines(name):
    f = t.HERE / name
    if not f.exists():
        return []
    return [x.strip() for x in f.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]


def search(query, key, domains=()):
    body = {"query": query, "max_results": 20, "search_depth": "basic"}
    if domains:
        body["include_domains"] = list(domains)  # tìm ngay trong nguồn tin cậy, không lọc sau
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
    groups, failed, queries = [], 0, lines("tu_khoa.txt")
    for q in queries:
        try:
            results = search(q, key, domains)
            new = []
            for u in results:
                if u not in old and trusted(u, domains) and not any(u in g for g in groups + [new]):
                    new.append(u)
            new.sort(key=lambda u: not urllib.parse.urlsplit(u).path.lower().endswith((".pdf", ".docx", ".doc")))
            groups.append(new)
            print(f"Tìm '{q}': {len(results)} kết quả, {len(new)} link mới")
        except Exception as e:
            failed += 1
            print("Lỗi tìm kiếm:", q, "->", e)
    if queries and failed == len(queries):
        sys.exit("Mọi lượt tìm đều lỗi, kiểm tra TAVILY_API_KEY")
    # lấy xen kẽ để mỗi hướng tìm đều có phần
    found = [u for row in itertools.zip_longest(*groups) for u in row if u]
    picked = found[:int(os.environ.get("MAX_LINKS", "10"))]
    print(f"Tìm thấy {len(found)} link mới, dùng {len(picked)}")
    for u in picked:
        print("  nguồn:", u)
    return picked, old


if __name__ == "__main__":
    picked, old = find()
    if t.main(picked):  # còn lỗi hoặc còn file dở thì lần sau lấy lại
        SEEN.write_text(json.dumps(sorted(old | set(picked)), ensure_ascii=False, indent=1), encoding="utf-8")
