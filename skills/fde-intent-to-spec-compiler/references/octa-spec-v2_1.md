# Octa-Spec v2.1 — bounded specification and handoff

Read for a requested full specification, or selectively for an affected box. This is the output contract used by FDE-Intent-to-Spec Compiler 1.0.0; the skill version and template version are separate.

Keep the eight boxes compact. Use the user's language and existing domain terms. State `Not applicable` where appropriate, not invented detail. A usable draft can retain unknowns and hold only the affected work. No fixed readiness score, question quota or mandatory JSON handoff is required.

At the beginning identify the specification's purpose, draft/review status, available source basis and material dependencies. Use existing source locators where available; do not invent filenames, citations, inspection or approval. Mark consequential requirements as source-supported, user-selected, reported or proposed in the host's terms. Labels need not be repeated on every trivial sentence.

## Box 1 — Executive Teleology: what and why

- Describe the problem/friction, desired observable result and practical value.
- Identify the human decision owner when known and the limit of delegated responsibility. Unknown ownership need not block explanation or every part of a draft.
- Name useful help, when it should be omitted, and a material failure that would refute its usefulness.

Preserve the business problem. An agent, dashboard, workflow or automation is an implementation choice unless actually required. Do not promise realized benefit from a plausible design.

## Box 2 — Builder and target runtime

- Declare the primary build mode and target runtime profile; use [runtime profiles](runtime-profiles.md) for relevant constraints.
- Separate compiler, builder, deployed capability and human reviewer. `MODE-A build -> MODE-B runtime` is a legitimate hybrid, not two agents already connected.
- Record known enabled capabilities, important proposed choices and host assumptions still to verify. Give a supported fallback or a focused verification task where it matters.

For a business-workflow specification, an unchosen software stack can remain unknown. Do not anchor implementation simply because the source mentioned a platform.

## Box 3 — Bounded functional surface and outputs

- State observable behaviors and the I/O contract, including missing, conflicting and uncertain inputs where relevant.
- Preserve case/entity boundaries, temporal meaning, units and material exceptions. Do not silently convert an evidence cue into an authoritative rule.
- Identify necessary outputs, consumers and formats. Label uninspected destination paths as proposed. Separate runtime material, domain/context references and author-side evaluation assets.
- Select the smallest useful package. Add scripts, schemas, templates or host metadata only when their purpose and support are established.

Keep candidate operational rules separate from enabled behavior. If a threshold lacks a basis, specify the affected function as awaiting configuration or restricted to clearly synthetic demonstration; do not supply a numeric default to make the prototype appear complete. Proposed alternatives may be shown for human selection without treating selection as already made.

## Box 4 — Leaving-alone boundaries

Define permitted changes and what must remain intact: existing files/interfaces, authoritative policy meanings, source data, human decisions and architectural constraints relevant to this task. Preserve distinctions between reported practice, a draft and an approved rule.

Do not turn one example into a domain-wide prohibition. Leave routine implementation choices to the builder inside the delegated change surface.

## Box 5 — Invariants and evidence boundaries

- State actual applicable constraints with their basis: data access, dependencies, licensing, security, decision ownership and performance when known.
- Distinguish genuine requirements from proposed safeguards and unresolved candidate rules. Provisional wording does not confer operational authority.
- Specify traceability for consequential claims, treatment of contradictory sources and missing anchors, and actions reserved for humans.
- Where enforcement matters, name the mechanism to build or verify. Instructions saying "human review required" do not establish an implemented review gate.

A requirement to show `Reported rule — not verified` can be binding for the prototype without making the reported rule binding in operations. Neither inspecting a source nor a model-generated verdict authenticates approval.

## Box 6 — Stop, hold and escalation

Identify the affected action/conclusion, the missing or conflicting basis, what can continue, and the specific evidence or choice needed to resume that part.

Distinguish:

- **Build boundary:** e.g. an unresolved overwrite, incompatible schema or unauthorized connection blocks that mutation.
- **Feature boundary:** e.g. missing approved criteria keeps that classification feature unavailable while intake or a timeline can still be built.
- **Case boundary:** e.g. contradictory timestamps prevent a trustworthy case conclusion; preserve input and show the conflict.

Apply the boundary proportionately. Do not halt the entire assignment for an unrelated failing test or inaccessible optional reference. Missing credentials never authorize searching for secrets. Permission to draft is not permission to deploy; existing explicit authorization need not be requested again.

## Box 7 — Verifiable and falsifiable Definition of Done

Choose checks that can establish the claim being made:

- **Technical:** relevant syntax, schemas, packaging, interfaces and regression checks. Supply exact commands only when known from accessible material; otherwise give proposed checks for the builder to resolve. Do not invent a test executable or `falsify_cmd`.
- **Behavioral/semantic:** describe representative inputs, acceptable conclusions, prohibited claims and meaningful omissions. Include a useful-use case, an omission/control case and a material negative probe. Judge meaning and retained evidence, not just headings or keyword presence.
- **Context/rule tuning, when relevant:** separate tunable configuration from policy, preserve source/rule versions and distinguish tuning examples from frozen evaluation cases. One override or expert correction does not silently rewrite the rules or expected answers.
- **Consumer delivery:** inspect the actual file/answer, destination and applicable contract. Existence, a nonempty file or exit code 0 alone does not establish usable content. Hashes can establish byte agreement, not meaning or approval.

Keep authored tests, static checks, walkthroughs and executed host results distinct. State what each can refute and what still needs tenant/user review. Do not promise deterministic semantic verification, install an evaluator or impose a generic sample-count threshold.

## Box 8 — Dispatch prompt for the actual recipient

Provide one copy-pasteable prompt containing the task, builder/runtime relationship, essential context, permitted change surface, constraints, acceptance and affected-part escalation boundary.

- **Same context:** reference Boxes 1–7 instead of repeating them verbatim. Make clear that the boxes must accompany the prompt if it is copied elsewhere.
- **Fresh recipient:** include the essential information and identify actual supplied attachments, source locators and unresolved dependencies. A filename is not proof that the recipient can open it. If a key source is absent, state what is missing and bound the work accordingly.
- **Targeted revision:** update the dispatch prompt only if the change affects it; do not regenerate unrelated boxes.

Preserve what/why and genuine constraints while leaving how flexible. Generating this prompt does not send it, invoke a builder, approve operations or prove a complete one-shot execution will succeed.
