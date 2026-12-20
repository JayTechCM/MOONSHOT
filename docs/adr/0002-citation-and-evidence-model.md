# ADR 0002: Citation and evidence model for Project B memos

- **Status:** proposed
- **Date:** 2026-12-20
- **Scope:** Project B (accounting AI), ASC 606 memo MVP first; designed to carry over to ASC 842 and other skills.
- **Related:** `docs/INITIAL_CONTEXT.md` §5.4–5.6; `research/six-oh-six-review.md`; schemas in `projects/accounting/schemas/`; verifier in `projects/accounting/verifier/`.

## Context
Project B's hardest requirement is **zero fabricated citations**, and the output must hold up as audit evidence (PCAOB staff guidance, 2026-12-17: an AI output alone is not sufficient evidence; human users stay responsible). The memo must therefore be traceable from every assertion to (a) an exact place in a hashed input document and (b) an exact, versioned paragraph of licensed guidance, and that traceability must be checked by code, not by the model.

The open-source reference `six-oh-six` treats grounding as a score (share of cited clause ids that exist), cites whole clauses with no page or coordinates, never resolves guidance ids, and has no quote check, no claim-level structure and no evidence pack. See the review for detail.

Constraints:
- The repository is public. No FASB, IFRS or Big 4 text may be committed. Guidance licensing is unresolved (context doc §5.3, decision 2c), so the model must work with guidance text that lives **only** in a licensed runtime store (ours or the customer's, bring-your-own-licence).
- Customer documents live in a per-tenant store; only hashes and ids cross into shared artifacts.

## Options
1. **Score-only grounding (six-oh-six style).** Cheap, but a memo with one invented citation can still ship. Rejected: violates "zero unresolved citations".
2. **LLM-as-judge citation check.** Catches paraphrase drift, but is non-deterministic and not itself auditable. Useful later as a *secondary* advisory check, never as the gate.
3. **Typed claims + deterministic blocking verifier + evidence pack.** Every assertion is a claim with typed citations; a pure function resolves every id and string-matches every quote; failure blocks the memo. **Chosen.**

## Decision
### Data model (JSON Schema draft 2020-12, `projects/accounting/schemas/`)
| Schema | Purpose | Key fields |
|---|---|---|
| `source_document` | One ingested input file | `doc_id`, `sha256` of the original bytes, `pages[]` (size, unit), `spans[]` with `span_id`, `page`, `bbox [x0,y0,x1,y1]` in PDF points (origin top-left), char offsets, `text`, extractor tool + version |
| `guidance_paragraph` | Metadata for one paragraph of one version of a standard | `corpus`, `standard`, `paragraph_id` (e.g. `606-10-25-19`), `version`, `effective_from/to`, `licence_ref`, `text_sha256`. **No text field** (`additionalProperties: false`) |
| `claim` | One assertion in the memo | `claim_id`, `kind` (fact / judgment / conclusion), `text`, `source_citations[] {span_id, quote}`, `guidance_citations[] {guidance_key, quote?}` |
| `memo` | Typed outline | five fixed ASC 606 step nodes + `issues[]` (variable consideration, modification, principal vs agent, material right, embedded lease, …); each node has `status` (concluded / abstained / not_applicable / pending), `claims[]`, `conclusion_claim_id`, `abstention`; memo `status` draft → preparer_review → reviewer_signoff → locked |
| `evidence_pack` | Audit bundle per memo version | input hashes, retrieved guidance keys + versions + text hashes, skill name/version/hash, model id + config, agent trace ref + hash, verifier result, preparer and reviewer sign-offs bound to `memo_sha256` |

**Guidance key** = `{corpus}:{paragraph_id}@{version}`, e.g. `fasb-asc:606-10-25-19@2025-12`. Version is mandatory, so a memo always says which text it relied on, and a later codification update cannot silently change the meaning of a signed memo.

### Verifier (deterministic, blocking)
A pure Python function `verify(memo, span_index, guidance_index) → result` (no network, no LLM, no clock except the memo's own `as_of`). It fails the memo on:
- `UNRESOLVED_SPAN` / `UNRESOLVED_GUIDANCE`: any id not in the index (exact key, including version).
- `GUIDANCE_NOT_EFFECTIVE`: the paragraph version is not effective on the memo's `as_of` date.
- `QUOTE_MISMATCH`: a quote is not a substring of the cited span / paragraph after normalization (Unicode NFKC, curly→straight quotes, dash variants→`-`, line-break de-hyphenation, whitespace collapse; case-sensitive; `...` splits a quote into segments that must appear in order).
- `QUOTE_UNVERIFIABLE`: a guidance quote is given but the runtime index holds no text for it. Unverifiable counts as failed.
- `UNCITED_CLAIM`: a fact without a source span, or a judgment/conclusion without both a source span and a guidance paragraph.
- `MISSING_REQUIRED_STEP` / `MISSING_CONCLUSION` / `DANGLING_CONCLUSION`: one of the five steps is absent or `pending`, is `concluded` without a conclusion claim, or points to a claim that does not exist or is not a conclusion. `not_applicable` needs a cited conclusion claim saying why.
- `ABSTENTION_WITHOUT_REASON`: an abstained node with no reason or open question.
- `DUPLICATE_CLAIM_ID`.

Abstention is a **pass** for the verifier (it reports abstentions separately), because flagging a gap is the correct behaviour. The workflow, not the verifier, blocks `reviewer_signoff` while abstentions remain open.

### Where it runs
- In the control plane, outside the sandbox. The sandbox submits a memo; the orchestrator builds the span index from the tenant store and the guidance index from the licensed store, runs the verifier, and returns errors to the agent as repair feedback (bounded: ≤2 repair rounds, then the node is forced to `abstained`).
- The memo can only move to `preparer_review` with a passing result whose `memo_sha256` matches. Any edit invalidates the result and the sign-offs.
- The evidence pack is written once per locked memo, stored immutably (WORM bucket) per tenant, and is exportable for the auditor.

## Consequences
- **Good:** fabricated or drifted citations cannot reach a reviewer; each conclusion is reproducible against exact inputs and guidance versions; the pack supports the customer's ICFR documentation; the verifier is small enough to test exhaustively and to show an auditor.
- **Cost:** ingestion must produce coordinate-level spans (OCR with bbox) and the guidance store must expose stable versioned keys and text hashes. The agent must emit quotes, which costs output tokens.
- **Limits:** string matching proves the quote exists, not that it supports the claim. Semantic support stays with the human reviewer and with eval (golden set, LLM-judge as advisory). Paraphrased guidance (no quote) is resolved but not text-checked.
- **Licensing:** the design works whether guidance text comes from our licence or the customer's (BYOL); only ids, versions and hashes leave the licensed store. Tests use an invented corpus `TEST-FAKE` with fake text.
- **Follow-ups:** ingestion spike for page+bbox spans on EDGAR EX-10 PDFs; guidance store API; evidence-pack signing (hash chain or Sigstore-style); add ASC 842 step template.
