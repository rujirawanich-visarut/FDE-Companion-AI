# Story Packet 1.0.0 — declared structure only

This is a new adapter, not a change to Cartographer, Data Explorer or Steward schemas. Use for requested structured traceability, not compulsory inline drafting. All fields are supplied data; no authenticated reviewer/approval channel exists.

## Root

Exact fields: schema_version="1.0.0", packet_id (ASCII ID), revision (positive integer), sources, claims, communication, scenes, discovery_requests, review_scope="declared_structure_only". At least one claim and scene. Engineering bounds: 8 MiB serialized packet/input, 32 sources, 200 claims/scenes, 40 feedback requests, bounded text of 65,536 characters. Limits are implementation budgets, not cognitive constants.

Source exact fields: id, kind (text/json/data_explorer), version (nonempty declared version), data, snapshot_sha256. Text data is an exact accessible UTF-8 string; hash those UTF-8 bytes. JSON data is a supplied dict/array; hash sorted-key, ASCII-escaped, finite JSON with separators comma/colon and no spaces. No invented hash for inaccessible originals. A snapshot hash proves consistency, not authenticity or live execution.

For Data Explorer, data is the actual complete report 1.0.0. The checker retains its source.sha256, request_sha256, evidence_sha256 and scope, and checks the report fingerprint after excluding evidence_sha256. This does not rerun EDA or authenticate it. Do not strip the original schema/scope or call a prose hypothesis computed because its source contains a number. A missing/unsupported version stays unsupported.

Evidence reference: source_id, pointer (JSON Pointer, empty string means source root), optional finding_id. Escapes ~0/~1 supported; array indices are canonical nonnegative integers. If finding_id is declared it must identify the referenced node or an ancestor, not an unrelated finding. Text sources use empty pointer. JSON pointers identify supplied content, not semantic entailment.

## Claims

Exact fields: id, text, kind, evidence_refs, scope, required_qualifiers, revision_triggers, contradicts, anchors. Kinds: source-reported/computed/inferred/hypothetical/proposed/unknown. Scope is nonempty supplied text; revision_triggers and contradicts are arrays (contradicts refers to existing claim IDs). Source-reported/computed claims require references. Computed references must resolve to non-null structured results and cannot descend through undefined/not_computed/unsupported status. Labels still do not prove actual computation or causal truth.

Required qualifier: {id,text}. Each scene referencing that claim must declare the qualifier's presence via a qualifier_ref. What constitutes a material qualifier and whether a paraphrase preserves it need semantic review.

Numeric anchor exact fields: id, source_ref, value, display, rounding, unit, unit_ref, denominator, denominator_ref. The source_ref resolves to a finite JSON number. value is an equivalent bounded decimal string/number. display is a numeric spelling (no unit or grouping comma). rounding is {mode:"exact"} or {mode:"half_even",decimals:0..12}. Exact compares decimal values; half_even requires the exact declared fixed-decimal spelling. Numeric exponent magnitude is limited to 100 for this helper. Percentage/percentage-point conversions, arithmetic and unit conversions are not implemented: cite an actually computed derived source or request the check separately.

unit/denominator may be null with null corresponding reference; otherwise they must exactly match their supplied pointer values (including type). Declaring them absent cannot prove they were irrelevant. IDs and metadata anchors check declared consistency, not correct choice of measure. An unknown unit is not fabricated to fill a field.

## Communication, scenes and feedback

Communication exact fields (all nonempty text): audience, outcome, channel, language, resolution, requested_change. Resolution: answer_first/guided_discovery/contrast/direct. Say “none; faithful export requested” where appropriate rather than inventing an editing instruction. No personality, motive inference or authenticated-authority field.

Scene exact fields: id,function,headline,body,claim_refs,qualifier_refs,anchor_refs,visual_intent,transition. Text fields are nonempty; “none” can describe no visual/transition. Claim refs must exist and be unique.

Qualifier ref: {claim_id,qualifier_id,surface}. surface must be present in the scene headline/body. It can be a paraphrase, but lexical presence does not establish equivalent meaning. Anchor ref: {claim_id,anchor_id,surface}; surface must equal the anchor's declared display and occur in the scene. Each referenced claim's declared required qualifiers/anchors must be mapped. The checker does not scan every numeral or detect new unreferenced material claims in prose.

Discovery request exact fields: id,question,claim_refs,support_if,falsify_if,alternative,fallback,scope. Text is supplied and checked structurally; no source search/execution is performed by the helper.

## Status and revision

CLI: check_story_packet.py PACKET.json [--report NEW.json] [--expected-packet-sha256 SELECTED_HASH]. Exit 0 structural_match, 3 structural_mismatch, 2 unsupported_check/input failure. JSON stderr is used for loading/publishing failures; argparse usage errors can be ordinary text. Read actual exit/status rather than inventing a verdict.

Output binds the entire packet's canonical hash and records declared coverage. Supplying an expected selected hash rejects edits relative to that selection. Without a prior binding the helper evaluates the new supplied packet; it cannot know an earlier version existed. Changed source/request/claim/scene requires fresh checking and affected downstream content review. Never rewrite snapshot hashes just to make stale material pass.

structural_match is NOT semantic faithful, factual truth, source authentication, independent review, persuasion or approval. Undeclared omissions and misleading paraphrases may pass; record and review them separately. Empty declarations do not certify the rest of a response.
