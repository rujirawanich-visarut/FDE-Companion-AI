"""Check declared story structure and supplied snapshots, never semantic truth."""
import argparse
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN, localcontext
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile

VERSION = '1.0.0'
LIMIT = 8 * 1024 * 1024
ID = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$')
SHA = re.compile(r'^[a-f0-9]{64}$')
NUMBER = re.compile(r'^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$')
KINDS = {'source-reported','computed','inferred','hypothetical','proposed','unknown'}


class Unsupported(ValueError):
    pass


class Mismatch(ValueError):
    pass


def need(value, message):
    if not value:
        raise Unsupported(message)


def match(value, message):
    if not value:
        raise Mismatch(message)


def obj(value, keys, optional=()):
    need(isinstance(value, dict) and set(keys) <= set(value) and not set(value)-set(keys)-set(optional),
         'Unknown/missing fields; expected '+','.join(keys))


def text(value):
    need(isinstance(value, str) and 0 < len(value) <= 65536, 'Expected bounded nonempty text')


def identifier(value):
    need(isinstance(value, str) and ID.fullmatch(value), 'Invalid identifier')


def strings(value):
    need(isinstance(value, list) and len(value) <= 200, 'Expected bounded text array')
    for item in value:
        text(item)


def encode(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


def fingerprint(value):
    return hashlib.sha256(encode(value)).hexdigest()


def snapshot_sha(value):
    return hashlib.sha256(value.encode('utf-8') if isinstance(value, str) else encode(value)).hexdigest()


def loads(raw):
    need(len(raw) <= LIMIT, 'Packet/file exceeds 8 MiB engineering budget')
    def pairs(items):
        value = {}
        for key, item in items:
            need(key not in value, 'Duplicate JSON key: '+key)
            value[key] = item
        return value
    def reject(token):
        raise Unsupported('Nonfinite JSON literal '+token)
    value = json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=reject)
    # Python accepts overflowing exponent literals as infinity; reject those too.
    encode(value)
    return value


def load(path):
    with Path(path).open('rb') as stream:
        return loads(stream.read(LIMIT+1))


def indexed(value, name, limit=200):
    need(isinstance(value, list) and len(value) <= limit, 'Invalid '+name+' array')
    result = {}
    for item in value:
        need(isinstance(item, dict) and 'id' in item, 'Record needs id')
        identifier(item['id'])
        match(item['id'] not in result, 'Duplicate '+name+' id: '+item['id'])
        result[item['id']] = item
    return result


def pointer(data, path):
    need(isinstance(path, str) and (path == '' or path.startswith('/')), 'Expected JSON pointer')
    if path == '':
        return data, [data]
    value = data
    ancestors = [value]
    for segment in path[1:].split('/'):
        need(not re.search(r'~(?![01])',segment), 'Invalid JSON pointer escape')
        key = segment.replace('~1','/').replace('~0','~')
        if isinstance(value, dict):
            match(key in value, 'Missing JSON pointer key: '+path)
            value = value[key]
        elif isinstance(value, list):
            need(bool(re.fullmatch(r'0|[1-9][0-9]*',key)), 'Invalid array pointer index')
            match(int(key) < len(value), 'Missing array pointer index: '+path)
            value = value[int(key)]
        else:
            raise Mismatch('Pointer traverses a scalar: '+path)
        ancestors.append(value)
    return value, ancestors


def resolve(ref, sources):
    obj(ref, ('source_id','pointer'), ('finding_id',))
    identifier(ref['source_id'])
    match(ref['source_id'] in sources, 'Unknown source reference')
    source = sources[ref['source_id']]
    value, ancestors = pointer(source['data'],ref['pointer'])
    if 'finding_id' in ref:
        identifier(ref['finding_id'])
        match(any(isinstance(a,dict) and a.get('finding_id') == ref['finding_id'] for a in ancestors),
              'finding_id does not identify referenced node/ancestor')
    return value, ancestors, source


