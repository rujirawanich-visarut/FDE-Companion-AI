"""Bounded task-local content contract. Hashes detect drift, not authority."""
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import tempfile
from urllib.parse import urlsplit

SOURCE_LIMIT = 2 * 1024 * 1024
MODEL_LIMIT = 8 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fingerprint(value):
    return sha(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8'))


def sibling(name):
    path = Path(__file__).with_name(name + '.py')
    spec = importlib.util.spec_from_file_location('steward_' + name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def text(value, limit=SOURCE_LIMIT):
    require(isinstance(value, str) and 0 < len(value) <= limit, 'Invalid text')
    require(all(ord(c) >= 32 or c in '\n\r\t' for c in value), 'Unsupported XML control character')
    require(not any(0xD800 <= ord(c) <= 0xDFFF or ord(c) in (0xFFFE, 0xFFFF) for c in value), 'Invalid Unicode character')
    return value


def fields(value, required, optional=()):
    require(isinstance(value, dict) and set(required) <= value.keys() <= set(required) | set(optional), 'Missing or unknown fields')


def finite(value):
    number = float(value)
    require(math.isfinite(number), 'Non-finite number')
    return number


def constant(value):
    raise ValueError('Non-finite number')


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key')
        result[key] = value
    return result


def bounded_read(path, limit):
    with Path(path).open('rb') as stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, 'Resource size limit exceeded')
    return raw


def load(path):
    raw = bounded_read(path, MODEL_LIMIT)
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=constant, parse_float=finite)


def publish(path, raw):
    path = Path(path).absolute()
    require(path.parent.is_dir() and path.parent.resolve() == path.parent, 'Output parent must exist without redirects')
    require(not path.exists() and not path.is_symlink(), 'Output exists; choose a new file')
    handle, temporary = tempfile.mkstemp(prefix='.steward-', dir=path.parent)
    try:
        with os.fdopen(handle, 'wb') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        if os.name == 'nt':
            os.rename(temporary, path)
        else:
            os.link(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + '\n').encode('utf-8')


def safe_url(value):
    if not isinstance(value, str) or any(ord(c) < 33 for c in value): return False
    try:
        parts = urlsplit(value)
        return (parts.scheme.lower() in {'https', 'http'} and bool(parts.netloc)) or (parts.scheme.lower() == 'mailto' and bool(parts.path))
    except ValueError:
        return False


def local_asset(root, relative):
    require(root is not None, 'An explicit owned asset root is required for images')
    relative = text(relative, 2000)
    part = Path(relative)
    require(not part.is_absolute() and '..' not in part.parts and ':' not in relative, 'Unsafe asset path')
    base = Path(root).absolute()
    require(base.resolve() == base and base.is_dir(), 'Asset root redirects or is absent')
    path = base / part
    require(path.resolve().is_relative_to(base) and path.resolve() == path and not path.is_symlink(), 'Asset path redirects')
    return path


def asset(root, relative):
    path = local_asset(root, relative)
    require(path.is_file(), 'Supplied image asset is missing')
    raw = bounded_read(path, 10 * 1024 * 1024)
    if raw.startswith(b'\x89PNG\r\n\x1a\n'):
        media_type = 'image/png'
    elif raw.startswith(b'\xff\xd8\xff'):
        media_type = 'image/jpeg'
    else:
        raise ValueError('Only supplied PNG/JPEG images are supported')
    return {'path': relative, 'sha256': sha(raw), 'media_type': media_type, 'bytes': len(raw)}


def validate_model(model, model_path, asset_root=None):
    fields(model, {'schema_version', 'source', 'mode', 'blocks', 'references', 'assets', 'coverage', 'limitations'})
    require(model['schema_version'] == '1.0.0', 'Unsupported content contract')
    source = model['source']
    fields(source, {'snapshot', 'sha256', 'normalized_sha256', 'normalization', 'selection'})
    snapshot = text(source['snapshot'], 200)
    require(Path(snapshot).name == snapshot and '/' not in snapshot and '\\' not in snapshot, 'Snapshot must be a sibling filename')
    source_path = Path(model_path).absolute().parent / snapshot
    require(source_path.resolve() == source_path and not source_path.is_symlink(), 'Snapshot redirects')
    raw = bounded_read(source_path, SOURCE_LIMIT)
    require(sha(raw) == source['sha256'], 'Source snapshot hash mismatch')
    # Reconstruct the supported model from the frozen source, not an arbitrary
    # payload asserting matching hashes. Golden tests separately check parsing.
    expected = sibling('prepare_document').prepare(raw, snapshot, source['selection'], model['mode'], asset_root)
    require(fingerprint(expected) == fingerprint(model), 'Content model differs from frozen source/contract')
    return model
