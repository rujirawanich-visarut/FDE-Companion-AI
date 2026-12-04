# Document content 1.0.0

Source UTF-8 bytes are frozen in a sibling *.source.md snapshot; hash is raw SHA256. Only CRLF→LF for parsing, recorded separately. Selected scope is supplied text, not authenticated chat capture. A renderer/checker re-parses the snapshot and compares the complete canonical content model, so arbitrary hand-edited payloads cannot claim source fidelity merely by copying its hash. Golden tests independently check parser coverage; re-parsing alone is not a semantic proof.

Root fields, all required: schema_version=1.0.0, source, mode, blocks, references, assets, coverage, limitations. Unknown fields reject by reconstruction. Source: snapshot sibling filename, sha256, normalized_sha256, normalization=CRLF_to_LF_only, selection. Mode: {kind: faithful}, or {kind: editorial_derivative, original_sha256, requested_change}. Derivative provenance is supplied intent, not authenticated authority or proof of equivalent meaning.

Blocks have id, type, span=[start,end] in normalized text. Sequential spans account for source syntax/whitespace as well as content. Types: heading(level,runs), paragraph(runs), list_item(level,ordered,number,runs), table(rows of cell runs,align), quote(runs), code(text,language), literal(text), image(asset_id,alt), spacer. Runs: text,bold,italic,code,href (null or supported explicit URL). Generated Word block anchors are handles, not proof their content matches.

References preserve visible [cite: ...] and [^...] markers as unresolved records. No automatic link invention or citation deletion. Footnote definitions are literal text; no native footnote machinery. Image assets: id,path,sha256,media_type,bytes; files must be supplied within an explicit owned asset root, without redirects/traversal, and PNG/JPEG bytes. Image alt text is preserved as alt text, not silently reinterpreted as a visible caption. A supplied visible caption should remain a separate source paragraph.

## Supported subset

- H1–H4 with `# ` through `#### `, plain paragraphs (each source line remains one paragraph), bold/italic/bold-italic and single-backtick code spans; unsupported delimiter combinations remain visible rather than being stripped.
- Explicit `[label](URL)` links with nonnested labels and balanced/escaped target parentheses. https/http need a netloc, mailto a path; no control/space characters. Unsafe/unsupported targets remain visible literal text, with a limitation, not an active link. No remote retrieval.
- Lists: 0/2/4/6 spaces indentation, `- ` or `* ` or a decimal integer followed by `. `. Preserve ordered values 0..999999, including nonconsecutive labels, using explicit native numbering. No inferred list-parent meaning from indentation alone.
- Tables: outer pipes at column 0, separator cells of ≥3 dashes with optional colons. Escaped pipes and pipes in supported backtick spans remain within cells. Fixed row widths required; alignment from separators. No merged cells.
- Quotes: consecutive `> ` lines, including named callout labels; all label/text remains visible.
- Code: column-0 fences of at least three backticks, matching exact closing fence. Internal characters/newlines remain exact. Unclosed fences reject. Mermaid/math/LaTeX code remains code, not a rendered diagram/equation.
- Unsupported raw HTML, footnote definitions, math, YAML-style separators and indented/tilded syntax remain visible literal content or receive narrow rejection. This is not full CommonMark/GFM/LaTeX/HTML support. No silent wrapper or citation cleanup.

Bounds: source ≤2 MiB, model ≤8 MiB, 1000 blocks, inline paragraph/cell ≤20,000 characters, 4 list levels, table ≤100 rows ×20 columns, 10 images ≤10 MiB each and ≤20 MiB combined. Images are fingerprinted from actual supplied bytes; corrupt streams reject creation. XML-incompatible controls/Unicode reject. Numeric booleans cannot stand in for typed numeric metadata. Duplicate JSON keys/non-finite constants/overflow reject.

The style preset is passed separately and does not authorize content edits. Source snapshots, supplied labels, selection descriptions and hashes establish local binding, not factual truth, identity or approval.
