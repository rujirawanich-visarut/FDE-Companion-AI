# Presets and reading layout

Analytical (default): white page, navy/slate headings/body, dark navy table headers and restrained teal links.
Editorial: white page, warm dark text/table palette and restrained burgundy links. Both are Lumei-owned presets, not official consulting/publishing brands.

Defaults: A4 portrait, 23 mm side margins, 22 mm top/bottom, 11 pt body, line spacing 1.3, semantic heading sizes 20/15/12.5/11.5 pt. First H1 uses native Title with outline level 0; title is black. Use whitespace rather than a decorative rule beneath it. No automatic new title, summary, cover page, footer or evidence badge.

Blank source lines remain anchored spacer blocks with a small fixed line height; paragraph spacing provides most separation. Headings keep with following meaningful content across intervening spacers. Short list items stay together, but entire lists/tables/long code blocks are not forced onto one page. Keep heading levels, source blocks and ordering unchanged. Inspect actual pages: XML keep properties alone do not prove pagination. Avoid stranded headings and unnecessary last pages containing only a couple of lines; do not force a page count, shrink readable body text or remove source to achieve it.

Tables are native, repeat header rows, preserve cell order and source alignment. Code keeps newlines and uses monospace for Latin with Thai fallback font slots. Long rows/code may split rather than disappear or shrink to unreadable size. Fonts are requests, not guarantees: Leelawadee UI is the default Thai-capable request; an actually available local/tenant alternative can be specified with --font. Verify real output before claiming fonts/glyphs or pagination are correct.

Never apply slide word caps, compulsory card layouts or white-space percentages to a full reading report. Do not turn uncertainty into a green “verified” chip. Colors/presets do not change source evidence status or imply accessibility certification.

“Make it beautiful” may change these presentation choices, not heading wording, caveats, numbers, links or ordering. If the content needs another page, use it; do not silently condense. Rendering a page is a separate host capability, not supplied by python-docx or this preset file.
