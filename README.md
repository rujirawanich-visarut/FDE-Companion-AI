<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# FDE Companion AI Harness

**Bring work knowledge into design. Let field evidence change the design.**

A portable, Polymath-derived agent harness for discovery, evidence exploration, bounded specifications, learning through small experiments and faithful communication. One companion uses a shared epistemic stance and seven bounded capabilities. Cartographer is a foundation for inspectable meaning, not a compulsory gateway.

Version **0.1.0 — local pre-release**. Core/resources and host packages are built and checked locally as recorded in [the verification record](docs/VERIFICATION.md). Native discovery and end-to-end behavior in Copilot, Antigravity and a fresh Codex session require separate trials. This is an instruction/resource harness, not a hosted service, new foundation model or policy-enforcement engine.

## Start with the portable core

Give a host access to this checkout and ask:

> Read HARNESS.md and use it for this FDE Companion task. Begin from the case I provide, use only the relevant capabilities and enabled tools, and keep unverified practice distinct from approved rules. Do not start implementation or deployment unless I request it.

Then tell a real or clearly synthetic case. A short question can stay short; a specification request can go directly to the compiler. No completed interview, graph database or cloud subscription is required for the conversational baseline.

ไทย: “อ่าน HARNESS.md แล้วช่วยฉันคลี่ความเข้าใจจากเคสนี้ก่อน ใช้เท่าที่จำเป็น และคงสิ่งที่ยังไม่รู้ไว้ ยังไม่ต้องรีบทำสเปก”

## Build a host package

Python 3.11+ is needed for the local packaging tools, not for a plain-text conversation. From this repository:

```text
python tools/build_host_package.py codex --output ../fde-codex-0.1.0
python tools/build_host_package.py antigravity --output ../fde-antigravity-0.1.0
python tools/build_host_package.py copilot --output ../fde-copilot-0.1.0
```

Each destination must be new. The builder does not overwrite workspaces, modify user/global configuration, install a skill or call a provider. Open the generated `HOST.md` for the next step.

For the complete canonical source distribution, including the development and evaluation source:

```text
python tools/build_source_release.py --output dist/fde-companion-ai-harness-0.1.0-source.zip
```

The source archive is for sharing/development, not a single runtime skill upload.

| Host | Prepared binding | Guide |
|---|---|---|
| Codex | Workspace `AGENTS.md`, core and native skill folders | [Codex](adapters/codex/README.md) |
| Antigravity | Workspace `AGENTS.md`, progressive `.agents/rules/*.md`, and `.agents/skills` | [Antigravity](adapters/antigravity/README.md) |
| Microsoft 365 Copilot Agent Builder | Agent instructions and separate skill ZIPs | [Copilot](adapters/copilot/README.md) |

Adapters preserve the same source contracts while changing loading/resource paths. Same core does not promise identical model responses, tool access or permissions. Follow the generated guide rather than uploading the repository or its evaluation answers.

## Capabilities

| Capability | Job |
|---|---|
| Cartographer | Structural understanding, diagrams and competing representations |
| Data Explorer | Descriptive evidence from accessible tables |
| Research Companion | Question-directed source discovery and comparison |
| FDE Intent-to-Spec Compiler | Bounded Octa-Spec v2.1 and builder handoff |
| Learning Lab | Chosen rehearsal, walkthroughs and small diagnostic artifacts |
| Story Architect | Audience-specific narratives that preserve evidence and ownership |
| Document Steward | Selected-content reports and requested Word export |

Resource roots and versions are in [catalog.json](catalog.json). Read only the selected entrypoint/references. Helpers are source code supplied with their capability; no remote API, independent reviewer or automatic skill-to-skill call is implied.

## Evidence and field learning

Keep source, interpretation and proposed change distinct. Separately preserve what was reported, inspected or tried and who may actually decide. A correction can revise an authority map without granting authority. A successful prototype is not production validation. Missing tools should produce useful scoped help, not fabricated execution or an all-unknown refusal.

The working map is task-local by default. The harness creates no background monitoring, memory drawer, automatic transcript store or knowledge publication. [Architecture](docs/architecture.md) and [portability](docs/portability.md) explain the boundaries.

## Development and verification

Install declared developer/optional dependencies only when you choose to:

```text
python -m pip install -r requirements-dev.txt
python tools/validate.py
python -m unittest discover -s tests -v
```

Graph and CSV/numeric helpers use the standard library. Excel, plots and DOCX need the applicable packages in `requirements-optional.txt`; no helper installs them. Packaging tests and helper tests are different from conversational/host evaluation. [eval/README.md](eval/README.md) describes public-safe behavioral trials; expected answers are never included in host packages.

## Attribution and licensing

The selected runtime/code/operational contracts use **AGPL-3.0-only**; designated explanatory documentation uses **CC-BY-SA-4.0**. This is a split by file function, not a choice of either license for every file. See [LICENSE.md](LICENSE.md), [license-map.json](license-map.json) and the full texts in `LICENSES/`.

Identified incorporated MIT visual-planning material retains its original notice in [NOTICE.txt](NOTICE.txt) and the Cartographer package. Baseline source records are in [BASELINE_PROVENANCE.json](docs/BASELINE_PROVENANCE.json). This attribution is not a certification of unprecedented originality, patent clearance or vendor endorsement. No enterprise data or private development conversations are included as product sources.

No public repository, tenant deployment or release has been created by this local build. When publishing, distribute the corresponding source repository along with generated artifacts and review the selected public files and provenance record.
