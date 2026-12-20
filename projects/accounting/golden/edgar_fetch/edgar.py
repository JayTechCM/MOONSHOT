"""Minimal SEC EDGAR client + manifest builder for the ASC 606 golden set.

Fair access: <=10 req/s (we stay at ~5), declared User-Agent, no bulk download.
Only search metadata is fetched; documents are referenced by URL in the manifest.
"""
import argparse, csv, json, os, sys, time, urllib.parse, urllib.request

UA = os.environ.get("EDGAR_UA", "MOONSHOT research contact@example.com")
MIN_INTERVAL = 0.2  # 5 req/s, half of SEC's 10 req/s ceiling
_last = 0.0

def get_json(url, retries=3):
    global _last
    for i in range(retries):
        wait = MIN_INTERVAL - (time.monotonic() - _last)
        if wait > 0:
            time.sleep(wait)
        _last = time.monotonic()
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # 429/5xx -> back off
            if i == retries - 1:
                raise
            time.sleep(2 ** (i + 1))

def fts(q, forms=None, start="2019-01-01", end="2026-12-31", page=0):
    p = {"q": q, "dateRange": "custom", "startdt": start, "enddt": end, "from": page * 100}
    if forms:
        p["forms"] = forms
    return get_json("https://efts.sec.gov/LATEST/search-index?" + urllib.parse.urlencode(p))["hits"]["hits"]

def submissions(cik):
    return get_json(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json")

def doc_url(cik, adsh, fname):
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{adsh.replace('-', '')}/{fname}"

# (query, tags, difficulty). Queries are phrase searches over full text.
EX10_QUERIES = [
    ('"master services agreement" "service credits"', "multi_po;variable_consideration", "medium"),
    ('"subscription services" "order form" "professional services"', "multi_po;sla_credits", "medium"),
    ('"reseller agreement" "end customers"', "principal_agent;multi_po", "hard"),
    ('"master supply agreement" "volume rebate"', "variable_consideration;material_right", "medium"),
    ('"license agreement" "upfront payment" "royalty"', "license_ip;variable_consideration", "hard"),
    ('"amendment to master services agreement" "additional services"', "contract_modification", "hard"),
    ('"purchase additional" "discounted price" "option" "services agreement"', "material_right", "hard"),
    ('"exclusive use" "dedicated equipment" "services agreement"', "embedded_lease;multi_po", "hard"),
    ('"marketplace" "commission" "services agreement"', "principal_agent", "medium"),
    ('"hosting services agreement" "minimum commitment"', "embedded_lease;variable_consideration", "hard"),
    ('"customer agreement" "software license" "maintenance and support" "implementation services"', "multi_po;ssp", "medium"),
]
TENK_QUERIES = [
    ('"principal versus agent" "material right" "performance obligations" "standalone selling price"', "multi_po;principal_agent;material_right;ssp"),
    ('"contract modifications" "variable consideration" "constraint" "standalone selling price" software', "contract_modification;variable_consideration;ssp"),
    ('"license" "functional intellectual property" "right to use" "royalties" revenue recognition', "license_ip;variable_consideration"),
    ('"lease component" "non-lease" "embedded" revenue "performance obligation"', "embedded_lease;multi_po"),
]
LETTER_QUERIES = [
    ('"revenue recognition" "performance obligations" "ASC 606"', "multi_po"),
    ('"gross versus net" "principal" "agent" revenue "ASC 606"', "principal_agent"),
    ('"variable consideration" "ASC 606" "please tell us"', "variable_consideration"),
    ('"material right" OR "contract modification" "ASC 606" "please tell us"', "material_right;contract_modification"),
    ('"license" "point in time" "ASC 606" "please tell us" revenue', "license_ip"),
]

def collect(queries, forms, want, kind, startdt, enddt, per_company=1, is_ex10=False):
    out, seen, by_co = [], set(), {}
    for q, tags, *rest in queries:
        diff = rest[0] if rest else "medium"
        hits = []
        for pg in range(4):
            try:
                hits += fts(q, forms, startdt, enddt, pg)
            except Exception as e:
                print("query failed:", q, e, file=sys.stderr); break
        for h in hits:
            s = h["_source"]; adsh, fname = h["_id"].split(":", 1)
            ftype = s.get("file_type", "")
            if is_ex10 and not ftype.startswith("EX-10"):
                continue
            if h["_id"] in seen or not s.get("ciks"):
                continue
            cik = s["ciks"][0]
            if by_co.get(cik, 0) >= per_company:
                continue
            seen.add(h["_id"]); by_co[cik] = by_co.get(cik, 0) + 1
            out.append(dict(type=kind, company=s["display_names"][0].split("  (")[0].strip(),
                            cik=str(int(cik)), accession=adsh, url=doc_url(cik, adsh, fname),
                            filing_date=s.get("file_date", ""), asc606_issues=tags,
                            why_selected=f"FTS hit for: {q[:90]}", difficulty=diff))
            if sum(1 for o in out if o["type"] == kind) >= want:
                return out
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../manifest.csv")
    ap.add_argument("--n-contracts", type=int, default=30)
    ap.add_argument("--n-10k", type=int, default=15)
    ap.add_argument("--n-letters", type=int, default=10)
    a = ap.parse_args()
    rows = []
    rows += collect(EX10_QUERIES, "8-K,10-K,10-Q", a.n_contracts, "EX-10", "2019-01-01", "2026-12-31", is_ex10=True)
    rows += collect([(q, t, "medium") for q, t in TENK_QUERIES], "10-K", a.n_10k, "10-K-footnote", "2019-01-01", "2026-12-31")
    rows += collect([(q, t, "medium") for q, t in LETTER_QUERIES], "CORRESP,UPLOAD", a.n_letters, "comment-letter", "2018-06-01", "2026-12-31")
    pref = {"EX-10": "C", "10-K-footnote": "K", "comment-letter": "L"}
    cnt = {}
    for r in rows:
        cnt[r["type"]] = cnt.get(r["type"], 0) + 1
        r["id"] = f"{pref[r['type']]}{cnt[r['type']]:03d}"
    cols = ["id", "type", "company", "cik", "accession", "url", "filing_date", "asc606_issues", "why_selected", "difficulty"]
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
    print({k: v for k, v in cnt.items()}, "->", a.out)

if __name__ == "__main__":
    main()
