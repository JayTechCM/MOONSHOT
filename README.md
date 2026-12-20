# MOONSHOT

Monorepo for two projects that share one agentic platform core:

- **Shared platform** (`platform/`): an open-source agent harness behind an adapter interface, running inside ephemeral isolated sandboxes, with Agent Skills (`SKILL.md`), dynamic planning (a typed plan DAG with a bounded loop per step), a budget ledger, and an MCP/egress gateway.
- **Project A: Enterprise IT agent factory** (`projects/it-factory/`): event-driven agents with budget lifecycle management, governance and verified savings.
- **Project B: Accounting AI** (`projects/accounting/`): technical accounting memos, disclosures and workpapers, with a deterministic citation verifier and evidence packs.

Start with [`docs/INITIAL_CONTEXT.md`](docs/INITIAL_CONTEXT.md).

| Path | Purpose |
|---|---|
| `docs/` | Context, architecture decisions (`docs/adr/`) |
| `platform/` | Shared core (orchestrator, harness adapters, sandbox, skills registry, ledger) |
| `projects/it-factory/` | Project A |
| `projects/accounting/` | Project B |
| `spikes/` | Time-boxed experiments; each spike has its own README with findings |
| `research/` | Research notes and datasets manifests (no copyrighted guidance text) |
