"""Render source-bound descriptive plots; never redraw numbers from prose."""
import argparse
import io
import json
from pathlib import Path
import sys
import warnings

from explore_data import EDAError, analyze, digest, encoded, publish, require, strict_json


def render(req, evidence, plot, output):
    report, columns, selected = analyze(req)
    require(report == evidence, 'Source, parameters or evidence changed; recompute before plotting', 'STALE_EVIDENCE')
    require(isinstance(plot, dict) and set(plot) <= {'kind', 'x', 'y', 'bins', 'title', 'group_index', 'font'}, 'Unknown plot fields')
    kind = plot.get('kind')
    require(kind in ('histogram', 'box', 'bar', 'scatter', 'line'), 'Unsupported plot kind')
    require(isinstance(plot.get('title', ''), str) and len(plot.get('title', '')) <= 200, 'Invalid title')
    require(isinstance(output, (str, Path)) and Path(output).suffix.lower() == '.png', 'Output must be png')
    output = Path(output).absolute()
    require(not output.exists() and not Path(str(output)+'.json').exists(), 'Output already exists', 'FILESYSTEM')
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
    except ImportError as exc:
        raise EDAError('DEPENDENCY_UNAVAILABLE', 'matplotlib unavailable; computed evidence is still usable') from exc
    matplotlib.rcParams['text.parse_math'] = False
    matplotlib.rcParams['text.usetex'] = False
    font = plot.get('font')
    if font is not None:
        require(isinstance(font, str), 'font must be an installed family name')
        require(font in {entry.name for entry in font_manager.fontManager.ttflist}, 'Requested font unavailable', 'FONT_UNAVAILABLE')
    def key(name, numeric=False):
        value = plot.get(name)
        require(isinstance(value, str) and value in columns, 'Unknown plot '+name)
        require(not numeric or columns[value]['type'] == 'number', 'Plot needs numeric '+name)
        return value
    def label(k):
        require(len(columns[k]['label']) <= 120, 'Column label too long for plot; retain mapping and choose a shorter display source', 'RENDER_LIMIT')
        return columns[k]['label'] + (' ['+columns[k]['unit']+']' if columns[k]['unit'] else '')
    n = 0
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter('always')
        with plt.rc_context({'font.family': font or 'DejaVu Sans'}):
            fig, ax = plt.subplots(figsize=(8, 4.8), layout='constrained')
            try:
                if kind in ('histogram', 'box'):
                    x = key('x', True)
                    values = [columns[x]['values'][i] for i in selected if columns[x]['values'][i] is not None]
                    n = len(values)
                    require(n > 0, 'No finite plot observations', 'UNDEFINED')
                    require(n <= report['limits']['plot_points'], 'Plot point budget exceeded; narrow scope explicitly', 'RESOURCE_LIMIT')
                    if kind == 'histogram':
                        bins = plot.get('bins', 20)
                        require(type(bins) is int and 1 <= bins <= 100, 'bins must be an integer from 1 to 100')
                        ax.hist(values, bins=bins, color='#147D92', edgecolor='white')
                        ax.set(xlabel=label(x), ylabel='Count')
                    else:
                        ax.boxplot(values, vert=False)
                        ax.set(xlabel=label(x), yticks=[])
                elif kind == 'bar':
                    x = key('x')
                    from collections import Counter
                    counts = Counter(columns[x]['values'][i] for i in selected if columns[x]['values'][i] is not None)
                    require(bool(counts), 'No nonmissing plot observations', 'UNDEFINED')
                    require(len(counts) <= min(30, report['limits']['categories']), 'Too many bar categories; filter explicitly', 'RESOURCE_LIMIT')
                    pairs = counts.most_common()
                    require(all(len(str(v)) <= 80 for v,_ in pairs), 'Category label too long for plot', 'RENDER_LIMIT')
                    ax.barh([str(v) for v,_ in pairs], [c for _,c in pairs], color='#147D92')
                    ax.invert_yaxis()
                    ax.set(xlabel='Count', ylabel=label(x))
                    n = sum(counts.values())
                elif kind == 'scatter':
                    x, y = key('x', True), key('y', True)
                    pairs = [(columns[x]['values'][i], columns[y]['values'][i]) for i in selected
                             if columns[x]['values'][i] is not None and columns[y]['values'][i] is not None]
                    n = len(pairs)
                    require(0 < n <= report['limits']['plot_points'], 'No pairs or plot point budget exceeded', 'RESOURCE_LIMIT')
                    ax.scatter([a for a,_ in pairs], [b for _,b in pairs], s=16, alpha=.6, color='#147D92')
                    ax.set(xlabel=label(x), ylabel=label(y))
                else:
                    require('time' in report, 'Line plot requires declared time analysis')
                    y = key('y', True)
                    groups = report['time']['groups']
                    require('group_index' in plot or len(groups) == 1, 'Select time group explicitly')
                    index = plot.get('group_index', 0)
                    require(type(index) is int and 0 <= index < len(groups), 'Unknown time group')
                    group = groups[index]
                    require(y in group['series'], 'y must be a declared time value')
                    from datetime import datetime
                    times = [datetime.fromisoformat(t) for t in group['times']]
                    values = group['series'][y]['values']
                    # NaN is used only as a rendering gap, never serialized as evidence.
                    ax.plot(times, [float('nan') if v is None else v for v in values], color='#147D92')
                    ax.set(xlabel=label(report['time']['column']), ylabel=label(y))
                    fig.autofmt_xdate()
                    n = sum(v is not None for v in values)
                    require(n > 0, 'No finite time values', 'UNDEFINED')
                ax.set_title(plot.get('title', 'Descriptive data exploration'))
                ax.text(1, 1.01, 'n='+str(n), ha='right', transform=ax.transAxes, fontsize=9)
                stream = io.BytesIO()
                fig.savefig(stream, format='png', dpi=150)
                data = stream.getvalue()
            finally:
                plt.close(fig)
    notices = sorted({str(w.message) for w in captured})
    metadata = {'schema_version': '1.0.0', 'status': 'created', 'evidence_sha256': report['evidence_sha256'],
                'source': report['source'], 'request_sha256': report['request_sha256'], 'plot_spec': plot,
                'plot_spec_sha256': digest(plot), 'observations_plotted': n, 'warnings': notices,
                'image_sha256': __import__('hashlib').sha256(data).hexdigest(), 'visual_review': 'not_performed'}
    publish(output, data)
    # A sidecar publication failure leaves the image for inspection, without a success claim.
    publish(str(output)+'.json', encoded(metadata)+b'\n')
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('request', 'evidence', 'plot', 'output'):
        parser.add_argument(name)
    args = parser.parse_args()
    try:
        objects = [strict_json(Path(p).read_text(encoding='utf-8')) for p in (args.request,args.evidence,args.plot)]
        print(encoded(render(*objects, args.output)).decode('ascii'))
        return 0
    except (EDAError, OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({'status': 'not_created', 'error': {'code': getattr(exc, 'code', 'RENDER_ERROR'), 'message': str(exc)}}, ensure_ascii=True), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
