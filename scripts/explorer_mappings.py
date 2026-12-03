"""Join published supplier and marketplace mappings to FRS nodes.

Use data/crosswalks/{turn14,motorstate} or data/mappings/{ebay,amazon,meta,microsoft}.
Each provider can use a named file (including provider-*.json) or put files in its
own directory. JSON supports a list of rows, an object with a mappings list and
source metadata, or a dictionary keyed by FRS ID. CSV and JSONL contain one row
per match. Use frs_id (or frs_ids for a shared match) on an unkeyed row.

Only public branch, pattern, category, confidence and source fields enter the
detail pane. Separate rows for a node preserve its multiple matches.
"""
import csv
import json
from pathlib import Path
import re


NODE_ID = re.compile(r'FRS-[CT]-[0-9]{4,}')
FORMATS = {'.json', '.jsonl', '.csv'}
SOURCES = ('source', 'source_url', 'url', 'version', 'taxonomy_version', 'date', 'source_date')
SUPPLIER_FIELDS = (
    'branch', 'branch_path', 'category', 'subcategory', 'category_path', 'path',
    'name_pattern', 'name_patterns', 'product_name_pattern', 'pattern', 'patterns',
    'confidence', 'match_type',
)
MARKET_FIELDS = (
    'id', 'gid', 'category_id', 'browse_node_id', 'node_id', 'product_type',
    'name', 'category', 'category_name', 'path', 'category_path',
    'google_category_id', 'marketplace_id', 'confidence',
)
TARGET_FIELDS = ('frs_id', 'frs_ids', 'frs_term_id', 'frs_term_ids', 'term_id', 'id')


def public_fields(row, keys):
    selected = {}
    for key in keys:
        value = row.get(key)
        if isinstance(value, list):
            value = [v for v in value if isinstance(v, (str, int, float)) and v != '']
        if isinstance(value, (str, int, float, list)) and value != '' and value != []:
            selected[key] = value
    return selected


def provenance(record):
    result = public_fields(record.get('metadata', {}), SOURCES) if isinstance(record.get('metadata'), dict) else {}
    result.update(public_fields(record, SOURCES))
    if isinstance(record.get('source'), dict):
        source = record['source']
        result.update(public_fields(source, SOURCES))
        if isinstance(source.get('name'), str):
            result['source'] = source['name']
    return result


def records(rows):
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict):
                yield None, row
    elif isinstance(rows, dict):
        for key, values in rows.items():
            if NODE_ID.fullmatch(key):
                for row in values if isinstance(values, list) else [values]:
                    if isinstance(row, dict):
                        yield key, row


def read_rows(path):
    with path.open(encoding='utf-8-sig') as stream:
        if path.suffix == '.csv':
            for row in csv.DictReader(stream):
                yield None, row, {}
        elif path.suffix == '.jsonl':
            for line in stream:
                if line.strip():
                    row = json.loads(line)
                    if isinstance(row, dict):
                        yield None, row, {}
        else:
            document = json.load(stream)
            metadata = provenance(document) if isinstance(document, dict) else {}
            groups = [document]
            if isinstance(document, dict):
                groups.extend(document[k] for k in ('mappings', 'rows', 'branches', 'patterns') if k in document)
            for group in groups:
                for target, row in records(group):
                    yield target, row, metadata


def targets(target, row):
    if target:
        return [target]
    for field in TARGET_FIELDS:
        raw = row.get(field)
        values = raw if isinstance(raw, list) else [raw]
        ids = [v for v in values if isinstance(v, str) and NODE_ID.fullmatch(v)]
        if ids:
            return ids
    return []


def provider_files(directory, provider):
    if directory.is_symlink() or not directory.is_dir():
        return
    for path in sorted(directory.iterdir()):
        if path.is_symlink():
            continue
        if path.is_file() and path.suffix in FORMATS:
            if path.stem == provider or path.stem.startswith((provider + '-', provider + '_')):
                yield path
        elif path.name == provider and path.is_dir():
            yield from sorted(p for p in path.iterdir()
                              if not p.is_symlink() and p.is_file() and p.suffix in FORMATS)


def public_mapping_rows(data_dir):
    by_node = {}
    for directory, providers, keys in (
        ('crosswalks', ('turn14', 'motorstate'), SUPPLIER_FIELDS),
        ('mappings', ('ebay', 'amazon', 'meta', 'microsoft'), MARKET_FIELDS),
    ):
        for provider in providers:
            for path in provider_files(Path(data_dir) / directory, provider):
                for target, row, metadata in read_rows(path):
                    payload = row[provider] if isinstance(row.get(provider), dict) else row
                    if provider == 'meta' and not isinstance(row.get(provider), dict):
                        for alt in ('facebook', 'meta_commerce'):
                            if isinstance(row.get(alt), dict):
                                payload = row[alt]
                                break
                    value = public_fields(payload, keys)
                    if isinstance(value.get('id'), str) and NODE_ID.fullmatch(value['id']):
                        del value['id']
                    if not value:
                        continue
                    value.update(metadata)
                    value.update(provenance(row))
                    if payload is not row:
                        value.update(provenance(payload))
                    for node_id in targets(target, row):
                        matches = by_node.setdefault(node_id, {}).setdefault(provider, [])
                        if value not in matches:
                            matches.append(value)
    return by_node
