"""Independently inspect saved Word XML; supplied-content fidelity only."""
import argparse
import importlib.util
import json
from pathlib import Path, PurePosixPath
import posixpath
import sys
import xml.etree.ElementTree as ET
import zipfile

spec = importlib.util.spec_from_file_location('steward_contract', Path(__file__).with_name('document_contract.py'))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'}
W = '{' + NS['w'] + '}'
R = '{' + NS['r'] + '}'


class Unsupported(ValueError):
    pass


def supported(condition, message):
    if not condition: raise Unsupported(message)


def xml(raw):
    supported(len(raw) <= 12 * 1024 * 1024, 'XML part limit')
    supported(b'<!DOCTYPE' not in raw.upper() and b'<!ENTITY' not in raw.upper(), 'DTD/entities unsupported')
    root = ET.fromstring(raw)
    stack = [(root, 1)]
    while stack:
        node, depth = stack.pop()
        supported(depth <= 64, 'XML nesting limit')
        stack.extend((child, depth + 1) for child in node)
    return root


def val(node, path, default=None):
    found = node.find(path, NS)
    return found.get(W + 'val', default) if found is not None else default


def flag(node, name):
    value = val(node, 'w:rPr/w:' + name)
    found = node.find('w:rPr/w:' + name, NS)
    return found is not None and value not in ('0', 'false', 'off')


def coalesce(runs):
    result = []
    for run in runs:
        if not run['text']: continue
        props = {key: value for key, value in run.items() if key != 'text'}
        if result and {key: value for key, value in result[-1].items() if key != 'text'} == props:
            result[-1]['text'] += run['text']
        else: result.append(dict(run))
    return result


