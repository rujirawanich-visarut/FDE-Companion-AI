<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Architecture

Polymath is the primary substrate: identity, user intent, shared epistemic discipline and human authority. Cartographer supplies a way to make relations, assumptions and evidence inspectable. Learning Lab supplies chosen learning/rehearsal/maker interactions. Neither is a mandatory execution gateway.

```mermaid
flowchart TD
    U[Current user request] --> H[Portable harness core]
    H --> D[Direct help]
    H --> S[Selected bounded capability]
    C[Task-local meaning and evidence] <--> H
    S --> O[Requested artifact or answer]
    D --> O
    O --> R[Proportionate inspection]
    R --> P[User and actual decision owner]
    P --> F[Correction or field evidence]
    F --> C
```

This is a responsibility model, not an executable state machine. New inputs can change only affected parts. Source, Interpreted and Proposed are representation types; evidence basis and authority remain independent dimensions. No universal graph/JSON store is required.

`HARNESS.md` owns shared behavior; `core/` holds conditional detail; `skills/` holds seven existing bounded capabilities; adapters bind resources to actual hosts. All operate inside one companion. A generated package can carry versioned resources without implying a live shared-state API or a new independent reviewer.

The C4 reference's Interaction API, policy service, workers, databases and telemetry remain optional extensions for needs the selected host cannot meet. They are not implemented here. Actual access/action controls belong to the host; semantic inspection in this harness cannot authenticate approval. A future gate must be checked at real tool dispatch, including credentials and bypass paths, not inferred from an arrow or a keyword rule.

No durable context or background learning is created. Materialize a handoff/revision note only when the task needs it or the user asks to save. Original inspected snapshots remain available as such; corrections/new sources create a distinct revision rather than rewriting provenance.
