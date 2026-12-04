# Two separate checks

## Content

Run check_document_fidelity.py against actual saved DOCX plus bound content JSON/snapshot. The stdlib extractor independently reads body order, source block controls, actual paragraph styles/heading outline levels, run text/emphasis/links, native numbering definitions/start overrides, tables and embedded images/alt text. It does not use the renderer to reconstruct output. Unsupported body constructs, hidden/unanchored text, malformed package parts and unsupported merged/nested table cells do not silently pass.

content_match: all supported block comparisons matched the selected accessible source model. This is not factual correctness, semantic equivalence of a derivative to the original, native equation/footnote verification, independent review or compliance approval.
content_mismatch: concrete block differences/counts are returned; repair before faithful delivery.
unsupported_check: extraction cannot cover the actual file; never label it content_match. Source/model validation failures are invalid input, not a match.

Reports bind source/model/final DOCX hashes and actual styles XML hash. They are technical self-check records, not signatures. Unresolved citations and visible fallback syntax remain limitations even when text matches. No persistent memory or external approval is created.

Package bounds: compressed DOCX ≤30 MiB, ≤2000 parts, ≤100 MiB total expanded, each part ≤30 MiB, XML part ≤12 MiB and XML nesting ≤64. Traversal, duplicate entries, DTD/entities, unsupported active content and external nonhyperlink relationships reject. No unchecked ZIP extraction or remote content execution.

## Visual

The runtime checker returns visual_status=not_run. Set a separate page-review record only from actual final DOCX rendering and human/model image inspection, binding the same final file hash and inspected pages. No supplied model flag proves a renderer ran. Use real host capability only; no automatic installation or network font download.

Inspect every final sample page: Thai marks, glyphs, clipping, overlaps, heading breaks, tables/repeated headers, code/newlines, long URLs/references and blank-page balance. Repair layout without rewriting source, then rerun content checking on the final file. HTML or style XML is not Word pagination evidence.

“Review completed” is not “no defects found”. Record reviewed_with_findings or reviewed_no_material_findings with concrete observations. A heading stranded at page end without following substantive content, or a needless two-line final page, is a pagination finding even when content matches. Use bounded repair as described in runtime-operations.md; disclose unresolved defects. Do not reject every sparse page: record case-specific reasons such as an intentional section break or indivisible content.

Bind the page-review record to the same final DOCX hash as the checker. Copying to a delivery location requires read-back hash comparison when possible. If the host rewrites the delivered file, old file hashes do not cover it; check the actual rewritten copy. A host link alone is not proof of byte identity. Keep selected source/model/report available for the request; never claim permanent storage. See runtime-operations.md for bounded recovery and truthful six-dimension outcomes.

If rendering/inspection is unavailable, report “Content checked; page layout not visually reviewed” in the user's language. Keep document/source support useful without falsely claiming visual review. If content checking fails or is incomplete, explain the narrow limitation and mark a draft appropriately; do not issue a “verified final” label.

Content checks never prove that inaccessible chat content was captured exactly. If exact source selection is unavailable, resolve that first or clearly qualify the exported scope.