def extract(path):
    C.require(path.stat().st_size <= 30 * 1024 * 1024, 'DOCX ZIP byte limit')
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        supported(len(entries) <= 2000 and sum(e.file_size for e in entries) <= 100 * 1024 * 1024, 'Expanded package limit')
        names = {e.filename for e in entries}
        supported(len(names) == len(entries), 'Duplicate package paths')
        parts, roots = {}, {}
        for entry in entries:
            name = PurePosixPath(entry.filename)
            supported(not name.is_absolute() and '..' not in name.parts and '\\' not in entry.filename and ':' not in entry.filename,
                      'Unsafe ZIP path')
            supported(entry.file_size <= 30 * 1024 * 1024 and not entry.flag_bits & 1, 'Unsupported ZIP part')
            supported(not any(token in entry.filename.lower() for token in ('vbaproject', 'activex', 'embeddings/')), 'Active content unsupported')
            raw = archive.read(entry)
            parts[entry.filename] = raw
            if entry.filename.endswith(('.xml', '.rels')): roots[entry.filename] = xml(raw)
        supported('word/document.xml' in roots and 'word/numbering.xml' in roots, 'Missing required Word parts')
        for name, root in roots.items():
            if name.startswith(('word/header', 'word/footer')):
                supported(not root.findall('.//w:t', NS), 'Unexpected header/footer source content')
            if name.endswith('.rels'):
                ids = []
                for relation in root:
                    ids.append(relation.get('Id'))
                    if relation.get('TargetMode') == 'External':
                        supported(relation.get('Type', '').endswith('/hyperlink') and C.safe_url(relation.get('Target')), 'Unsupported external relationship')
                supported(len(set(ids)) == len(ids), 'Duplicate relationship ID')
        relationships = {node.get('Id'): node for node in roots.get('word/_rels/document.xml.rels', [])}
        numbering = roots['word/numbering.xml']
        seen_num = False
        for item in numbering:
            if item.tag == W + 'num': seen_num = True
            if item.tag == W + 'abstractNum': supported(not seen_num, 'Invalid numbering declaration order; Word may repair it')
        abstracts = {node.get(W + 'abstractNumId'): node for node in numbering.findall('w:abstractNum', NS)}
        nums = {node.get(W + 'numId'): node for node in numbering.findall('w:num', NS)}
        states = {}
        used_nsid = {}
        styles = {n.get(W + 'styleId'): n for n in roots.get('word/styles.xml', []) if n.tag == W + 'style'}
        def outline(p, style):
            result = val(p, 'w:pPr/w:outlineLvl')
            seen = set()
            while result is None and style in styles:
                supported(style not in seen, 'Cyclic style inheritance'); seen.add(style)
                node = styles[style]; result = val(node, 'w:pPr/w:outlineLvl')
                style = val(node, 'w:basedOn')
            supported(result is not None, 'Heading lacks actual outline level')
            return int(result) + 1
        def relation(identifier, image=False):
            link = relationships.get(identifier)
            supported(link is not None, 'Missing relationship')
            target = link.get('Target', '')
            if image:
                supported(link.get('Type', '').endswith('/image') and link.get('TargetMode') != 'External', 'Expected internal image')
                resolved = posixpath.normpath(posixpath.join('word', target))
                supported(resolved.startswith('word/media/') and resolved in parts, 'Invalid image target')
                return C.sha(parts[resolved])
            supported(link.get('Type', '').endswith('/hyperlink') and link.get('TargetMode') == 'External' and C.safe_url(target), 'Invalid hyperlink')
            return target
        def runs(paragraph):
            result, images = [], []
            def run(node, href=None):
                supported(not flag(node, 'vanish'), 'Hidden text cannot certify visible fidelity')
                supported(not flag(node, 'webHidden'), 'Hidden text cannot certify visible fidelity')
                value = ''
                for child in node:
                    if child.tag == W + 'rPr': continue
                    if child.tag == W + 't': value += child.text or ''
                    elif child.tag == W + 'tab': value += '\t'
                    elif child.tag == W + 'br':
                        supported(child.get(W + 'type') in (None, 'textWrapping'), 'Unsupported body break')
                        value += '\n'
                    elif child.tag == W + 'drawing':
                        blips = child.findall('.//a:blip', NS); props = child.findall('.//wp:docPr', NS)
                        supported(len(blips) == 1 and len(props) == 1 and blips[0].get(R + 'embed'), 'Unsupported drawing')
                        supported(not child.findall('.//w:t', NS), 'Unexpected text-bearing drawing')
                        images.append({'sha256': relation(blips[0].get(R + 'embed'), True), 'alt': props[0].get('descr', '')})
                    else: raise Unsupported('Unsupported text/run construct: ' + child.tag)
                if value:
                    result.append(dict(text=value, bold=flag(node, 'b'), italic=flag(node, 'i'),
                                       code=val(node, 'w:rPr/w:rStyle') == 'StewardInlineCode', href=href))
            for child in paragraph:
                if child.tag == W + 'pPr':
                    supported(not child.findall('.//w:t', NS), 'Text in paragraph properties'); continue
                if child.tag == W + 'r': run(child)
                elif child.tag == W + 'hyperlink':
                    target = relation(child.get(R + 'id'))
                    for item in child:
                        supported(item.tag == W + 'r', 'Unsupported hyperlink child'); run(item, target)
                else: raise Unsupported('Unsupported paragraph construct: ' + child.tag)
            return coalesce(result), images
        def paragraph(p):
            values, images = runs(p)
            style = val(p, 'w:pPr/w:pStyle', 'Normal')
            if images:
                supported(len(images) == 1 and not values, 'Mixed drawing/text paragraph unsupported')
                return dict(type='image', **images[0])
            if style == 'Title' or style.startswith('Heading'):
                level = outline(p, style)
                return dict(type='heading', level=level, runs=values)
            if style == 'StewardList':
                num_id = val(p, 'w:pPr/w:numPr/w:numId'); level = int(val(p, 'w:pPr/w:numPr/w:ilvl', '-1'))
                num = nums.get(num_id); supported(num is not None and 0 <= level <= 3, 'Invalid numbering')
                abstract = abstracts.get(val(num, 'w:abstractNumId')); supported(abstract is not None, 'Missing abstract numbering')
                nsid = val(abstract, 'w:nsid')
                supported(nsid is not None and len(nsid) == 8, 'Numbering lacks explicit list identity')
                abstract_id = abstract.get(W + 'abstractNumId')
                supported(nsid not in used_nsid or used_nsid[nsid] == abstract_id, 'Ambiguous duplicate list identity')
                used_nsid[nsid] = abstract_id
                lvl = abstract.find("w:lvl[@w:ilvl='" + str(level) + "']", NS); supported(lvl is not None, 'Missing numbering level')
                fmt, pattern = val(lvl, 'w:numFmt'), val(lvl, 'w:lvlText')
                supported(fmt in ('decimal', 'bullet'), 'Unsupported numbering format')
                override = num.find("w:lvlOverride[@w:ilvl='" + str(level) + "']/w:startOverride", NS)
                start = int(override.get(W + 'val')) if override is not None else int(val(lvl, 'w:start', '1'))
                current = states.get((num_id, level), start); states[(num_id, level)] = current + 1
                label = pattern.replace('%' + str(level + 1), str(current))
                return dict(type='list_item', level=level, ordered=fmt == 'decimal',
                            number=current if fmt == 'decimal' else None, label=label, runs=values)
            if style in ('StewardCodeBlock', 'StewardLiteral'):
                supported(not any(x['href'] for x in values), 'Unexpected link in literal/code')
                return dict(type='code' if style == 'StewardCodeBlock' else 'literal', text=''.join(x['text'] for x in values))
            if style == 'StewardSpacer':
                supported(not values, 'Spacer contains unexpected text'); return {'type': 'spacer'}
            supported(style in ('Normal', 'StewardQuote'), 'Unrecognized paragraph style')
            return dict(type='quote' if style == 'StewardQuote' else 'paragraph', runs=values)
        body = roots['word/document.xml'].find('w:body', NS)
        supported(body is not None, 'Missing body')
        results = []
        for control in body:
            if control.tag == W + 'sectPr':
                supported(not control.findall('.//w:t', NS), 'Text in section properties'); continue
            supported(control.tag == W + 'sdt', 'Unanchored/unhandled body content')
            tag = control.find('w:sdtPr/w:tag', NS)
            content = control.find('w:sdtContent', NS)
            supported(tag is not None and content is not None and len(content) == 1, 'Unsupported content control')
            supported(len(control) == 2 and control.find('w:sdtPr', NS) is not None, 'Unhandled content-control properties')
            node = content[0]
            if node.tag == W + 'p': result = paragraph(node)
            elif node.tag == W + 'tbl':
                rows = []
                for row in node:
                    if row.tag in (W + 'tblPr', W + 'tblGrid'): continue
                    supported(row.tag == W + 'tr', 'Unsupported table child')
                    cells = []
                    for cell in row:
                        if cell.tag == W + 'trPr': continue
                        supported(cell.tag == W + 'tc', 'Unsupported row child')
                        supported(cell.find('w:tcPr/w:gridSpan', NS) is None and cell.find('w:tcPr/w:vMerge', NS) is None, 'Merged cells unsupported')
                        children = [item for item in cell if item.tag != W + 'tcPr']
                        supported(len(children) == 1 and children[0].tag == W + 'p', 'Nested/extra cell content requires an explicit checker')
                        values, images = runs(children[0]); supported(not images, 'Image in table cell unsupported')
                        cells.append(values)
                    rows.append(cells)
                result = dict(type='table', rows=rows)
            else: raise Unsupported('Unhandled anchored content')
            result['id'] = tag.get(W + 'val', '').removeprefix('steward:')
            results.append(result)
        return results, C.sha(parts.get('word/styles.xml', b''))


