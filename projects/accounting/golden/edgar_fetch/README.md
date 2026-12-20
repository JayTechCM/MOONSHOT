# edgar_fetch

Stdlib-only helper that queries SEC EDGAR full-text search (`efts.sec.gov`) and `data.sec.gov` to build `../manifest.csv`.

- Fair access: throttled to 5 req/s (SEC limit is 10), retries with back-off.
- User-Agent defaults to the placeholder `MOONSHOT research contact@example.com`. Override with `EDGAR_UA` (do not commit a personal address).
- Fetches search metadata only. Documents are referenced by URL, never bulk-stored.

```
python3 edgar.py --out ../manifest.csv
```

Tags: `multi_po variable_consideration contract_modification principal_agent material_right license_ip embedded_lease ssp sla_credits`.
The `why_selected` and tags come from the query that surfaced the hit; a CPA/analyst must confirm relevance before a document becomes a case.
