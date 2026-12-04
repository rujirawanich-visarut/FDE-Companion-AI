# Two stages with one selected revision

## Route the actual request

Analysis alone stays with Cartographer. Report drafting or rewriting without an instruction to export now defaults to a chat Markdown review. An explicit Markdown-only request always stays in review. A direct request for DOCX, including a new DOCX report, authorizes production immediately; do not impose an extra approval ceremony. A later clear instruction to export the chosen draft also authorizes production. A request to revise the draft is not an export request.

## Stage 1 — review only

Read source-selection/contract references as needed. Produce the requested Markdown code snippet in chat, with useful actual content rather than unfilled instructions unless an outline was requested. For editorial rewriting, identify the source and requested transformation. Separate evidence, inference, hypotheses and unknowns; don't research merely to export.

Do not discover executable paths, create scratch/snapshots/models/output files, or run preflight, prepare, conversion, checking or page rendering. Do not execute the code snippet. Keep the status outside the Markdown source:

> สถานะปัจจุบัน: **Draft Markdown for review only**
> ในขั้นตอนนี้ยังไม่ได้สร้างไฟล์ รันตัวแปลง หรือเริ่มกระบวนการเตรียมและสร้าง DOCX

Use that statement only when true of this stage's actual actions. If the user explicitly requests a Markdown file, create only that file and say so instead of claiming no files were created. This describes agent actions, not invisible host storage or internal UI artifacts.

Offer to revise or export and end the turn. Do not precompute a DOCX, auto-advance, schedule work, or treat silence/time as authorization. Keep revisions in review until an export request. There is no special approval keyword.

## Stage 2 — selected revision to DOCX

Use the accessible revision the user selected. If there is one clear current draft, do not ask again. Ask only when revision or export intent is materially ambiguous. Missing prior text stays unavailable; do not reconstruct from memory and call it exact.

Remove only the outer presentation code fence and the status outside the snippet. Preserve inner code fences and actual report content. Freeze now, not during review. For an editorial derivative preserve actual original source and requested change under the existing contract. Never invent original-source hashes. If only the selected draft is available, state the scope limitation; faithfully exporting that draft does not certify its equivalence to an inaccessible original.

Run the production workflow from SKILL.md and runtime-operations.md. Do not rewrite, shorten, add citations or change claims after source selection without the user's editing instruction. Account for unsupported syntax such as horizontal-rule markers during review or disclose literal fallback; do not delete it to beautify export. A revised source requires a new selected snapshot and fresh checks, not a modified old report.

Review status is not source_prepared. User acceptance is not content_match. Do not put conversational status into the report automatically. Report actual content and visual/delivery scope after production. This workflow does not split context windows, create another agent, or provide persistent memory.
