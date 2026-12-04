# Production operations and bounded recovery

Read only when entering DOCX production or recovering execution; review-only chat does not run these steps.

## Discover actual resources

Use the host-provided resolved skill root first. Inspect the selected skill's resource interface when available: expect SKILL.md, scripts/prepare_document.py, scripts/document_contract.py, scripts/render_docx.py, scripts/check_document_fidelity.py and referenced assets. Resource identifiers may not be executable filesystem paths.

Resolve the root containing those files; do not assume catalog IDs, nesting depth, cwd or workstation paths. If the host offers resource materialization, use that actual mechanism into owned scratch preserving the relative layout. Do not invent an API. If filesystem search is necessary, search only identified skill/catalog mounts by the skill directory and exact script names, including deeper descendants. A shallow max-depth search or truncated/permission-denied search is not proof of absence. Do not scan the entire filesystem or unrelated enterprise storage.

If unresolved, make at most one justified discovery retry with a corrected scope. Distinguish unavailable resources from incomplete/inaccessible discovery. If resources are listed but physical paths not resolved, do not silently switch generators. Prefer selected-source/Markdown support after bounded failure. A custom generator may produce only a disclosed draft fallback within the user's request; it has no packaged checker result unless actually checked.

## Scratch and no-clobber probe

Select a fresh request-owned local directory from actual host capabilities, such as tempfile's candidate or a host-provided work area. On a POSIX host with known delivery-mount limitations, an available /tmp directory is a candidate, not a universal requirement. Do not categorically ban /mnt/data or assume any named mount supports publishing.

Before preparing source, test a small owned canary using the packaged document_contract.py `publish` function, loaded from its resolved path with importlib.util. This tests create/write/flush/fsync and publication: Windows uses os.rename; other systems use os.link. Read the bytes back, then confirm a second publish to the same name rejects without changing them. Clean up only the canary created by this request. Never reimplement publish, disable no-overwrite, install packages or change mount permissions as a workaround.

If the probe fails, record operation, errno if present and exact error, and try at most one different local candidate. No usable candidate means a scoped failure, not fabricated source preparation. renderer --preflight tests python-docx only, not page renderer/fonts/filesystem support.

## Recovery

Keep real exit code, stdout/stderr and operation. Classify discovery, source/input, filesystem, dependency/creation, fidelity, page-rendering or delivery failure; the CLI's generic error status alone may not distinguish them. Do not diagnose every PermissionError as rename failure.

For filesystem failure, preserve frozen source bytes/hash. Inspect partial outputs: prepare can publish a snapshot before model publication fails. Never continue with an incomplete pair or overwrite it. Move to a fresh directory passing the probe; copy source/assets with verified hashes and preserved relative bindings. Reprepare if locators require it, recording the new model hash. Retry the workflow once; a repeated failure ends automatic recovery. Never rewrite source to force a match or purge shared directories.

For content mismatch, repair the document against the existing source, not the source against the document. After any layout repair rerun content checking and inspect actual final pages. Use at most two layout-repair cycles after first rendering; unresolved defects must be disclosed rather than called flawless.

## Six outcomes and file binding

Keep a small request-local operational record when production runs. These are factual observations, not a new state machine or signed attestation:

| Dimension | Values and evidence |
| --- | --- |
| Resource | resolved / unavailable / discovery_incomplete; actual root/interface and inspected files |
| Preparation | not_run / prepared / failed; selected scope, mode, source/model hashes, actual exit code |
| Creation | not_run / created / failed; actual DOCX path/hash, preset, exit code |
| Content | not_run / content_match / content_mismatch / unsupported_check / invalid_input; actual checker report bound to this file |
| Visual | not_run / reviewed_with_findings / reviewed_no_material_findings; renderer, file hash, pages inspected, findings |
| Delivery | not_attempted / copied_and_hash_matched / host_link_only / failed; destination identity when exposed and hash when readable |

Keep source, model and reports available for the request's lifetime; deliver the requested DOCX by default, evidence when useful or requested. Don't promise persistent scratch or permanent links. Keep logs scoped; don't transmit enterprise text to unrelated services.

Copy the final checked bytes to a fresh host delivery destination without overwriting. If readable, hash the destination and compare it to the checked file. If the host rewrites/normalizes the DOCX, the old hash no longer binds it: rerun fidelity and visual review on the actual delivered copy when possible. Do not edit reports to hide a mismatch. If only a host link exists, state that local output was checked but destination bytes were not verified. This skill supplies no OneDrive upload API.

Filename “Verified”, block anchors, user approval and successful creation are not checker evidence. A content_match for an editorial derivative is not equivalence to the original, factual correctness, independent approval or compliance certification.
