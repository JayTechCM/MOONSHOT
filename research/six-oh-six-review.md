# Review: `anushapundir/six-oh-six`

_Reviewed 2026-12-20 at commit `35973c2` (2026-09-25). Cloned read-only outside this repo; no code vendored._

## Summary
A small (~1,000 lines of Python) research prototype: a tool-using agent that analyzes six real CUAD/EDGAR contracts under ASC 606, drafts a `.docx` memo, and scores itself against hand labels. Good teaching artifact and a useful baseline. Its citation model is far weaker than what Project B needs: grounding is a **score**, not a **gate**.

## Architecture
- `schema.py` (pydantic): `Case` = contract pre-split into `Clause{id: "c-014", heading, text}`; `Analysis` = `obligations[]` + `consideration` + `open_questions[]`; `Reference` = hand label; `KINDS` = one table of six obligation kinds (SaaS, functional/symbolic licence, support, services, goods) with usual timing and default guidance refs.
- `agent.py`: a single ReAct loop on the Anthropic Messages API. Tools: `search_contract` (BM25, `retrieval.py`, stdlib only), `read_clause`, `lookup_guidance`, `submit_analysis`. The agent starts with only the clause index. The final turn forces `submit_analysis`; pydantic validation errors are fed back for repair.
- `guidance.py`: ~10 topics, each a tuple of paragraph refs plus a paraphrase **written by the author** (no FASB text).
- `baseline.py`: keyword rules, used as the comparison runner.
- `memo.py`: `.docx` with the five-step analysis and an appendix quoting every cited clause. `server.py` + `web/`: FastAPI and plain JS UI that links conclusions to clauses.
- Data: six CUAD contracts (CC BY 4.0, originally EDGAR exhibits), clause-split by a deterministic importer.

## How it cites
- **Contract**: each obligation and the consideration block carry `clauses: ["c-014", ...]`. Granularity is the whole clause (split on headings, capped at 2,500 chars). No page, no bounding box, no character offsets, no quote.
- **Guidance**: free strings like `"606-10-55-58"` on each obligation. Not checked against any corpus, no version or effective date.
- "Cite only clause ids you have read" is a **prompt instruction**, not enforced in code. Invented clause ids are kept and shown struck through in the UI and memo.
- No claim-level structure: a rationale paragraph can make several assertions behind one list of clause ids.

## How eval / self-grading works
- `score.py` (pure, tested): obligation F1 over the multiset of kinds; timing accuracy on matched kinds; consideration flags (variable, royalty exception); **grounding = share of cited clause ids that exist**. `overall = mean(F1, timing, consideration) × grounding`.
- Runs both the agent and the keyword baseline on all cases. Reported: agent 0.94 overall vs 0.78 baseline; grounding 1.00 for both.
- Labels are uncommitted drafts by the author, not CPA-reviewed. The author flags the misses as debatable "distinct in context" calls.
- No negative cases (where the right answer is to abstain), no guidance-ID grounding, no regression gate.

## License
MIT (code), © 2026 Anusha Pundir. Contracts: CUAD, CC BY 4.0. Guidance paraphrases are original prose. We could reuse code under MIT with attribution, but we are **not** vendoring it; ideas only.

## Strengths
- Clause-indexed retrieval: the model sees an index, must fetch text, so citations come from what was read.
- Forced structured submission with validation-error repair loop: a cheap, effective pattern.
- Explicit `open_questions` channel for calls the contract does not settle.
- Grounding multiplies the score, so invented citations can't score well.
- Keyword baseline as a floor; EDGAR/CUAD sourcing is licence-clean.
- No FASB text in the repo: refs + own paraphrases. Same posture we need.

## Gaps against our requirements
| Requirement | six-oh-six | Gap |
|---|---|---|
| Zero unresolved citations (blocking) | Grounding is a ratio in the score; invented ids are displayed, not rejected | Need a deterministic verifier that **fails** the memo on any unresolved id |
| Page + bbox source spans | Clause id only; text input from CUAD `.txt` | Need span ids bound to a hashed source document with page, bbox and char offsets (OCR with coordinates) |
| Versioned guidance paragraph IDs | Unversioned strings, never resolved | Need `corpus/standard/paragraph@version` resolved against the licensed index, with effective dates and licence refs |
| Quote verification | None | Need quote strings checked by normalized match against the span text |
| Claim-level traceability | Citations at obligation level | Need one claim = one assertion with its own citations |
| Required-step completeness | Prompt lists five steps; schema has no step 1, 3 or 4 nodes | Need a typed outline where every required step has a conclusion or an explicit abstention |
| Abstain on gaps | `open_questions` free text; no negative eval cases | Need typed abstention per node and 100% abstention on negative golden cases |
| Evidence pack | Trace, model and tokens stored in results JSON | Need input hashes, guidance versions, skill version, model config, verifier result, reviewer sign-off |
| Human sign-off states | `Reference.status` draft/reviewed only for labels | Need memo lifecycle draft → preparer_review → reviewer_signoff → locked |

## Takeaways for Project B
1. Adopt: index-first retrieval, forced structured submit + repair loop, keyword baseline, grounding-weighted score.
2. Replace: score-only grounding with a blocking verifier (ADR 0002), clause ids with page/bbox spans, free guidance strings with resolved versioned ids.
3. Add: claim-level schema, quote checks, abstention as a first-class node status, evidence pack.