def decimal(value):
    need(type(value) in (int,float,str) and not isinstance(value,bool), 'Expected declared numeric value')
    if isinstance(value,str):
        need(len(value) <= 100 and NUMBER.fullmatch(value), 'Invalid numeric spelling')
    number = Decimal(str(value))
    need(number.is_finite() and abs(number.adjusted()) <= 100, 'Numeric anchor out of supported finite range')
    return number


def validate_sources(records):
    sources = indexed(records,'source',32)
    for source in sources.values():
        obj(source, ('id','kind','version','data','snapshot_sha256'))
        need(source['kind'] in ('text','json','data_explorer'), 'Unknown source kind')
        text(source['version'])
        if source['kind'] == 'text':
            text(source['data'])
        else:
            need(isinstance(source['data'],(dict,list)), 'JSON source needs structured data')
        need(isinstance(source['snapshot_sha256'],str) and SHA.fullmatch(source['snapshot_sha256']), 'Invalid snapshot hash')
        match(snapshot_sha(source['data']) == source['snapshot_sha256'], 'Source snapshot changed')
        if source['kind'] == 'data_explorer':
            data = source['data']
            need(isinstance(data,dict) and data.get('schema_version') == VERSION and data.get('engine_version') == VERSION,
                 'Unsupported Data Explorer version')
            need(all(k in data for k in ('source','request_sha256','evidence_sha256','scope')), 'Missing Data Explorer bindings')
            need(isinstance(data['source'],dict), 'Data Explorer source must be an object')
            for value in (data['request_sha256'],data['evidence_sha256'],data['source'].get('sha256')):
                need(isinstance(value,str) and SHA.fullmatch(value), 'Invalid Data Explorer binding hash')
            body = {k:v for k,v in data.items() if k != 'evidence_sha256'}
            match(fingerprint(body) == data['evidence_sha256'], 'Data Explorer evidence snapshot changed')
    return sources


def numeric_anchor(anchor, sources):
    obj(anchor, ('id','source_ref','value','display','rounding','unit','unit_ref','denominator','denominator_ref'))
    identifier(anchor['id'])
    actual, _, _ = resolve(anchor['source_ref'],sources)
    match(type(actual) in (int,float) and math.isfinite(actual), 'Anchor source is not a finite numeric result')
    number = decimal(actual)
    match(decimal(anchor['value']) == number, 'Anchor value differs from supplied result')
    rounding = anchor['rounding']
    need(isinstance(rounding,dict) and 'mode' in rounding,'Anchor requires declared rounding')
    decimal(anchor['display'])
    if rounding['mode'] == 'exact':
        obj(rounding, ('mode',))
        match(decimal(anchor['display']) == number,'Exact display differs from value')
    elif rounding['mode'] == 'half_even':
        obj(rounding, ('mode','decimals'))
        places = rounding['decimals']
        need(type(places) is int and 0 <= places <= 12, 'Unsupported display precision')
        with localcontext() as ctx:
            ctx.prec = 128
            rendered = format(number.quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_EVEN),'f')
        match(anchor['display'] == rendered,'Display does not follow declared rounding')
    else:
        raise Unsupported('Unsupported rounding mode')
    for name in ('unit','denominator'):
        expected = anchor[name]
        ref = anchor[name+'_ref']
        if expected is None:
            need(ref is None, 'Absent metadata cannot have a fabricated reference')
        else:
            need(ref is not None, 'Declared metadata needs a reference')
            value, _, _ = resolve(ref,sources)
            match(type(value) == type(expected) and value == expected, 'Anchor '+name+' differs from source metadata')
            need(type(expected) in (str,int,float), 'Unsupported metadata type')


