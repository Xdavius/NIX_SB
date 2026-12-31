#!/usr/bin/env bash
set -euo pipefail
: "${GITHUB_REPOSITORY:?}"
: "${GITHUB_REF_NAME:?}"
: "${GITHUB_SHA:?}"
: "${GITHUB_OUTPUT:?}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
# Une erreur reseau/API doit echouer, pas etre confondue avec une release absente.
gh api --paginate --slurp "repos/$GITHUB_REPOSITORY/releases?per_page=100" > "$work/releases.json"
python3 - "$work/releases.json" >> "$GITHUB_OUTPUT" <<'PY'
import json
import os
import sys
import subprocess
from pathlib import Path

from ci.release_tag import release_channels, release_tag
from ci.release_bundle import REQUIRED_ASSETS

tag = release_tag(os.environ['GITHUB_REF_NAME'], os.environ['GITHUB_SHA'],
                  release_channels(json.loads(Path('flake.lock').read_text())))
releases = json.loads(Path(sys.argv[1]).read_text())
publications = [r for page in releases for r in page
                if not r['draft'] and not r.get('prerelease', False)
                and 'publication.json' in {a['name'] for a in r.get('assets', [])}]
if publications and os.environ['GITHUB_REF_NAME'] == 'main':
    # Follow the same designated Latest as consumers, rather than assuming
    # creation order in the releases list identifies the active publication.
    result = subprocess.run(['gh', 'api', f"repos/{os.environ['GITHUB_REPOSITORY']}/releases/latest"],
                            check=True, capture_output=True, text=True)
    latest = json.loads(result.stdout)
    if latest['draft'] or latest.get('prerelease', False):
        raise SystemExit('Latest invalide')
    if not set(REQUIRED_ASSETS) <= {a['name'] for a in latest.get('assets', [])}:
        raise SystemExit('Release publique incomplete : les quatre archives sont requises')
    if 'publication.json' not in {a['name'] for a in latest.get('assets', [])}:
        # Latest may have been restored to an older complete-format release.
        print('needed=true')
        sys.exit(0)
    result = subprocess.run(['gh', 'release', 'download', latest['tag_name'], '--repo',
                             os.environ['GITHUB_REPOSITORY'], '--pattern', 'publication.json',
                             '--output', '-'], check=True, capture_output=True, text=True)
    publication = json.loads(result.stdout)
    if publication['version'] != 1 or set(publication['variants']) != {
            'default', 'latest', 'testing-default', 'testing-latest'}:
        raise SystemExit('Etat de publication invalide')
    target = {'commit': os.environ['GITHUB_SHA'],
              'channels': release_channels(json.loads(Path('flake.lock').read_text()))}
    complete = all(v['status'] == 'updated' for v in publication['variants'].values())
    needed = publication['target'] != target or not complete
    print('needed=' + ('true' if needed else 'false'))
    print('Publication partielle : nouvel essai requis' if not complete else 'Candidat compare a la publication', file=sys.stderr)
    sys.exit(0)
matches = [r for page in releases for r in page if r['tag_name'] == tag and not r['draft']]
for release in matches:
    if not set(REQUIRED_ASSETS) <= {asset['name'] for asset in release.get('assets', [])}:
        raise SystemExit('Release publique incomplete : les quatre archives sont requises')
exists = bool(matches)
print('needed=' + ('false' if exists else 'true'))
print(f'Publication {tag}: ' + ('deja disponible' if exists else 'a construire'), file=sys.stderr)
PY
