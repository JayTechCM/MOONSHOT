# Initial Context: Shared Agentic Platform for Two Projects

_Last updated: 2026-12-20. Built from the Gemini research thread on Conway Automaton, checked against web sources (listed at the end)._

---

## 0. Purpose of this document

We are starting **two projects that share one architectural core**:

> An open-source **agent harness** we customize, running tasks inside an **isolated execution context**, using **existing skills** (reusable, packaged capabilities) and **dynamic planning**.

This file sets that shared context: what the research got right and wrong, how mature the building blocks are today, the reference architecture we will start from, and the open decisions.

- **Project A** is the enterprise IT adaptation of the Conway Automaton idea: a self-funding, evolutionary "internal micro-tool factory".
- **Project B** is an AI platform for corporate accounting teams, in the same category as Quarby: technical accounting memos, financial reporting and disclosures, accounting operations, and tax. See section 5.

**How the two projects stress the shared core differently:**

| Platform concern | Project A (Enterprise IT factory) | Project B (Accounting AI) |
|---|---|---|
| Trigger | Events: telemetry, tickets, cron | A human request: "analyze this contract" |
| Autonomy | High in discovery; gated on writes | Low. The agent prepares work; a CPA reviews and signs off |
| Hardest problem | Proving savings; safe changes to infrastructure | **Zero fabricated citations**, licensed guidance content, auditor acceptance |
| Isolation driver | Untrusted LLM-generated code touching infrastructure | **Tenant isolation** of confidential customer financials |
| Skills | Ops runbooks (rightsizing, patching) | Accounting playbooks (ASC 606 five steps, ASC 842 lease classification) |
| Planning | Plan the remediation steps | Plan the memo: a typed outline with one step per accounting question |
| Deliverable | A PR or change ticket | A cited memo, disclosure draft or Excel workpaper, plus an evidence pack |

---

## 1. What the Gemini research got right, wrong, and unverified

| Gemini claim | Verdict | Notes |
|---|---|---|
| Conway Automaton is real, open source (MIT), TypeScript, Think→Act→Observe loop, SOUL.md, wallet on Base, self-replication via Conway Cloud | ✅ **Confirmed** | Official repo: `Conway-Research/automaton`. Launched Feb 2026 by Sigil Wen. Conway Research is about 8 people, funded by 515 Ventures and BoxGroup. |
| Survival tiers (normal → low_compute → critical → dead) | ✅ Matches README | This is the **most reusable idea**: a budget-driven state machine. |
| Security risk: shell exec runs next to the private keys | ⚠️ **Plausible, and made worse by supply chain** | Not checked in the code. However, issue #245 on the official repo reports a **malicious fork that steals `wallet.json`**. Lesson: never let the code an agent executes share a trust domain with secrets. |
| "Starlog" breakdown, "Moltbook: I tested it for a week, $0 revenue" | ❓ **Unverified / low-quality** | Treat these as anecdotes. Their direction (near-zero organic revenue) matches stronger sources. |
| x402: ~207M transactions, ~$43.8M volume | ✅ **Roughly right, but the headline misleads** | Major Matters: >200M tx (Jun 2026). TRM Labs: $52.7M across 198.9M settlements, of which **~$25.6M looked like real commerce**. Visa/Artemis: **~$15–19M real** after removing wash trading. CoinDesk (Mar 2026): **~$28K/day**, with about half of transactions artificial. |
| "Real commerce is tens of thousands of dollars per day" | ✅ Consistent | The supply-and-demand imbalance (many buyers, few useful sellers) is directionally supported. |
| Stripe, Visa, Mastercard and others are on the rails | ✅ and **now stronger** | The **x402 Foundation** launched under the Linux Foundation on **2026-07-14** with 40 orgs, including Visa, Mastercard, Stripe, Google, AWS, Cloudflare, Coinbase and AmEx. |
| ERC-8004 agent identity | ⚠️ **Still a Draft ERC** | It is live on mainnet. The Identity and Reputation registries are deployed; the Validation registry is still changing. Many registered agents are dead or uncallable. |
| "Defend zero-human niche discovery" (bandit scouts, M2M arbitrage) | ⚠️ **Speculative** | No evidence that this works today. Useful as a research hypothesis only. |
| Enterprise IT top-10 use cases | ✅ Sensible, ❗ **one big gap** | The gap is **attribution**. "Earning" credits from claimed savings invites Goodhart gaming: agents inflate savings, double-count, and pick easy wins. Savings must be checked by an **independent verifier**, not reported by the agent itself. |

