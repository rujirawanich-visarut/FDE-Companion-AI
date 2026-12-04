<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Codex adapter

Build a new workspace with `python tools/build_host_package.py codex --output ../fde-codex-0.1.0`, then open that directory in Codex and ask it to use HARNESS.md for the current FDE task. The generated AGENTS.md keeps ordinary repository work direct; it does not start every skill or an interview.

Codex documents repository guidance through AGENTS.md and local skill discovery through `.agents/skills`. This builder places canonical resources in that layout and rewrites only catalog resource paths. It does not modify a personal profile or an existing workspace. Check for inherited/duplicate same-name skills and actual enabled tools in the session.

Official references checked 2026-12-04: [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [skills](https://learn.chatgpt.com/docs/build-skills). Local package/CLI tests do not establish fresh-session discovery or task benefit; try the separate author-side behavioral cases.
