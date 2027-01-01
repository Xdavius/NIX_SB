"""Index atomique des publications vérifiées, conservées pendant 168 heures."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re

from ci.release_bundle import REQUIRED_ASSETS

WINDOW = timedelta(hours=168)
SHA = re.compile(r'[a-f0-9]{40}')
TAG = re.compile('secureboot-bundle-' + hashlib.sha256(b'main').hexdigest()[:12]
                 + r'-([a-f0-9]{40})-[a-f0-9]{64}')


def timestamp(value):
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if result.utcoffset() != timedelta(0):
        raise ValueError('Date UTC requise')
    return result


def validate_index(index):
    if index['version'] != 1 or not index['publications']:
        raise ValueError('Index vide ou version inconnue')
    seen = set()
    for entry in index['publications']:
        match = TAG.fullmatch(entry['tag'])
        if (not match or not SHA.fullmatch(entry['commit'])
                or match[1] != entry['commit'] or entry['tag'] in seen
                or type(entry['sequence']) is not int or entry['sequence'] < 1
                or not set(REQUIRED_ASSETS) <= set(entry['assets'])
                or set(entry['assets']) - set(REQUIRED_ASSETS) - {'publication.json'}
                or any(not re.fullmatch(r'[a-f0-9]{64}', digest)
                       for digest in entry['assets'].values())):
            raise ValueError('Entrée de publication invalide')
        timestamp(entry['publishedAt'])
        seen.add(entry['tag'])
    latest = max(index['publications'], key=order)
    if index['latest'] != latest['tag']:
        raise ValueError('Dernière publication incohérente')
    return index


def order(entry):
    # Le numéro du workflow reste identique lors d'une réexécution : un ancien
    # pipeline terminé tardivement ne devient jamais la nouvelle sélection.
    return entry['sequence'], timestamp(entry['publishedAt']), entry['tag']


def update_index(index, entry, now=None):
    now = now or datetime.now(timezone.utc)
    entries = {} if index is None else {
        item['tag']: dict(item) for item in validate_index(index)['publications']}
    previous = entries.get(entry['tag'])
    entry = dict(entry)
    if previous:
        for key in ('commit', 'publishedAt', 'assets'):
            if previous[key] != entry[key]:
                raise ValueError('Une publication existante est immuable')
        if previous.get('channels') != entry.get('channels'):
            raise ValueError('Les channels publiés sont immuables')
        entry['sequence'] = max(previous['sequence'], entry['sequence'])
    entries[entry['tag']] = entry
    latest = max(entries.values(), key=order)['tag']
    kept = [item for item in entries.values()
            if item['tag'] == latest or timestamp(item['publishedAt']) >= now - WINDOW]
    result = dict(version=1, latest=latest, publications=sorted(kept, key=order, reverse=True))
    return validate_index(result)


def render_flake(index, repository):
    """Une flake minimale permet à Nix de verrouiller tout le bundle ensemble."""
    validate_index(index)
    entry = next(item for item in index['publications'] if item['tag'] == index['latest'])
    base = f"https://github.com/{repository}/releases/download/{entry['tag']}/"
    inputs = {
        'nix-sb-source': {
            'url': f"git+https://github.com/{repository}.git?ref=main&rev={entry['commit']}",
            'flake': False,
        },
    }
    for filename in REQUIRED_ASSETS:
        if filename.endswith('.json'):
            kind, suffix = filename[:-5].split('-', 1)
            inputs[f'nix-sb-{suffix}-{kind}'] = {
                'type': 'file', 'url': base + filename, 'flake': False}
    lines = ['{', '  description = "Index des publications NIX_SB vérifiées";', '  inputs = {']
    for name, attributes in inputs.items():
        lines += [f'    {name} = {{']
        lines += [f'      {key} = {json.dumps(value)};' for key, value in attributes.items()]
        lines += ['    };']
    lines += ['  };', '  outputs = _: {};', '}', '']
    return '\n'.join(lines)