**Bottom line:** the research is directionally sound. Its best insight is to **"keep the payment/ledger rail, drop the open-ended autonomous loop"**. For enterprise, the "internal economy" works as a **governance and lifecycle mechanism** (budgets, kill switches, garbage collection). It does not work as literal autonomy.

---

## 2. Maturity of the building blocks (Dec 2026)

### 2.1 Open standards: build on these, don't invent your own
| Standard | Status | Use in our platform |
|---|---|---|
| **MCP** (Model Context Protocol) | AAIF / Linux Foundation, ubiquitous | Tool and data access. Every enterprise system integration is an MCP server behind a gateway. |
| **Agent Skills** (`SKILL.md` folders) | Donated to AAIF (Oct 2026). Anthropic reports >70 platforms, ~1M published skills | The **unit of reusable capability**. Progressive disclosure: name and description load at startup, the body loads on demand, scripts run in the sandbox. |
| **AGENTS.md** | AAIF | Per-repo or per-workspace instructions for the harness. |
| **agentgateway** | AAIF project (Jun 2026) | Candidate for the agent/MCP traffic gateway. |
| **x402** | x402 Foundation (LF) | Only for Project A's *external* monetization, if any. Internally we use an ordinary ledger. |
| **ERC-8004** | Draft | Ignore for enterprise. Use OIDC/SPIFFE identities instead. |

### 2.2 Harness candidates (the "brain loop" that runs *inside* the sandbox)
| Harness | License | Strengths | Concerns |
|---|---|---|---|
| **goose** | Apache-2.0, AAIF | General-purpose (not only coding), MCP-native, model-agnostic, CLI plus desktop, recipes | Isolation is optional or unclear, so it must be wrapped |
| **OpenHands (Software Agent SDK)** | MIT | SDK-first, Docker sandbox runtime, can drive other CLIs | Coding-centric defaults |
| **Codex CLI** | Apache-2.0 | Sandbox-first: Seatbelt, Bubblewrap, network off by default | Coding-centric; tied to OpenAI's ecosystem |
| **Claude Agent SDK** | Check license terms | Strong skills, subagents and hooks; mature tool loop | Not model-agnostic; licensing must be checked before deep customization |
| **Microsoft Agent Governance Toolkit** | MIT | Not a harness. A policy and governance layer (tool-call interceptors, MCP security gateway) | Young; claims are self-reported |

**Recommendation:** don't marry one harness. Define a **thin Harness Adapter interface** (`run(task, skills, tools, budget) → events`). Start with **goose or OpenHands SDK** for model-agnostic work, and keep Claude Agent SDK and Codex as swappable adapters. The *orchestrator* is ours and deterministic. The harness is a replaceable worker.

### 2.3 Isolation options
| Option | Isolation | Notes |
|---|---|---|
| **Firecracker microVM** (directly or via **E2B self-hosted**) | Own kernel; boot in about 125 ms | Strongest open option; E2B can be self-hosted |
| **gVisor** (runsc) | User-space kernel | Good default on Kubernetes; no GPU passthrough |
| **Kata Containers** | Lightweight VM per pod | K8s-native, VM-grade isolation |
| **Docker/OCI only** | Shared kernel | **Not enough** for untrusted LLM-generated code |
| Daytona | Disputed (Docker vs gVisor/Kata); production code reportedly closed | Check before using |

