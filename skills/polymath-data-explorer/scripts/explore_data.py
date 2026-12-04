"""Scoped descriptive EDA. Python 3.11+, no network, installation or source writes."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
import hashlib
import importlib
import io
import json
import math
import os
from pathlib import Path
import re
import statistics as st
import sys
import tempfile

VERSION = '1.0.0'
DEFAULT_LIMITS = dict(bytes=20_000_000, rows=100_000, columns=100, pairs=200,
                      categories=50, groups=100, time_points=5000, plot_points=20000,
                      output_bytes=8_000_000)
NUMBER = re.compile(r'^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$')
NONFINITE = {'nan', '+nan', '-nan', 'inf', '+inf', '-inf', 'infinity', '+infinity', '-infinity'}


class EDAError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def require(ok, message, code='INVALID_INPUT'):
    if not ok:
        raise EDAError(code, message)


def strict_json(text):
    def pairs(items):
        out = {}
        for key, value in items:
            require(key not in out, 'Duplicate JSON key: ' + key)
            out[key] = value
        return out
    def reject(value):
        raise EDAError('INVALID_INPUT', 'Non-finite JSON literal: ' + value)
    return json.loads(text, object_pairs_hook=pairs, parse_constant=reject)


def encoded(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True,
                      separators=(',', ':')).encode('utf-8')


def digest(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def publish(path, data):
    """No-clobber publication in destination filesystem; preserve existing outputs."""
    path = Path(path).absolute()
    require(path.parent.is_dir() and not path.exists(), 'Output parent missing or output already exists', 'FILESYSTEM')
    fd, name = tempfile.mkstemp(prefix='.eda-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if os.name == 'nt':
            os.rename(name, path)
        else:
            os.link(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def probe():
    result = {}
    for name in ['pandas', 'numpy', 'openpyxl', 'matplotlib']:
        try:
            module = importlib.import_module(name)
            result[name] = {'available': True, 'version': str(getattr(module, '__version__', 'unknown'))}
        except (ImportError, OSError) as exc:
            result[name] = {'available': False, 'reason': str(exc)}
    return {'schema_version': VERSION, 'capabilities': result, 'csv_stdlib': True,
            'network_or_installation_attempted': False, 'limits': DEFAULT_LIMITS}


def request_checked(req):
    allowed = {'schema_version', 'operation', 'file', 'sheet', 'encoding', 'delimiter',
               'types', 'missing_tokens', 'filters', 'columns', 'pairs', 'group_by',
               'time', 'limits', 'units', 'specs'}
    require(isinstance(req, dict) and not set(req) - allowed, 'Unknown request fields')
    require(req.get('schema_version') == VERSION, 'Expected schema_version 1.0.0')
    require(req.get('operation') in ('profile', 'analyze'), 'Operation must be profile or analyze')
    require(isinstance(req.get('file'), str) and req['file'], 'file is required')
    limits = dict(DEFAULT_LIMITS)
    supplied = req.get('limits', {})
    require(isinstance(supplied, dict) and not set(supplied) - set(limits), 'Unknown limit')
    for key, value in supplied.items():
        require(type(value) is int and 0 < value <= limits[key], 'Limits may only lower positive engineering budgets')
        limits[key] = value
    for field in ['types', 'units', 'specs']:
        require(isinstance(req.get(field, {}), dict), field + ' must be an object')
    tokens = req.get('missing_tokens', [''])
    require(isinstance(tokens, list) and all(isinstance(x, str) for x in tokens), 'missing_tokens must be strings')
    return limits


def load_table(req, limits):
    path = Path(req['file'])
    require(path.is_file(), 'Input file is not accessible', 'INPUT_UNAVAILABLE')
    require(path.stat().st_size <= limits['bytes'], 'Input byte budget exceeded', 'RESOURCE_LIMIT')
    data = path.read_bytes()
    require(len(data) <= limits['bytes'], 'Input byte budget exceeded', 'RESOURCE_LIMIT')
    source = {'file_name': path.name, 'sha256': hashlib.sha256(data).hexdigest(), 'sheet': None}
    warnings = []
    suffix = path.suffix.lower()
    if suffix in ('.csv', '.tsv'):
        require('sheet' not in req, 'sheet applies only to xlsx')
        delim = req.get('delimiter', '\t' if suffix == '.tsv' else ',')
        require(isinstance(delim, str) and len(delim) == 1, 'delimiter must be one character')
        encoding = req.get('encoding', 'utf-8-sig')
        require(encoding in ('utf-8-sig', 'utf-8', 'cp874', 'cp1252'), 'Unsupported explicit encoding')
        try:
            reader = csv.reader(io.StringIO(data.decode(encoding), newline=''), delimiter=delim, strict=True)
            header = next(reader, None)
            require(header is not None and 0 < len(header) <= limits['columns'], 'Missing header or column budget exceeded')
            rows = []
            for row in reader:
                require(len(row) == len(header), 'Ragged row at record ' + str(len(rows) + 2), 'PARSE_ERROR')
                rows.append(row)
                require(len(rows) <= limits['rows'], 'Row budget exceeded', 'RESOURCE_LIMIT')
        except (UnicodeError, csv.Error) as exc:
            raise EDAError('PARSE_ERROR', str(exc)) from exc
        source.update(encoding=encoding, delimiter=delim)
    elif suffix == '.xlsx':
        # Guard expanded OOXML size before handing the archive to the reader.
        import zipfile
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                require(sum(x.file_size for x in archive.infolist()) <= limits['bytes'] * 4,
                        'Expanded workbook byte budget exceeded', 'RESOURCE_LIMIT')
        except zipfile.BadZipFile as exc:
            raise EDAError('UNSUPPORTED', 'Not a readable xlsx archive; encrypted or malformed workbook is unsupported') from exc
        try:
            import openpyxl
        except ImportError as exc:
            raise EDAError('DEPENDENCY_UNAVAILABLE', 'openpyxl is required for xlsx; CSV remains available') from exc
        book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True, keep_links=False)
        try:
            names = book.sheetnames
            require(bool(names), 'Workbook contains no sheets', 'PARSE_ERROR')
            sheet = req.get('sheet')
            require(sheet is not None or len(names) == 1, 'Select sheet explicitly: ' + ', '.join(names), 'SHEET_REQUIRED')
            sheet = sheet or names[0]
            require(isinstance(sheet, str) and sheet in names, 'Unknown sheet')
            page = book[sheet]
            require(page.max_column <= limits['columns'] and page.max_row <= limits['rows'] + 1,
                    'Workbook shape budget exceeded', 'RESOURCE_LIMIT')
            def cell(v):
                if v is None:
                    return ''
                return v.isoformat() if isinstance(v, datetime) else str(v)
            iterator = page.iter_rows(values_only=True)
            first = next(iterator, None)
            require(first is not None, 'Missing header', 'PARSE_ERROR')
            header = [cell(x) for x in first]
            rows = []
            for record in iterator:
                require(len(rows) < limits['rows'], 'Row budget exceeded', 'RESOURCE_LIMIT')
                rows.append([cell(x) for x in record])
            source['sheet'] = sheet
            warnings.append('xlsx values are cached values; formulas were not recalculated. Missing caches can appear missing; macros are not executed.')
        finally:
            book.close()
    else:
        raise EDAError('UNSUPPORTED', 'Supported input: CSV, TSV, xlsx with available reader; xls/encrypted inputs are unsupported')
    require(len(header) <= limits['columns'], 'Column budget exceeded', 'RESOURCE_LIMIT')
    return source, header, rows, warnings


def to_number(value):
    if value.lower() in NONFINITE:
        return None
    if not NUMBER.fullmatch(value):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def typed_columns(req, header, rows):
    columns = {}
    missing = set(req.get('missing_tokens', ['']))
    identifiers = []
    for index, label in enumerate(header):
        key = 'c' + str(index + 1)
        raw = [row[index] for row in rows]
        values = [None if x in missing else x for x in raw]
        present = [x for x in values if x is not None]
        leading_zero = any(re.match(r'^[+-]?0\d', x) for x in present)
        id_label = bool(re.search(r'(^id$|_id$|^id_|identifier|code|รหัส)', label, re.I))
        numeric = bool(present) and not leading_zero and not id_label and all(to_number(x) is not None or x.lower() in NONFINITE for x in present)
        kind = req.get('types', {}).get(key, 'number' if numeric else 'string')
        require(kind in ('number', 'string'), 'Column type must be number or string')
        bad = 0
        if kind == 'number':
            converted = []
            for value in values:
                number = None if value is None else to_number(value)
                if value is not None and number is None:
                    bad += 1
                converted.append(number)
            values = converted
        if id_label or leading_zero or (len(present) == len(set(present)) and present):
            identifiers.append(key)
        columns[key] = {'label': label, 'type': kind, 'values': values, 'invalid_or_nonfinite': bad,
                        'missing_count': len(raw) - len(present), 'unit': req.get('units', {}).get(key)}
    require(not set(req.get('types', {})) - set(columns), 'Unknown typed column')
    require(not set(req.get('units', {})) - set(columns), 'Unknown unit column')
    require(all(v is None or isinstance(v, str) for v in req.get('units', {}).values()), 'Units must be strings')
    return columns, identifiers


def select_rows(req, columns, n):
    filters = req.get('filters', [])
    require(isinstance(filters, list) and len(filters) <= 20, 'filters must be an array of at most 20 clauses')
    selected = list(range(n))
    for clause in filters:
        require(isinstance(clause, dict) and set(clause) == {'column', 'op', 'value'}, 'Filter requires column/op/value')
        key, op, target = clause['column'], clause['op'], clause['value']
        require(isinstance(key, str) and key in columns, 'Unknown filter column')
        require(op in ('eq', 'ne', 'lt', 'le', 'gt', 'ge', 'in', 'is_missing'), 'Unsupported filter operator')
        kind = columns[key]['type']
        def valid(v):
            return (type(v) in (int, float) and math.isfinite(v)) if kind == 'number' else isinstance(v, str)
        if op == 'is_missing':
            require(type(target) is bool, 'is_missing value must be boolean')
        elif op == 'in':
            require(isinstance(target, list) and len(target) <= 100 and all(valid(v) for v in target), 'Invalid in values')
        else:
            require(valid(target), 'Filter value does not match column type')
        def matches(value):
            if op == 'is_missing':
                return (value is None) == target
            if value is None:
                return False
            if op == 'in':
                return value in target
            if op == 'eq':
                return value == target
            if op == 'ne':
                return value != target
            if op == 'lt':
                return value < target
            if op == 'le':
                return value <= target
            if op == 'gt':
                return value > target
            return value >= target
        selected = [i for i in selected if matches(columns[key]['values'][i])]
    return selected


def quantile(values, q):
    if not values:
        return None
    x = sorted(values)
    position = (len(x) - 1) * q
    lo = math.floor(position)
    hi = math.ceil(position)
    return x[lo] * (hi - position) + x[hi] * (position - lo) if hi != lo else x[lo]


def numeric_summary(values):
    x = [v for v in values if v is not None]
    if not x:
        return {'status': 'undefined', 'reason': 'No finite numeric observations', 'count': 0,
                'mean': None, 'median': None, 'std_sample': None, 'min': None, 'max': None,
                'q25': None, 'q75': None}
    try:
        result = {'status': 'computed', 'count': len(x), 'mean': st.mean(x), 'median': st.median(x),
                  'std_sample': st.stdev(x) if len(x) > 1 else None, 'min': min(x), 'max': max(x),
                  'q25': quantile(x, .25), 'q75': quantile(x, .75)}
        require(all(v is None or not isinstance(v, float) or math.isfinite(v) for v in result.values()),
                'Summary overflow; rescale source or narrow scope', 'COMPUTATION_ERROR')
        return result
    except (OverflowError, ArithmeticError) as exc:
        raise EDAError('COMPUTATION_ERROR', 'Numeric overflow; no result was published') from exc


def ranks(values):
    sorted_indices = sorted(range(len(values)), key=values.__getitem__)
    result = [0.] * len(values)
    a = 0
    while a < len(values):
        b = a + 1
        while b < len(values) and values[sorted_indices[b]] == values[sorted_indices[a]]:
            b += 1
        for pos in sorted_indices[a:b]:
            result[pos] = (a + 1 + b) / 2
        a = b
    return result


def association(columns, selected, pair):
    require(isinstance(pair, dict) and set(pair) == {'x', 'y', 'method'}, 'Pair requires x/y/method')
    x, y, method = pair['x'], pair['y'], pair['method']
    require(isinstance(x, str) and isinstance(y, str) and x in columns and y in columns, 'Unknown pair column')
    require(columns[x]['type'] == columns[y]['type'] == 'number', 'Association needs numeric columns')
    require(method in ('pearson', 'spearman'), 'Supported methods: pearson, spearman')
    both = [(columns[x]['values'][i], columns[y]['values'][i]) for i in selected
            if columns[x]['values'][i] is not None and columns[y]['values'][i] is not None]
    a = [v[0] for v in both]
    b = [v[1] for v in both]
    result = dict(x=x, y=y, method=method, n_pairwise=len(both), excluded=len(selected)-len(both),
                  missingness='pairwise complete', status='undefined', value=None)
    if len(both) < 2 or len(set(a)) < 2 or len(set(b)) < 2:
        result['reason'] = 'Fewer than two pairs or constant column'
    else:
        if method == 'spearman':
            a, b = ranks(a), ranks(b)
        result.update(status='computed', value=st.correlation(a, b))
    return result


def time_analysis(req, columns, selected, limits):
    spec = req['time']
    require(isinstance(spec, dict) and set(spec) <= {'column', 'values', 'group_by', 'window', 'format'}, 'Unknown time fields')
    key = spec.get('column')
    require(isinstance(key, str) and key in columns and columns[key]['type'] == 'string', 'Time column must retain source strings')
    value_keys = spec.get('values', [])
    require(isinstance(value_keys, list) and value_keys and all(isinstance(k, str) and k in columns and columns[k]['type'] == 'number' for k in value_keys), 'time.values requires numeric column IDs')
    groups = spec.get('group_by', [])
    require(isinstance(groups, list) and all(isinstance(k, str) and k in columns for k in groups), 'Unknown time grouping columns')
    window = spec.get('window', 3)
    require(type(window) is int and 0 < window <= limits['time_points'], 'Invalid observation-count window')
    fmt = spec.get('format', 'iso8601')
    require(isinstance(fmt, str), 'time.format must be a string')
    buckets = defaultdict(list)
    missing = 0
    timezone_kinds = set()
    for i in selected:
        raw = columns[key]['values'][i]
        if raw is None:
            missing += 1
            continue
        try:
            dt = datetime.fromisoformat(raw.replace('Z', '+00:00')) if fmt == 'iso8601' else datetime.strptime(raw, fmt)
        except (ValueError, TypeError) as exc:
            raise EDAError('TIME_PARSE_REQUIRED', 'Unparseable timestamp; supply explicit format or correct scope') from exc
        timezone_kinds.add(dt.utcoffset() is not None)
        require(len(timezone_kinds) == 1, 'Mixed naive and timezone-aware times; align explicitly', 'TIME_PARSE_REQUIRED')
        identity = tuple(columns[k]['values'][i] for k in groups)
        buckets[identity].append((dt, i))
        require(len(buckets) <= limits['groups'], 'Time group budget exceeded', 'RESOURCE_LIMIT')
    require(sum(len(v) for v in buckets.values()) <= limits['time_points'], 'Time point budget exceeded; narrow scope', 'RESOURCE_LIMIT')
    output = []
    for identity, records in buckets.items():
        records.sort(key=lambda z: z[0])
        intervals = [(records[j][0]-records[j-1][0]).total_seconds() for j in range(1, len(records))]
        positive = [x for x in intervals if x > 0]
        series = {}
        for k in value_keys:
            values = [columns[k]['values'][i] for _, i in records]
            series[k] = {'values': values, 'rolling_mean': [numeric_summary(values[max(0,j-window+1):j+1])['mean'] for j in range(len(values))]}
        output.append({'group': list(identity), 'times': [dt.isoformat() for dt, _ in records],
                       'source_record_indices': [i for _, i in records], 'series': series,
                       'duplicate_timestamp_count': sum(x == 0 for x in intervals),
                       'interval_seconds': {'min_positive': min(positive) if positive else None,
                                            'max': max(intervals) if intervals else None,
                                            'median_positive': st.median(positive) if positive else None,
                                            'irregular': len(set(positive)) > 1}})
    return {'column': key, 'group_by': groups, 'window_observations': window, 'missing_time_count': missing,
            'scope_note': 'Duplicate timestamps retained; stable source order breaks ties. No stationarity/seasonality test.', 'groups': output}


def analyze(req):
    limits = request_checked(req)
    source, header, rows, warnings = load_table(req, limits)
    columns, ids = typed_columns(req, header, rows)
    selected = select_rows(req, columns, len(rows))
    chosen = req.get('columns', list(columns))
    require(isinstance(chosen, list) and len(set(chosen)) == len(chosen) and all(isinstance(k, str) and k in columns for k in chosen), 'columns must contain unique valid IDs')
    scope = {'original_rows': len(rows), 'used_rows': len(selected), 'excluded_by_filter': len(rows)-len(selected),
             'filters': req.get('filters', []), 'columns': chosen, 'missing_tokens': req.get('missing_tokens', ['']),
             'type_overrides': req.get('types', {}), 'rows_removed_for_cleaning': 0, 'sampling': 'none'}
    findings = []
    overview = []
    for key, col in columns.items():
        raw = [rows[i][int(key[1:])-1] for i in selected]
        values = [col['values'][i] for i in selected]
        present = [v for v in values if v is not None]
        overview.append({'id': key, 'label': col['label'], 'type': col['type'], 'unit': col['unit'],
                         'missing_count': sum(x in scope['missing_tokens'] for x in raw),
                         'invalid_or_nonfinite_count': sum(x not in scope['missing_tokens'] and v is None for x,v in zip(raw, values)),
                         'distinct_valid': len(set(present)), 'constant': bool(present) and len(set(present)) == 1,
                         'candidate_identifier': key in ids})
        if key not in chosen:
            continue
        if col['type'] == 'number':
            result = numeric_summary(values)
            method = 'finite numeric observations; sample std ddof=1; linear quantiles at (n-1)*q'
        else:
            counts = Counter(present)
            top = counts.most_common(limits['categories'])
            result = {'status': 'computed', 'count': len(present), 'distinct': len(counts),
                      'top_counts': [{'value': v, 'count': n, 'fraction_of_nonmissing': n/len(present)} for v,n in top],
                      'omitted_category_count': max(0,len(counts)-len(top)), 'omitted_row_count': len(present)-sum(n for _,n in top)}
            method = 'categorical frequency; no categories deleted; output top categories truncated with remainder'
        findings.append({'finding_id': 'summary-'+key, 'column': key, 'unit': col['unit'], 'method': method,
                         'denominator_rows': len(selected), 'result': result})
    pairs = req.get('pairs', [])
    require(isinstance(pairs, list) and len(pairs) <= limits['pairs'], 'Pair budget exceeded', 'RESOURCE_LIMIT')
    associations = [dict(finding_id='association-'+str(j+1), **association(columns, selected, pair)) for j,pair in enumerate(pairs)]
    groups = req.get('group_by', [])
    require(isinstance(groups, list) and all(isinstance(k, str) and k in columns for k in groups), 'Unknown group_by')
    subgroup = []
    if groups:
        buckets = defaultdict(list)
        for i in selected:
            buckets[tuple(columns[k]['values'][i] for k in groups)].append(i)
            require(len(buckets) <= limits['groups'], 'Group budget exceeded; narrow scope', 'RESOURCE_LIMIT')
        for identity, indices in buckets.items():
            subgroup.append({'group': list(identity), 'rows': len(indices), 'summaries': {
                k: numeric_summary([columns[k]['values'][i] for i in indices]) for k in chosen if columns[k]['type'] == 'number'}})
    specifications = []
    for key, spec in req.get('specs', {}).items():
        require(key in columns and columns[key]['type'] == 'number', 'Spec requires numeric column')
        require(isinstance(spec, dict) and set(spec) == {'lsl', 'usl', 'unit', 'provenance'}, 'Spec requires lsl/usl/unit/provenance')
        require(type(spec['lsl']) in (int,float) and type(spec['usl']) in (int,float) and math.isfinite(spec['lsl']) and math.isfinite(spec['usl']) and spec['lsl'] < spec['usl'], 'Invalid specification bounds')
        require(isinstance(spec['provenance'], str) and bool(spec['provenance']) and spec['unit'] == columns[key]['unit'] and isinstance(spec['unit'], str), 'Spec needs known matching unit and supplied provenance')
        values = [columns[key]['values'][i] for i in selected if columns[key]['values'][i] is not None]
        count = sum(v < spec['lsl'] or v > spec['usl'] for v in values)
        specifications.append({'column': key, 'supplied_spec': spec, 'valid_count': len(values), 'out_of_spec_count': count,
                               'fraction': count/len(values) if values else None, 'capability_computed': False})
    report = {'schema_version': VERSION, 'engine_version': VERSION, 'status': 'computed', 'operation': req['operation'],
              'source': source, 'request_sha256': digest(req), 'run_id': digest({'request': req, 'source': source})[:24],
              'scope': scope, 'columns': overview, 'duplicate_rows_in_scope': len(selected)-len({tuple(rows[i]) for i in selected}),
              'summaries': findings, 'associations': associations, 'subgroup_by': groups, 'subgroups': subgroup,
              'specification_checks': specifications, 'warnings': warnings,
              'backend': 'standard-library descriptive kernel; optional reader/render dependencies are probed separately',
              'limits': limits, 'semantic_or_causal_verification': False}
    if 'time' in req:
        report['time'] = time_analysis(req, columns, selected, limits)
    report['evidence_sha256'] = digest(report)
    require(len(encoded(report)) <= limits['output_bytes'], 'Evidence output budget exceeded', 'RESOURCE_LIMIT')
    return report, columns, selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', nargs='?')
    parser.add_argument('--probe', action='store_true')
    parser.add_argument('--output')
    args = parser.parse_args()
    try:
        require(args.probe or args.request, 'Provide request JSON or --probe')
        result = probe() if args.probe else analyze(strict_json(Path(args.request).read_text(encoding='utf-8')))[0]
        data = encoded(result)
        if args.output:
            publish(args.output, data+b'\n')
        print(data.decode('ascii'))
        return 0
    except (EDAError, OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        print(json.dumps({'schema_version': VERSION, 'status': 'not_computed', 'error': {
            'code': getattr(exc, 'code', 'INPUT_OR_COMPUTATION_ERROR'), 'message': str(exc)}}, ensure_ascii=True), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
