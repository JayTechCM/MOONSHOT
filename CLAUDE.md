# MOONSHOT: agent instructions

Read `docs/INITIAL_CONTEXT.md` before doing anything substantial. It holds the architecture, the design rules and the open decisions.

## Ground rules
- **This repository is public.** Never commit secrets, customer data, or copyrighted guidance text (FASB ASC, IFRS, Big 4 guides). SEC EDGAR material is OK.
- Follow the design rules in section 3 of the context doc: event-driven; secrets never enter a sandbox; deterministic orchestration; budgets on every task; skills as the unit of reuse.
- Spikes live in `spikes/<name>/`. Each has a `README.md` with goal, method, results (measured numbers), verdict, and the next steps.
- Architecture decisions go in `docs/adr/NNNN-title.md` (context, options, decision, consequences).
- Work on a branch and open a PR to `main`; never push to `main` directly.
- Project B: we build a product in the same category as Quarby. Do not copy its branding, UI, wording or materials.
