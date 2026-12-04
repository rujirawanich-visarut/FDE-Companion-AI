# Runtime profiles — separate who builds from where it runs

Read when selecting the brief's builder and target runtime. These profiles guide specifications; they do not enable platform capabilities or require external agents. Apply only the relevant constraints and emit one specification.

## MODE-A — Coding agent / repository builder

Use when a recipient is to implement files, interfaces or executable behavior.

- Identify the accessible repository and permitted change surface. Inspect relevant manifests, existing interfaces, schemas and checks when available. Proposed paths stay proposed until supplied or inspected.
- Specify observable behavior, I/O, negative scope, dependency constraints and recovery appropriate to the change.
- Use real test/build commands only when known. If the compiler has no shell or repository, state that limitation and define checks for the builder to resolve; do not claim they ran.
- Separate the build's blocked mutations from safe independent work. Do not require production access just to build a bounded manual-input prototype.

## MODE-B — Enterprise knowledge / work-system runtime

Use for knowledge-grounded assistance, prompt stacks or business workflows in an enterprise host.

- Specify source scope, provenance, intended users and actual access boundaries. Named systems, knowledge sources and connectors are not proof of access or current retrieval.
- Define the output, missing/conflict states, authority boundaries and review path needed for the use case. Where applicable, distinguish evidence preparation, recommendations and human commitments.
- Name retention, storage or audit needs only when the task requires them. Existing storage and identity controls must be verified; do not invent a durable log, approver, connector or RBAC enforcement.
- Express meaningful acceptance scenarios and human/host review where deterministic checks cannot establish the claim. A prose guardrail is not an implemented control.
- Use enabled capabilities; specify a manual or draft-only fallback for a material unverified integration. Do not import a new runtime because the host lacks an optional feature.

## Hybrid — MODE-A build -> MODE-B runtime

Example: Codex prepares a skill package for Polymath in Copilot. The coding agent builds the artifact; Copilot is the intended host; the human selects the actual installation and review route.

Carry both file/package requirements and relevant evidence/authority constraints into the same brief. Keep author-side cases, expected answers and deployment records separate from runtime inputs. Choose host-specific metadata and packaging only when supported by the actual target.

When the builder or runtime is unchosen, keep the choice open if it does not change the useful draft. Ask only when the choice changes material scope or acceptance. A title such as Copilot, FDE Lead or executor does not establish an actual connection or delegated authority.
