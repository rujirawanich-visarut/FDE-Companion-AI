"""Prepare a bounded Markdown subset without rewriting selected content."""
import argparse
import importlib.util
from pathlib import Path
import re
import sys

spec = importlib.util.spec_from_file_location('steward_contract', Path(__file__).with_name('document_contract.py'))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)


def inline(source, limitations):
    C.require(len(source) <= 20000, 'Inline paragraph/cell limit is 20000 characters')
    runs = []
    def add(value, bold=False, italic=False, code=False, href=None):
        if value:
            runs.append(dict(text=value, bold=bold, italic=italic, code=code, href=href))
    i, plain = 0, ''
    while i < len(source):
        if source[i] == '\\' and i + 1 < len(source) and source[i + 1] in r'\`*[]|':
            plain += source[i + 1]; i += 2; continue
        if source[i] == '[' and not source.startswith('[^', i):
            close = source.find('](', i + 1)
            if close != -1 and '[' not in source[i + 1:close] and ']' not in source[i + 1:close]:
                depth, j = 1, close + 2
                while j < len(source) and depth:
                    if source[j] == '\\' and j + 1 < len(source): j += 2; continue
                    if source[j] == '(': depth += 1
                    if source[j] == ')': depth -= 1
                    j += 1
                if depth == 0:
                    target = source[close + 2:j - 1].replace(r'\(', '(').replace(r'\)', ')')
                    if C.safe_url(target):
                        add(plain); plain = ''; add(source[i + 1:close], href=target); i = j; continue
                    limitations.append('Unsafe/unsupported link retained as literal text; not activated.')
                    plain += source[i:j]; i = j; continue
        token = next((mark for mark in ['***', '**', '`', '*'] if source.startswith(mark, i)), None)
        if token:
            end = source.find(token, i + len(token))
            if end > i + len(token):
                value = source[i + len(token):end]
                # Nested unsupported delimiters stay visible rather than vanish.
                if token == '`' or not any(c in value for c in '*`'):
                    add(plain); plain = ''
                    add(value, bold=token in ('**', '***'), italic=token in ('*', '***'), code=token == '`')
                    i = end + len(token); continue
        plain += source[i]; i += 1
    add(plain)
    return runs


def table_cells(line):
    value = line.rstrip('\n').strip()
    C.require(value.startswith('|') and value.endswith('|'), 'Pipe table needs outer pipes')
    cells, buffer, escaped, code = [], '', False, False
    for char in value[1:-1]:
        if escaped:
            buffer += '\\' + char; escaped = False; continue
        if char == '\\': escaped = True; continue
        if char == '`': code = not code
        if char == '|' and not code:
            cells.append(buffer.strip()); buffer = ''
        else: buffer += char
    if escaped: buffer += '\\'
    cells.append(buffer.strip())
    return cells