def validate_claims(records, sources):
    claims = indexed(records,'claim')
    for claim in claims.values():
        obj(claim, ('id','text','kind','evidence_refs','scope','required_qualifiers','revision_triggers','contradicts','anchors'))
        text(claim['text']); text(claim['scope'])
        need(claim['kind'] in KINDS,'Unknown claim kind')
        strings(claim['revision_triggers']); strings(claim['contradicts'])
        for other in claim['contradicts']:
            match(other in claims,'Unknown contradictory claim')
        refs = claim['evidence_refs']
        need(isinstance(refs,list) and len(refs)<=40,'Invalid evidence reference array')
        if claim['kind'] in ('computed','source-reported'):
            match(bool(refs),'Declared factual claim lacks supplied references')
        for ref in refs:
            value, ancestors, source = resolve(ref,sources)
            if claim['kind'] == 'computed':
                match(source['kind'] != 'text' and value is not None,'Computed claim lacks structured result')
                match(not any(isinstance(a,dict) and a.get('status') in ('undefined','not_computed','unsupported') for a in ancestors),
                      'Undefined/unsupported result promoted to computed claim')
                if isinstance(value,dict) and isinstance(value.get('result'),dict):
                    match(value['result'].get('status') != 'undefined','Undefined finding promoted to computed claim')
        qualifiers = indexed(claim['required_qualifiers'],'qualifier',40)
        for qualifier in qualifiers.values():
            obj(qualifier, ('id','text')); text(qualifier['text'])
        anchors = indexed(claim['anchors'],'anchor',40)
        for anchor in anchors.values():
            numeric_anchor(anchor,sources)
    return claims


def validate_scenes(records, claims):
    scenes = indexed(records,'scene')
    for scene in scenes.values():
        obj(scene, ('id','function','headline','body','claim_refs','qualifier_refs','anchor_refs','visual_intent','transition'))
        for name in ('function','headline','body','visual_intent','transition'):
            text(scene[name])
        refs = scene['claim_refs']
        strings(refs)
        match(len(refs)==len(set(refs)) and all(r in claims for r in refs),'Unknown or duplicate scene claim reference')
        surface = scene['headline']+'\n'+scene['body']
        qualifier_keys = set()
        need(isinstance(scene['qualifier_refs'],list) and len(scene['qualifier_refs'])<=200,'Invalid scene qualifiers')
        for qualifier in scene['qualifier_refs']:
            obj(qualifier, ('claim_id','qualifier_id','surface'))
            match(qualifier['claim_id'] in refs,'Qualifier refers to undeclared scene claim')
            declared = {q['id']:q for q in claims[qualifier['claim_id']]['required_qualifiers']}
            match(qualifier['qualifier_id'] in declared,'Unknown qualifier reference')
            text(qualifier['surface'])
            match(qualifier['surface'] in surface,'Declared qualifier wording missing from scene text')
            key=(qualifier['claim_id'],qualifier['qualifier_id'])
            match(key not in qualifier_keys,'Duplicate scene qualifier')
            qualifier_keys.add(key)
        anchor_keys = set()
        need(isinstance(scene['anchor_refs'],list) and len(scene['anchor_refs'])<=200,'Invalid scene anchors')
        for anchor in scene['anchor_refs']:
            obj(anchor, ('claim_id','anchor_id','surface'))
            match(anchor['claim_id'] in refs,'Anchor refers to undeclared scene claim')
            declared={a['id']:a for a in claims[anchor['claim_id']]['anchors']}
            match(anchor['anchor_id'] in declared,'Unknown anchor reference')
            match(anchor['surface'] == declared[anchor['anchor_id']]['display'],'Scene numeric spelling differs from declared display')
            match(anchor['surface'] in surface,'Declared numeric spelling absent from scene')
            key=(anchor['claim_id'],anchor['anchor_id'])
            match(key not in anchor_keys,'Duplicate scene anchor')
            anchor_keys.add(key)
        for ref in refs:
            for q in claims[ref]['required_qualifiers']:
                match((ref,q['id']) in qualifier_keys,'Scene omits declared required qualifier')
            for a in claims[ref]['anchors']:
                match((ref,a['id']) in anchor_keys,'Scene omits declared numeric anchor')
    return scenes