def check(model, model_path, docx, asset_root=None):
    C.validate_model(model, model_path, asset_root)
    raw = C.bounded_read(docx, 30 * 1024 * 1024)
    report = dict(content_status='unsupported_check', source_sha256=model['source']['sha256'],
                  content_model_sha256=C.fingerprint(model), docx_sha256=C.sha(raw),
                  visual_status='not_run', differences=[], limitations=model['limitations'] + [
                  'Checks supplied-content representation only, not factual truth, approval, or page layout.'])
    try:
        actual, style_hash = extract(Path(docx))
        report['styles_xml_sha256'] = style_hash
        expected = []
        asset_map = {a['id']: a for a in model['assets']}
        for block in model['blocks']:
            item = {key: value for key, value in block.items() if key not in ('span', 'language', 'align', 'asset_id', 'alt')}
            if 'runs' in item: item['runs'] = coalesce(item['runs'])
            if block['type'] == 'image': item.update(sha256=asset_map[block['asset_id']]['sha256'], alt=block['alt'])
            if block['type'] == 'list_item': item['label'] = str(block['number']) + '.' if block['ordered'] else '•'
            if block['type'] == 'table': item['rows'] = [[coalesce(cell) for cell in row] for row in block['rows']]
            expected.append(item)
        if len(expected) != len(actual): report['differences'].append({'kind': 'block_count', 'expected': len(expected), 'actual': len(actual)})
        for index, (left, right) in enumerate(zip(expected, actual)):
            if left != right: report['differences'].append({'index': index, 'block_id': left['id'], 'kind': 'content_or_structure_mismatch', 'expected': left, 'actual': right})
        report['content_status'] = 'content_mismatch' if report['differences'] else 'content_match'
        report['checked_blocks'] = len(actual)
    except (Unsupported, ET.ParseError, zipfile.BadZipFile, KeyError, TypeError, AttributeError, ValueError) as exc:
        report['limitations'].append('Incomplete extraction: ' + str(exc))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('content', type=Path); parser.add_argument('docx', type=Path)
    parser.add_argument('--asset-root', type=Path); parser.add_argument('--report', type=Path)
    args = parser.parse_args(argv)
    try:
        report = check(C.load(args.content), args.content, args.docx, args.asset_root)
        if args.report: C.publish(args.report, C.json_bytes(report))
        print(json.dumps(report, ensure_ascii=True, allow_nan=False))
        return 0 if report['content_status'] == 'content_match' else 3 if report['content_status'] == 'content_mismatch' else 2
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        print(json.dumps({'status': 'invalid_or_unsupported_input', 'error': str(exc)}, ensure_ascii=True), file=sys.stderr); return 2


if __name__ == '__main__': sys.exit(main())