def prepare(raw, snapshot, selection, mode, asset_root=None):
    C.require(len(raw) <= C.SOURCE_LIMIT, 'Source exceeds 2 MiB')
    source = raw.decode('utf-8').replace('\r\n', '\n')
    C.text(source); C.text(selection, 2000)
    C.fields(mode, {'kind'}, {'original_sha256', 'requested_change'})
    C.require(mode['kind'] in ('faithful', 'editorial_derivative'), 'Unknown export mode')
    if mode['kind'] == 'faithful': C.require(set(mode) == {'kind'}, 'Faithful mode cannot include editorial changes')
    else:
        C.require(set(mode) == {'kind', 'original_sha256', 'requested_change'}, 'Derivative needs provenance and requested change')
        C.require(isinstance(mode['original_sha256'], str) and re.fullmatch('[a-f0-9]{64}', mode['original_sha256']), 'Invalid original hash')
        C.text(mode['requested_change'], 2000)
    lines = source.splitlines(keepends=True)
    offsets, position = [], 0
    for line in lines: offsets.append(position); position += len(line)
    blocks, limitations, assets, coverage = [], [], [], []
    def block(kind, start, end, **data):
        C.require(len(blocks) < 1000, 'At most 1000 blocks')
        begin, finish = offsets[start], offsets[end] if end < len(lines) else len(source)
        item = dict(id='b' + str(len(blocks) + 1), type=kind, span=[begin, finish], **data)
        blocks.append(item); coverage.append(dict(span=[begin, finish], block_id=item['id']))
    i = 0
    while i < len(lines):
        line = lines[i].rstrip('\n')
        if not line.strip():
            block('spacer', i, i + 1); i += 1; continue
        fence = re.fullmatch(r'(`{3,})([^`]*)', line)
        if fence:
            j = i + 1
            while j < len(lines) and lines[j].rstrip('\n') != fence[1]: j += 1
            C.require(j < len(lines), 'Unclosed code fence')
            language = fence[2].strip()
            if language.lower() in ('mermaid', 'math', 'latex'):
                limitations.append('Diagram/math code is preserved verbatim; no diagram or equation rendering.')
            block('code', i, j + 1, text=''.join(lines[i + 1:j]), language=language)
            i = j + 1; continue
        heading = re.fullmatch(r'(#{1,4}) (.+)', line)
        if heading:
            block('heading', i, i + 1, level=len(heading[1]), runs=inline(heading[2], limitations)); i += 1; continue
        image = re.fullmatch(r'!\[([^\]]*)\]\(([^()]+)\)', line)
        if image:
            entry = C.asset(asset_root, image[2]); entry['id'] = 'a' + str(len(assets) + 1)
            assets.append(entry)
            C.require(len(assets) <= 10 and sum(a['bytes'] for a in assets) <= 20 * 1024 * 1024, 'Image count/size limit')
            block('image', i, i + 1, asset_id=entry['id'], alt=image[1]); i += 1; continue
        if line.startswith('|') and i + 1 < len(lines) and lines[i + 1].startswith('|'):
            separators = table_cells(lines[i + 1])
            if all(re.fullmatch(':?-{3,}:?', cell) for cell in separators):
                rows = [table_cells(lines[i])]; j = i + 2
                while j < len(lines) and lines[j].startswith('|'):
                    rows.append(table_cells(lines[j])); j += 1
                cols = len(separators)
                C.require(1 <= cols <= 20 and len(rows) <= 100 and all(len(row) == cols for row in rows), 'Malformed/oversized table')
                aligns = ['center' if c.startswith(':') and c.endswith(':') else 'right' if c.endswith(':') else 'left' for c in separators]
                block('table', i, j, rows=[[inline(c, limitations) for c in row] for row in rows], align=aligns)
                i = j; continue
        listing = re.fullmatch(r'( *)([-*]|[0-9]+\.) (.+)', line)
        if listing:
            C.require(len(listing[1]) % 2 == 0 and len(listing[1]) <= 6, 'Lists use 0/2/4/6 spaces; at most four levels')
            ordered = listing[2].endswith('.')
            number = int(listing[2][:-1]) if ordered else None
            C.require(not ordered or 0 <= number <= 999999, 'List number out of range')
            block('list_item', i, i + 1, level=len(listing[1]) // 2, ordered=ordered,
                  number=number, runs=inline(listing[3], limitations)); i += 1; continue
        if line.startswith('> '):
            j = i + 1
            while j < len(lines) and lines[j].startswith('> '): j += 1
            value = '\n'.join(item.rstrip('\n')[2:] for item in lines[i:j])
            block('quote', i, j, runs=inline(value, limitations)); i = j; continue
        if line.startswith(('<', '$', '[^', '---', '~~~', '#', '    ', '\t')):
            limitations.append('Unsupported syntax/footnote definition retained literally, not structurally interpreted.')
            block('literal', i, i + 1, text=line); i += 1; continue
        # Each source line remains a paragraph; no implicit joining or trimming.
        block('paragraph', i, i + 1, runs=inline(line, limitations)); i += 1
    references = sorted(set(re.findall(r'\[cite:[^\]\n]+\]|\[\^[^\]\n]+\]', source)))
    if references: limitations.append('Visible citation/footnote markers preserved; unresolved targets remain unresolved.')
    model = dict(schema_version='1.0.0', source=dict(snapshot=snapshot, sha256=C.sha(raw),
                 normalized_sha256=C.sha(source.encode('utf-8')), normalization='CRLF_to_LF_only', selection=selection),
                 mode=mode, blocks=blocks, references=[dict(marker=r, status='unresolved') for r in references],
                 assets=assets, coverage=coverage, limitations=list(dict.fromkeys(limitations)))
    C.require(len(C.json_bytes(model)) <= C.MODEL_LIMIT, 'Content model exceeds 8 MiB')
    return model


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path); parser.add_argument('output', type=Path)
    parser.add_argument('--selection', default='Explicitly supplied source file')
    parser.add_argument('--asset-root', type=Path)
    parser.add_argument('--original-source', type=Path)
    parser.add_argument('--requested-change')
    args = parser.parse_args(argv)
    try:
        raw = C.bounded_read(args.source, C.SOURCE_LIMIT)
        mode = {'kind': 'faithful'}
        if args.original_source or args.requested_change:
            C.require(args.original_source is not None and args.requested_change, 'Derivative needs original source and requested change')
            mode = dict(kind='editorial_derivative', original_sha256=C.sha(C.bounded_read(args.original_source, C.SOURCE_LIMIT)), requested_change=args.requested_change)
        snapshot = args.output.with_suffix('.source.md')
        C.require(not args.output.exists() and not snapshot.exists(), 'Output/snapshot already exists')
        model = prepare(raw, snapshot.name, args.selection, mode, args.asset_root)
        C.publish(snapshot, raw); C.publish(args.output, C.json_bytes(model))
        print(__import__('json').dumps({'status': 'prepared', 'blocks': len(model['blocks']), 'limitations': model['limitations']}, ensure_ascii=True))
        return 0
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        print(__import__('json').dumps({'status': 'invalid_or_unsupported_input', 'error': str(exc)}, ensure_ascii=True), file=sys.stderr); return 2


if __name__ == '__main__': sys.exit(main())
