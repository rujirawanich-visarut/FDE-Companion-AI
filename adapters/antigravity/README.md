<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Antigravity adapter

Build a new workspace with `python tools/build_host_package.py antigravity --output ../fde-antigravity-0.1.0`. Open it and use the prompt in generated HOST.md to load HARNESS.md for the chosen task. No global rules are changed.

The current official skill guide describes workspace `.agents/skills` discovery for the App, CLI and IDE. This package uses that layout and resolves catalog paths to the generated folders. Skill availability and actual tool access must still be checked in the selected surface; this build has not run an Antigravity session.

Official reference checked 2026-12-04: [Agent skills](https://antigravity.google/docs/skills). No agent SDK, plugin installation, provider call or special workflow command is required by this adapter. Native discovery and semantic behavior are separate from local package checks.
