"""Create native editable DOCX; this does not render page images."""
import argparse
import importlib.util
import io
import json
from pathlib import Path
import sys

spec = importlib.util.spec_from_file_location('steward_contract', Path(__file__).with_name('document_contract.py'))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)


def create(model, model_path, preset='analytical', font=None, asset_root=None):
    C.validate_model(model, model_path, asset_root)
    C.require(preset in ('analytical', 'editorial'), 'Unknown preset')
    # Import only after input validation. No installation/network fallback.
    try:
        from docx import Document
        from docx.shared import Mm, Pt, RGBColor
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        from docx.image.exceptions import InvalidImageStreamError, UnexpectedEndOfFileError, UnrecognizedImageError
    except ImportError as exc:
        raise ValueError('Creation capability unavailable: python-docx required; no packages installed') from exc
    tokens = C.load(Path(__file__).resolve().parents[1] / 'assets/design-tokens.json')[preset]
    family = font or tokens['font']; C.text(family, 100)
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = Mm(23)
    sec.top_margin = sec.bottom_margin = Mm(22)
    def element(parent, tag, **attrs):
        node = OxmlElement('w:' + tag)
        for key, value in attrs.items(): node.set(qn('w:' + key), str(value))
        parent.append(node); return node
    def font_slots(rpr, name):
        fonts = rpr.find(qn('w:rFonts'))
        if fonts is None: fonts = element(rpr, 'rFonts')
        for key in list(fonts.attrib):
            if key.lower().endswith('theme'): del fonts.attrib[key]
        for key in ('ascii', 'hAnsi', 'eastAsia', 'cs'): fonts.set(qn('w:' + key), name)
    normal = doc.styles['Normal']
    normal.font.name = family; normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string(tokens['ink'])
    font_slots(normal.element.get_or_add_rPr(), family)
    normal.paragraph_format.line_spacing = 1.3
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.widow_control = True
    from docx.enum.style import WD_STYLE_TYPE
    for name in ['StewardCodeBlock', 'StewardLiteral', 'StewardQuote', 'StewardList', 'StewardSpacer']:
        style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style.base_style = normal
    doc.styles.add_style('StewardInlineCode', WD_STYLE_TYPE.CHARACTER)
    for level, size in [(1, 20), (2, 15), (3, 12.5), (4, 11.5)]:
        style = doc.styles['Heading ' + str(level)]
        style.font.name = family; font_slots(style.element.get_or_add_rPr(), family)
        style.font.size = Pt(size); style.font.bold = True
        rpr = style.element.get_or_add_rPr()
        for old_size in list(rpr.findall(qn('w:szCs'))): rpr.remove(old_size)
        element(rpr, 'szCs', val=int(size * 2))
        for old_bold in list(rpr.findall(qn('w:bCs'))): rpr.remove(old_bold)
        element(rpr, 'bCs', val=1)
        style.font.color.rgb = RGBColor.from_string(tokens['ink'])
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.keep_together = True
        style.paragraph_format.space_before = Pt(12 if level > 1 else 0)
        style.paragraph_format.space_after = Pt(6)
    title = doc.styles['Title']; title.font.name = family; title.font.size = Pt(20)
    title.font.bold = True; title.font.color.rgb = RGBColor(0, 0, 0)
    for border in list(title.element.get_or_add_pPr().findall(qn('w:pBdr'))): title.element.pPr.remove(border)
    for spacing in list(title.element.get_or_add_rPr().findall(qn('w:spacing'))): title.element.rPr.remove(spacing)
    for size in list(title.element.rPr.findall(qn('w:szCs'))): title.element.rPr.remove(size)
    element(title.element.rPr, 'szCs', val=40)
    for old_bold in list(title.element.rPr.findall(qn('w:bCs'))): title.element.rPr.remove(old_bold)
    element(title.element.rPr, 'bCs', val=1)
    font_slots(title.element.get_or_add_rPr(), family)
    title.paragraph_format.keep_with_next = True; title.paragraph_format.space_after = Pt(12)
    element(title.element.get_or_add_pPr(), 'outlineLvl', val=0)
    # Source blank lines remain anchored blocks, not extra body-sized lines.
    spacer = doc.styles['StewardSpacer']
    spacer.font.size = Pt(1)
    element(spacer.element.get_or_add_rPr(), 'szCs', val=2)
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(0)
    spacer.paragraph_format.line_spacing = Pt(1)
    spacer.paragraph_format.widow_control = False
    for name in ['StewardCodeBlock', 'StewardLiteral']:
        doc.styles[name].font.size = Pt(9)
        doc.styles[name].paragraph_format.line_spacing = 1.12
    code_style = doc.styles['StewardCodeBlock']
    code_style.font.name = 'Consolas'
    font_slots(code_style.element.get_or_add_rPr(), 'Consolas')
    code_style.element.rPr.rFonts.set(qn('w:cs'), family)
    code_style.element.rPr.rFonts.set(qn('w:eastAsia'), family)
    def put_runs(p, runs):
        for item in runs:
            run = p.add_run(item['text'])
            run.bold = True if item['bold'] else None
            run.italic = True if item['italic'] else None
            font_slots(run._r.get_or_add_rPr(), 'Consolas' if item['code'] else family)
            if item['code']: run.style = doc.styles['StewardInlineCode']
            if item['href']:
                link = OxmlElement('w:hyperlink')
                link.set(qn('r:id'), doc.part.relate_to(item['href'], RT.HYPERLINK, is_external=True))
                run.font.color.rgb = RGBColor.from_string(tokens['accent']); run.underline = True
                link.append(run._r); p._p.append(link)
    def number(p, block):
        numbering = doc.part.numbering_part.element
        abstract_id = max([int(n.get(qn('w:abstractNumId'))) for n in numbering.findall(qn('w:abstractNum'))] + [-1]) + 1
        abstract = OxmlElement('w:abstractNum'); abstract.set(qn('w:abstractNumId'), str(abstract_id))
        # CT_Numbering requires ALL abstractNum declarations before num nodes.
        # Word may silently repair/reinterpret an out-of-order tree.
        first_num = numbering.find(qn('w:num'))
        if first_num is None: numbering.append(abstract)
        else: first_num.addprevious(abstract)
        existing_nsid = {node.get(qn('w:val')) for node in numbering.findall('.//' + qn('w:nsid'))}
        nsid = 0x5A000000 + abstract_id
        while format(nsid, '08X') in existing_nsid: nsid += 1
        element(abstract, 'nsid', val=format(nsid, '08X'))
        element(abstract, 'multiLevelType', val='multilevel')
        for level in range(4):
            lvl = element(abstract, 'lvl', ilvl=level)
            element(lvl, 'start', val=1)
            element(lvl, 'numFmt', val='decimal' if block['ordered'] else 'bullet')
            element(lvl, 'lvlText', val='%' + str(level + 1) + '.' if block['ordered'] else '•')
            pp = element(lvl, 'pPr'); element(pp, 'ind', left=360 * (level + 1), hanging=240)
        num_id = max([int(n.get(qn('w:numId'))) for n in numbering.findall(qn('w:num'))] + [0]) + 1
        num = element(numbering, 'num', numId=num_id)
        element(num, 'abstractNumId', val=abstract_id)
        override = element(num, 'lvlOverride', ilvl=block['level'])
        element(override, 'startOverride', val=block['number'] if block['ordered'] else 1)
        props = element(p._p.get_or_add_pPr(), 'numPr')
        element(props, 'ilvl', val=block['level']); element(props, 'numId', val=num_id)
    assets = {a['id']: a for a in model['assets']}
    # A heading's keepNext otherwise attaches only to the next empty spacer.
    # Continue that chain across blank source lines, stopping at real content.
    heading_gap = False
    for index, block in enumerate(model['blocks']):
        kind = block['type']
        bridge_heading = kind == 'spacer' and heading_gap
        if kind != 'spacer': heading_gap = kind == 'heading'
        if kind == 'table':
            table = doc.add_table(rows=len(block['rows']), cols=len(block['align']))
            table.autofit = False
            for row_index, row in enumerate(block['rows']):
                if row_index == 0: element(table.rows[row_index]._tr.get_or_add_trPr(), 'tblHeader')
                for column, runs in enumerate(row):
                    cell = table.cell(row_index, column); cell.width = Mm(164 / len(block['align']))
                    p = cell.paragraphs[0]; put_runs(p, runs)
                    from docx.enum.text import WD_ALIGN_PARAGRAPH
                    p.alignment = {'left': WD_ALIGN_PARAGRAPH.LEFT, 'right': WD_ALIGN_PARAGRAPH.RIGHT, 'center': WD_ALIGN_PARAGRAPH.CENTER}[block['align'][column]]
                    p.paragraph_format.space_after = Pt(4); p.paragraph_format.space_before = Pt(4)
                    if row_index == 0:
                        element(cell._tc.get_or_add_tcPr(), 'shd', fill=tokens['table_header'])
                        for run in p.runs: run.font.color.rgb = RGBColor(255, 255, 255)
                    elif row_index % 2: element(cell._tc.get_or_add_tcPr(), 'shd', fill=tokens['shade'])
            node = table._tbl
        else:
            style = {'code': 'StewardCodeBlock', 'literal': 'StewardLiteral', 'quote': 'StewardQuote', 'list_item': 'StewardList', 'spacer': 'StewardSpacer'}.get(kind, 'Normal')
            if kind == 'heading': style = 'Title' if index == 0 and block['level'] == 1 else 'Heading ' + str(block['level'])
            p = doc.add_paragraph(style=style)
            if bridge_heading:
                p.paragraph_format.keep_with_next = True
            if kind == 'list_item' and sum(len(run['text']) for run in block['runs']) <= 320:
                p.paragraph_format.keep_together = True
            if kind in ('code', 'literal'): p.add_run(block['text'])
            elif kind == 'image':
                entry = assets[block['asset_id']]
                try:
                    shape = p.add_run().add_picture(str(C.local_asset(asset_root, entry['path'])), width=Mm(145))
                except (InvalidImageStreamError, UnexpectedEndOfFileError, UnrecognizedImageError) as exc:
                    raise ValueError('Supplied image is not a valid supported image stream') from exc
                shape._inline.docPr.set('descr', block['alt'])
            elif 'runs' in block: put_runs(p, block['runs'])
            if kind == 'list_item': number(p, block)
            if kind in ('code', 'quote'):
                element(p._p.get_or_add_pPr(), 'shd', fill=tokens['shade'])
            node = p._p
        # Native editable content controls provide stable anchors, not evidence.
        control = OxmlElement('w:sdt'); props = element(control, 'sdtPr')
        element(props, 'tag', val='steward:' + block['id'])
        element(props, 'id', val=index + 1)
        content = element(control, 'sdtContent')
        node.addprevious(control); content.append(node)
    doc.core_properties.author = 'Polymath Document Steward'
    doc.core_properties.title = ''
    buffer = io.BytesIO(); doc.save(buffer)
    raw = buffer.getvalue(); C.require(len(raw) <= 30 * 1024 * 1024, 'DOCX size limit')
    return raw, dict(preset=preset, requested_font=family, font_availability='not_verified_by_renderer',
                     content_model_sha256=C.fingerprint(model), visual_status='not_run')


def main(argv=None):
    if (sys.argv[1:] if argv is None else argv) == ['--preflight']:
        try:
            import docx
            available, version = True, docx.__version__
        except ImportError:
            available, version = False, None
        print(json.dumps(dict(status='capability_report', python_docx_available=available,
            python_docx_version=version, page_renderer='not_probed; requires actual host capability',
            font_availability='not_verified', packages_installed=False), ensure_ascii=True))
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('content', type=Path); parser.add_argument('output', type=Path)
    parser.add_argument('--preset', choices=['analytical', 'editorial'], default='analytical')
    parser.add_argument('--font'); parser.add_argument('--asset-root', type=Path)
    args = parser.parse_args(argv)
    try:
        C.require(args.output.suffix.lower() == '.docx', 'Output must be .docx')
        raw, report = create(C.load(args.content), args.content, args.preset, args.font, args.asset_root)
        C.publish(args.output, raw)
        print(json.dumps(dict(status='created_not_yet_fidelity_checked', docx_sha256=C.sha(raw), **report), ensure_ascii=True)); return 0
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        print(json.dumps({'status': 'invalid_or_unsupported_input', 'error': str(exc)}, ensure_ascii=True), file=sys.stderr); return 2


if __name__ == '__main__': sys.exit(main())