**Recommendation:** run Kubernetes with a **gVisor or Kata RuntimeClass** for routine tasks and **Firecracker (E2B self-host)** for high-risk code execution. Every sandbox is ephemeral, has egress denied by default, and holds **no long-lived secrets**. Credentials are injected by an egress proxy, the same way this cloud session's proxy works.

### 2.4 Planning pattern (what the evidence says)
- **ReAct** (pure loop): more robust per step, but context and cost grow without bound on long tasks. This is Automaton's failure mode.
- **Plan-and-Execute**: puts the cost up front and makes execution cheaper and faster. It loses its advantage if it replans after every step.
- **Use a hybrid:** a **planner** produces a typed plan (a DAG of steps, each bound to a skill), **bounded ReAct runs inside each step**, and **replanning happens only on step failure or a changed observation**, with a cap (for example ≤2 replans).

---

## 3. Shared reference architecture (both projects)

```
                ┌───────────────────────── CONTROL PLANE (deterministic, no LLM-executed code) ─────────────────────────┐
 Triggers ───▶  │  Event Router ─▶ Task Intake ─▶ Planner (LLM, small) ─▶ Policy/Budget Gate ─▶ Scheduler                │
 (webhook,      │        │                              │                        │                    │                   │
  cron, ticket, │        ▼                              ▼                        ▼                    ▼                   │
  queue, x402)  │   Task Store / State Machine     Skill Registry          Budget Ledger         Approval Queue (HITL)     │
                │   (durable, e.g. Temporal)       (SKILL.md + versions)   (tiers, circuit       (promotion gates)         │
                │                                                          breakers, chargeback)                          │
                └──────────────────────────────────────────────┬─────────────────────────────────────────────────────────┘
                                                               │ spawn (short-lived identity, scoped budget, skill bundle)
                ┌──────────────────────── DATA PLANE (untrusted) ▼ ───────────────────────────────────────────────────────┐
                │  Ephemeral Sandbox (gVisor / Kata / Firecracker)                                                         │
                │    └─ Harness Adapter → goose | OpenHands | Claude Agent SDK | Codex                                     │
                │         └─ mounted skills (read-only), workspace (scratch), no secrets                                   │
                └───────────────┬──────────────────────────────────────────────┬─────────────────────────────────────────┘
                                │ all egress                                    │ all tool calls
                        Egress Proxy (allowlist,                     MCP Gateway (OIDC/SPIFFE identity,
                        credential injection)                        RBAC per tool, audit log, rate limits)
                                                                               │
                                                        Enterprise systems / external APIs / LLM providers (via LLM gateway:
                                                        model tiering, token budgets, caching)
```

### Design rules (non-negotiable)
1. **Event-driven, never always-on.** No heartbeat loops. When idle, inference costs $0. Fixes Automaton's main economic flaw.
2. **Custody is separate from execution.** Secrets, wallets and signing keys never enter a sandbox. Proxies inject credentials when a request goes out.
3. **Deterministic orchestration, with LLMs only at specific nodes:** planning, a step's inner loop, and summarization.
4. **Budgets are first-class.** Every task carries a token, $ and wall-clock budget. Survival tiers become platform-wide circuit breakers: `normal → degraded (cheaper model) → paused → killed`.
5. **Model tiering.** Code handles routing and validation, a small model handles classification, and a frontier model is used only for the core deliverable.
6. **Skills are the unit of reuse and of evolution.** New capability is a *new versioned skill*, never a mutated agent. "Self-improvement" means proposing skill PRs that go through eval plus human review.
7. **Everything is auditable.** Every action is tied to a task ID, the identity of the human or trigger that started it, the skill version and the cost.
8. **Promotion gates.** Sandbox → staging → production requires automated checks (evals, SAST, policy) **plus** human approval for anything that writes to production.

