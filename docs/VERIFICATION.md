<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Verification record

Version 0.1.0, prepared 2026-12-04. Verification was performed locally on Windows with Python 3.13. No host/model behavioral trial, installation, tenant change, provider call or public publication was performed.

## Observed local checks

| Command/work | Observed result | What it establishes |
|---|---|---|
| `python tools/validate.py` | PASS: 122 selected files, 7 skills, 112 active local links | Source shape, metadata, Python syntax, links, inventory and imported-byte binding |
| `python -m unittest discover -s tests -v` | 16 tests passed | The bounded helper/packaging/validation cases described below |
| Build `codex` package | Created 93 files | Generated workspace artifact; not native activation |
| Build `antigravity` package | Created 92 files | Generated workspace artifact; not native activation |
| Build `copilot` package | Created 19 files including eight skill ZIPs | Generated Agent Builder artifact; not upload acceptance |
| `git init -b main` | Local repository initialized | Local source organization; no commit, remote or publication |

Packaging checks include root SKILL.md in Copilot ZIPs, actual resource paths in native catalogs, complete per-package license inventories, preserved original MIT notice bytes, manifest-to-file byte agreement, reproducible archives and exclusion of author-side eval/tests/tools from runtime inputs. The builder rejects existing destinations, source/ancestor outputs and archive traversal.

Helper checks executed the bundled graph and CSV kernels on synthetic inputs: Thai-label preservation, supplied sink/cut structure, dangling-edge rejection, labels treated as inert data, expected numeric mean/count, unchanged source bytes and missing-input rejection. They do not validate the causal meaning of a graph, population representativeness, engineering decisions or all optional helper operations.

The source-release test includes development/helper source and excludes generated/private output. An unlisted workspace file is not included in the release archive. The Markdown link checker distinguishes literal code examples from active links.

## Not established

- Fresh-session skill discovery, host resource access and actual model routing in Codex, Antigravity or Copilot.
- Conversational quality, appropriate omissions, stable meaning preservation or field/business benefit. Ten authored cases are available in eval/, not executed results.
- Optional Excel/plot/DOCX operation, visual page review, external source retrieval or authenticated approval.
- A universal policy-enforcement engine, durable context service, tenant certification or legal/provenance clearance.

Official loading/packaging references were checked on 2026-12-04 and are linked in the adapter guides/profiles. Source review, package construction, native activation and observed task benefit remain separate evidence.

Generated artifacts are under ignored dist/. The canonical source release includes the selected repository files and their license/provenance records, not private development context or .git history. Inspect the actual archive/inventory before external distribution; no public release date is asserted here.