def check(packet, expected_packet_sha256=None):
    result = {'schema_version': VERSION, 'status':'unsupported_check','packet_sha256':None,
              'coverage':{},'differences':[], 'semantic_review':'not_performed',
              'independent_review':'not_performed','authority_authenticated':False,
              'limitations':['Checks declared structure, supplied snapshots and anchors only; not factual truth, semantic equivalence, omitted claims, persuasion or approval.',
                             'Qualifier surface presence is lexical; a paraphrase may change meaning despite structural_match.',
                             'Snapshot/evidence hashes and computed labels are supplied consistency evidence, not proof of execution or authenticated provenance.']}
    try:
        need(len(encode(packet))<=LIMIT,'Packet exceeds budget')
        result['packet_sha256']=fingerprint(packet)
        if expected_packet_sha256 is not None:
            need(isinstance(expected_packet_sha256,str) and SHA.fullmatch(expected_packet_sha256),'Invalid expected packet hash')
            match(result['packet_sha256']==expected_packet_sha256,'Packet changed since selected binding')
        obj(packet, ('schema_version','packet_id','revision','sources','claims','communication','scenes','discovery_requests','review_scope'))
        need(packet['schema_version']==VERSION,'Unsupported Story Packet version')
        identifier(packet['packet_id'])
        need(type(packet['revision']) is int and packet['revision']>0,'Invalid revision')
        need(packet['review_scope']=='declared_structure_only','Unsupported review scope')
        communication = packet['communication']
        obj(communication, ('audience','outcome','channel','language','resolution','requested_change'))
        for name in communication:
            text(communication[name])
        need(communication['resolution'] in ('answer_first','guided_discovery','contrast','direct'),'Unknown resolution mode')
        sources=validate_sources(packet['sources'])
        claims=validate_claims(packet['claims'],sources)
        scenes=validate_scenes(packet['scenes'],claims)
        need(bool(claims) and bool(scenes), 'Structured story needs at least one declared claim and scene; simple conversation needs no packet')
        questions=indexed(packet['discovery_requests'],'discovery request',40)
        for question in questions.values():
            obj(question, ('id','question','claim_refs','support_if','falsify_if','alternative','fallback','scope'))
            strings(question['claim_refs'])
            match(all(r in claims for r in question['claim_refs']),'Unknown feedback claim reference')
            for key in ('question','support_if','falsify_if','alternative','fallback','scope'):
                text(question[key])
        result.update(status='structural_match',coverage={'sources':len(sources),'claims':len(claims),'scenes':len(scenes),
                      'declared_numeric_anchors':sum(len(c['anchors']) for c in claims.values()),
                      'discovery_requests':len(questions)})
    except Mismatch as exc:
        result.update(status='structural_mismatch',differences=[str(exc)])
    except (Unsupported, ValueError, TypeError, KeyError, InvalidOperation, OverflowError, RecursionError) as exc:
        result.update(status='unsupported_check',differences=[str(exc)])
    return result


def publish(path, data):
    path=Path(path).absolute()
    need(path.parent.is_dir() and not path.exists(),'Fresh output name in owned existing scratch is required')
    descriptor,name=tempfile.mkstemp(prefix='.story-',dir=path.parent)
    try:
        with os.fdopen(descriptor,'wb') as stream:
            stream.write(data); stream.flush(); os.fsync(stream.fileno())
        if os.name=='nt': os.rename(name,path)
        else: os.link(name,path)
    finally:
        if os.path.exists(name): os.unlink(name)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet'); parser.add_argument('--report'); parser.add_argument('--expected-packet-sha256')
    args=parser.parse_args(argv)
    try:
        result=check(load(args.packet),args.expected_packet_sha256)
        if args.report: publish(args.report,encode(result)+b'\n')
        print(encode(result).decode('ascii'))
        return {'structural_match':0,'structural_mismatch':3,'unsupported_check':2}[result['status']]
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        print(json.dumps({'status':'unsupported_check','error':str(exc)},ensure_ascii=True),file=sys.stderr)
        return 2


if __name__=='__main__': sys.exit(main())