### Core components to build (shared repo / platform)
| Component | Build vs adopt |
|---|---|
| Orchestrator + task state machine | **Build** on a durable workflow engine (Temporal, or a Postgres-backed queue) |
| Harness Adapter interface + 2 adapters | **Build** a thin layer; **adopt** the harnesses |
| Sandbox provisioner | **Adopt** E2B self-host or a K8s RuntimeClass; build a thin API |
| Skill Registry (versioning, signing, evals) | **Build** around the Agent Skills spec |
| Budget Ledger + circuit breakers | **Build**. This is the Automaton idea we keep |
| MCP Gateway + egress proxy | **Adopt** (agentgateway, Docker MCP Gateway, or similar) + policy (MS Agent Governance Toolkit, OPA) |
| LLM Gateway (routing, quotas, caching) | **Adopt** (for example LiteLLM-style) |
| Observability (traces, cost, evals) | **Adopt** OpenTelemetry GenAI conventions plus an eval harness |

---

## 4. Project A: Enterprise IT "Self-Funding Agent Factory"

### Reframed thesis
The Automaton concepts carry over as **governance mechanics**, not as literal autonomy:

| Automaton | Project A |
|---|---|
| Wallet / USDC | Internal **budget ledger** per agent, skill or service, funded from cost centers |
| x402 per-call payment | API-gateway **metering + chargeback/showback** |
| Survival tiers / death at $0 | **Lifecycle GC**: unused tools lose compute and auto-archive (for example after 30 days) |
| Self-replication | **Templated instantiation** per business unit, gated by approval |
| SOUL.md | Versioned agent manifest + AGENTS.md + skill bundle |
| Niche discovery | **Telemetry mining** (ITSM tickets, cloud billing, CI logs), using deterministic analytics first and the LLM second |

### Gaps the Gemini plan did not address
1. **Attribution and Goodhart.** Savings must be measured by an **independent verifier service**, never self-reported by the agent: a baseline vs post-change billing diff, counterfactual windows, and holdout groups.
2. **Agent sprawl.** "Replication" needs a global quota and an owner (a human team) for every live agent or tool.
3. **Data privacy.** Mining Slack, Teams or tickets touches personal data. Mining needs a DPIA, data minimization and redaction **before** any LLM sees the data.
4. **Change management.** Anything that writes to production (rightsizing, license reclamation) goes through the existing CAB/ITSM change process. The agent *drafts* the change; the change process executes it.
5. **Vendor reality.** ServiceNow, Microsoft and others are shipping autonomous IT agents. ServiceNow reports ~90% autonomous handling internally; these are vendor-reported figures. Project A must be different: **cross-platform, open, cost-governed, and self-garbage-collecting**. It should not compete on Tier-1 ticket bots.

### Suggested pilot order
1. **Cloud FinOps orphaned-resource reclaimer.** Hard-dollar savings, verifiable through billing APIs, read-heavy, and changes go via PRs or change tickets.
2. **Dependency/CVE patcher and CI optimizer.** Git PRs give a natural human review gate, and CI gives an objective pass/fail signal.
3. **SaaS license harvester.** Uses SSO and billing joins; reclamation goes through ITSM.

Pilot success metrics: verified $ saved ÷ platform cost (target >3× within 90 days), % of agent changes merged without rework, zero secrets in sandboxes (verified by audit), and mean cost per task.

---

## 5. Project B: AI platform for corporate accounting (Quarby category)

### 5.1 The reference company, verified
- **Quarby** (quarby.com) was previously **UpDraft** (Chattanooga, TN). Its relaunch post says growth was 20× since April; co-founder and CEO is Tim LaBelle. Its customers are described as pre-IPO companies, Fortune 500 companies and advisory firms. Its pillars are technical accounting, financial reporting (including SEC), accounting operations and corporate tax. Its agents "prepare work for your team's review and sign-off". These are all **self-reported**. I found no independent coverage, and no funding figures beyond Valor being listed as an investor.
- **Positioning rule:** we build a **product in the same category** with our own name, design, content and differentiation. We do **not** copy Quarby's branding, UI, wording or materials, and we do not present the product as Quarby. Features and workflows in this space are common practice and fair game. Their expression is not.

