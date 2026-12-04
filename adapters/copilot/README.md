<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Microsoft 365 Copilot Agent Builder adapter

Build with `python tools/build_host_package.py copilot --output ../fde-copilot-0.1.0`. Use generated `agent-instructions.txt` for a new candidate agent and review the generated skill ZIPs through the target's supported interface. Do not upload this source repository, tests or eval answers.

The package has a core resource skill and seven capabilities. Each ZIP has SKILL.md at its root. Microsoft currently documents up to eight Agent Builder skills, packages up to 50 MB and skill instructions under 20,000 characters. The builder checks those package constraints. Tenant policy and actual availability still govern use; no tenant was changed or tested here.

The core resource skill carries portable contracts for relevant FDE work, not a mandatory gateway. The agent instructions already preserve direct help and the essential epistemic boundaries.

Official reference checked 2026-12-04: [Add skills in Agent Builder](https://learn.microsoft.com/en-us/plugins/agent-builder-add-skills). These instructions target Agent Builder, not a promise about personal Chat uploads or other Copilot surfaces.
