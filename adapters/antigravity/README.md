<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Antigravity adapter

Build a new workspace with `python tools/build_host_package.py antigravity --output ../fde-antigravity-0.1.0`, then open that directory in Antigravity (App, CLI `agy`, or IDE). No global rules or personal profiles are modified.

This adapter binds the canonical harness to Antigravity's documented workspace discovery layout for automatic turn-1 loading:

- `AGENTS.md`: compact always-on workspace rule (< 24 KB) carrying direct-first restraint, shared epistemic/authority invariants, and single-primary-skill routing disambiguation.
- `.agents/rules/*.md`: three flat progressive-disclosure rules (`fde-working-method.md`, `epistemic-contract.md`, `routing-and-handoffs.md`) using `trigger: model_decision` so deeper contracts load automatically only when relevant.
- `.agents/skills/*/SKILL.md`: all seven bounded capability packages with tightened discovery descriptions and explicit negative boundaries.

Open the workspace and start directly with your case—no mandatory activation prompt is required. An optional explicit prompt remains in generated `HOST.md` if you want to verify or override loading manually. Skill availability and actual tool access must still be checked in the selected surface; this build has not run a live Antigravity session.

Official references checked 2026-12-04: [Agent skills](https://antigravity.google/docs/skills), [Rules](https://antigravity.google/docs/rules), and [Customization discovery](https://antigravity.google/docs/customization-discovery). Native discovery and semantic behavior remain separate from local package checks.