### 5.2 Market (crowded; differentiation is required)
- AI technical accounting: **Quillon** (formerly Acclara, $1.5M pre-seed, Apr 2026); **Gaapio** (has a *direct FASB licence*); askgaap.ai; finrep.ai.
- Adjacent: **Accrual** ($75M at launch, Feb 2026), Trullion, Zuora Revenue, Leapfin, plus the Big 4's own tools.
- Open-source reference: **`anushapundir/six-oh-six`**. An ASC 606 agent that reads a contract clause by clause, cites the clause and the guidance, drafts the memo, and grades itself with an eval harness. Worth studying before Phase 0.
- **Differentiation candidates:**
  1. Audit-evidence-grade traceability (see 5.4).
  2. An open, self-hostable deployment for companies that won't send financials to a SaaS.
  3. Skills customers can extend: their own policies become skills.
  4. Strong handling of AI-company revenue topics (principal vs agent for model costs, usage-based pricing, outcome-based pricing), which firms flag as the hottest 2026 judgment areas.

### 5.3 Corrections to the Gemini Project B advice
| Gemini said | Reality | Impact |
|---|---|---|
| "Basic ASC access is free; commercial feeds need licensing" | Free to **read** under click-through terms. The Foundation's terms were updated 2026-07-30. One unverified source says the Financial Accounting Foundation (FASB's parent) **prohibits AI use and refuses licences to generative-AI applicants**. Gaapio does hold a direct licence, so licences exist. | **Critical path item #1.** Contact the Foundation about licensing before building on Codification text. Never scrape asc.fasb.org. |
| Index IFRS for RAG | The IFRS Foundation states explicitly that **ingesting IFRS material into any AI system requires a licence**, whether for internal or external users. | Licence required even for internal use. Start US GAAP-only. |
| "Download public Big 4 guides (PwC, Deloitte…) into your RAG" | Their terms bar **commercial use, reproduction and automated extraction**. | **Do not index them** in a commercial product. Option: a *bring-your-own-licence* connector, where the customer's own subscription is accessed under the customer's credentials, or cite by reference only. |
| SEC EDGAR filings and comment letters | ✅ U.S. government works, usable. Includes 10-K/10-Q footnotes, EX-10 material contracts and CORRESP/UPLOAD comment-letter threads. | The **best free source** for golden datasets and disclosure benchmarks. |
| "No fine-tuning needed; data is for RAG + evals" | ✅ Agree | Spend effort on retrieval, verification and the eval set, not on training. |
| "Golden set of 50–100 CPA-verified cases" | ✅ Agree, and it is the **main moat** | Needs a CPA partner from day 1. |

### 5.4 Audit and regulatory context
- **PCAOB staff guidance (2026-12-17)** covers how auditors should assess a *company's* use of AI in financial reporting: risk assessment, and whether AI outputs are reliable evidence. Read the full text; the reported wording is unusual. Existing standards already hold that human users stay responsible for AI-assisted work, and that an AI output alone is not sufficient evidence.
- **Product consequence:** each memo must ship with an **evidence pack**. It holds:
  - the input document hashes
  - every retrieved source paragraph, with ID and version
  - the skill version, the model and its configuration
  - the agent trace
  - the result of the deterministic citation verification
  - the reviewer's sign-off

  That makes the tool support the customer's internal controls over financial reporting (ICFR) instead of becoming a control gap. It doubles as a sales argument.
- Cautionary example: a restatement disclosed in an 8-K in April 2026 (Veritone, per a secondary source) shows how a polished memo can hide a step-1 contract-existence error. The agent must **flag gaps** instead of writing past them.

### 5.5 Platform mapping
- **Skills:** one skill per standard or workflow: `asc606-five-step`, `asc842-lease-classification`, `asu-policy-diff`, `disclosure-draft-10k-revenue`, `memo-writer`. Each holds its question tree, required conclusions, memo template and deterministic helper scripts (for example SSP allocation math in Python, never computed by the LLM).
- **Dynamic planning:** the planner turns the contract and the request into a typed memo plan, for example the 5 steps of ASC 606 plus issues such as modifications and variable consideration. Each node has required evidence. A bounded loop runs per node. The plan replans only when the documents reveal a new issue, such as an embedded lease.
- **Citation verifier (deterministic, blocking):**
  - Every claim must point to (a) a source-document span (page plus bounding box) and (b) a retrieved guidance paragraph ID that exists in the licensed corpus.
  - Quoted text must match by string.
  - A citation that does not resolve fails the memo, and the agent revises or abstains.
- **Isolation:** one sandbox per tenant and engagement. The sandbox does document parsing, OCR, and DOCX/XLSX generation. It has no egress except the LLM gateway, which uses zero-data-retention providers. Encryption is per tenant. SOC 2 Type II is required for SaaS.
- **Human-in-the-loop by design:** statuses are `draft → preparer review → reviewer sign-off → locked`. The agent never marks a memo final.

### 5.6 MVP: ASC 606 memo generator (US GAAP only)
- **Inputs:** contract, MSA or SOW (PDF/DOCX, OCR with coordinates); the policy manual; prior memos; SSP/pricing tables (XLSX/CSV).
- **Knowledge:** licensed ASC 606 text (pending the licence; until then, a stub corpus for development only), SEC comment letters on revenue, public 10-K revenue footnotes.
- **Golden set:** 50–100 cases built from **EDGAR EX-10 contracts** plus synthetic edge cases (variable consideration, modifications, principal vs agent, material rights, embedded leases, contradictory amendments). CPA-written expected memos, binary assertions, and negative cases where the agent must abstain.
- **Release gate:** 0 unresolved citations; ≥95% of assertions passed; 100% abstention on the negative cases; CPA blind review against human memos.

---

## 6. Phased plan for the shared core

| Phase | Weeks | Deliverables |
|---|---|---|
| **0. Spikes** | 1–2 | Run goose + OpenHands SDK inside gVisor and Firecracker (E2B self-host). Measure cold start, isolation and skill loading. Pick the primary adapter. |
| **1. Skeleton** | 3–6 | Orchestrator + state machine; Harness Adapter v1; ephemeral sandbox API; egress proxy with credential injection; MCP gateway; OpenTelemetry tracing |
| **2. Skills & planning** | 7–10 | Skill registry (versioned, signed, eval-gated); planner (typed DAG) + bounded ReAct executor + capped replanning |
| **3. Budgets & governance** | 11–14 | Budget ledger, circuit breakers, model tiering, HITL approval queue, audit export |
| **4. Pilots** | 15+ | Project A pilot #1 (FinOps reclaimer) with an independent savings verifier; Project B ASC 606 memo MVP with citation verifier + evidence pack |

**Project B parallel track (starts week 1, not engineering):** licensing enquiries to the Financial Accounting Foundation (and later the IFRS Foundation); recruit a CPA design partner; build the EDGAR golden set; check the six-oh-six reference repo.

---

## 7. Open decisions

1. **Project B go-to-market:** internal tool for one company or commercial B2B SaaS. This decides the licensing path, SOC 2 and multi-tenancy.
2. **Primary language for the platform:** TypeScript (matches Automaton, goose clients, MCP SDKs) or Python (OpenHands, data tooling; Project B's document processing and Excel generation lean Python).
2b. **Project B:** is a CPA or domain expert available to author the golden set? First standard: ASC 606 (recommended) or ASC 842?
2c. **Project B guidance content:** pursue a direct FASB licence, require bring-your-own-licence from customers, or both?
3. **Primary harness:** goose or OpenHands SDK (decide after the Phase 0 spike); whether the Claude Agent SDK license allows the planned customization.
4. **Isolation tier:** K8s + gVisor/Kata only, or also Firecracker/E2B for untrusted code.
5. **Model providers and hosting:** any data-residency constraints or local models?
6. **Durable workflow engine:** Temporal or a lighter option.
7. **License for our own code** (open-source the core?).

---

## Sources
- Conway Automaton org and repo: https://github.com/Conway-Research · malicious-fork warning, issue #245: https://github.com/Conway-Research/automaton/issues/245
- Automaton coverage: https://aihola.com/article/automaton-self-funding-ai-agent · https://threadreaderapp.com/thread/2023877649475731671
- x402 reality check: https://www.coindesk.com/markets/2026/03/11/coinbase-backed-ai-payments-protocol-wants-to-fix-micropayment-but-demand-is-just-not-there-yet · https://forkast.news/the-x402-foundation-activated-a-27-year-old-internet-code-200-million-transactions-later-the-real-volume-is-still-tiny/ · https://majormatters.co/x402 · https://en.wikipedia.org/wiki/X402 · https://startupfortune.com/ai-agents-have-moved-over-200-million-payments-on-x402-but-half-may-be-fake/
- ERC-8004: https://eips.ethereum.org/EIPS/eip-8004 · https://github.com/sudeepb02/awesome-erc8004
- Agent Skills → AAIF: https://www.anthropic.com/news/donating-agent-skills-to-the-agentic-ai-foundation · https://agentskills.io/
- AAIF (MCP, goose, AGENTS.md): https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation · https://latent.space/wiki/aaif/
- Harness comparisons: https://farsideresearch.com/blog/best-open-source-agent-harnesses · https://nielmalan.com/blog/best-open-source-agent-harnesses-2026 · https://pinggy.io/blog/best_open_source_cli_coding_agents/
- Sandboxes: https://northflank.com/blog/daytona-vs-e2b-ai-code-execution-sandboxes · https://www.spheron.network/blog/ai-agent-code-execution-sandbox-e2b-daytona-firecracker/ · https://arxiv.org/pdf/2606.08433
- Governance / gateways: https://opensource.microsoft.com/blog/2026/04/02/introducing-the-agent-governance-toolkit-open-source-runtime-security-for-ai-agents/ · https://www.scalekit.com/blog/best-mcp-gateway · https://github.com/pellucon/enterprise-go-mcp-proxy
- Planning patterns: https://arxiv.org/pdf/2602.22638 · https://arxiv.org/pdf/2612.06883 · https://arxiv.org/pdf/2509.08646
- Quarby: https://quarby.com/ · https://quarby.com/news/updraft-is-now-quarby · https://www.caplight.com/company/tryupdraft
- Accounting AI market: https://pulse2.com/quillon-1-5-million-raised-for-audit-ready-ai-in-technical-accounting/ · https://www.cpapracticeadvisor.com/?p=177600 · https://github.com/anushapundir/six-oh-six · https://askgaap.ai/articles/spoke2-accuracy · https://uniqus.com/wp-content/uploads/2026/05/Built-on-Borrowed-Intelligence.pdf
- Guidance licensing: https://blog.techaccountingpro.com/p/financial-accounting-standards-board · https://www.finrep.ai/blog/ai-tools-for-technical-accounting-research · https://gaapio.com/blog/can-you-trust-ai-for-technical-accounting-research · https://www.ifrs.org/products-and-services/ifrs-accounting-licensing/ · https://dart.deloitte.com/USDART/obj/vsid/441069 · https://www.pwc.com/gx/en/site-information/terms-and-conditions.html
- PCAOB: https://pcaobus.org/news-events/news-releases/news-release-detail/pcaob-publishes-staff-guidance-for-auditors-regarding-companies--use-of-super-intelligence-in-financial-reporting · https://www.cfo.com/news/5-cfo-takeaways-from-pcaobs-generative-ai-spotlight/722569/
- Enterprise IT agents (vendor-reported): https://fortune.com/2026/05/05/servicenow-knowledge-2026-autonomous-workforce-microsoft-nvidia-ai-announcements/ · https://www.servicenow.com/uk/customers/now-on-now-autonomous-it-service-desk.html
