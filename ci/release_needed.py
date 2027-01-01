"""Détecter un candidat déjà annoncé, sans consulter l'alias GitHub Latest."""
import json
import os
from pathlib import Path

from ci.publication_index import TAG, order
from ci.publish_index import api, gh, read_index
from ci.release_bundle import REQUIRED_ASSETS
from ci.release_tag import release_channels, release_tag


def find_publication(repository, commit, channels):
    _, index = read_index(repository)
    matches = [] if index is None else [entry for entry in index['publications']
        if entry['commit'] == commit and entry.get('channels') == channels]
    if matches:
        entry = max(matches, key=order)
        release = api(repository, f"releases/tags/{entry['tag']}")
        if (release['tag_name'] != entry['tag'] or release['draft'] or release.get('prerelease', False)
                or not set(REQUIRED_ASSETS) <= {asset['name'] for asset in release['assets']}):
            raise ValueError('Publication indexée indisponible ou incomplète')
        return entry['tag']
    # Reprise après upload réussi mais échec de mise à jour de publish. Ne pas
    # reconstruire ni tenter de recréer une release immuable déjà complète.
    pages = json.loads(gh('api', '--paginate', '--slurp', f'repos/{repository}/releases?per_page=100'))
    releases = [release for page in pages for release in page]
    for release in sorted(releases, key=lambda item: item.get('published_at') or '', reverse=True):
        match = TAG.fullmatch(release['tag_name'])
        if not match or match[1] != commit or release['draft'] or release.get('prerelease', False):
            continue
        assets = {asset['name'] for asset in release['assets']}
        if not set(REQUIRED_ASSETS) <= assets:
            raise ValueError('Publication publique incomplète')
        if 'publication.json' not in assets:
            if release['tag_name'] == release_tag('main', commit, channels):
                return release['tag_name']
            continue
        publication = json.loads(gh('release', 'download', release['tag_name'], '--repo', repository,
                                    '--pattern', 'publication.json', '--output', '-'))
        if (publication['version'] == 1 and publication['target'] == {'commit': commit, 'channels': channels}
                and set(publication['variants']) == {'default', 'latest', 'testing-default', 'testing-latest'}
                and all(state['status'] == 'updated' for state in publication['variants'].values())):
            return release['tag_name']
    return None


def main():
    tag = None
    if os.environ['GITHUB_REF_NAME'] == 'main':
        tag = find_publication(os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_SHA'],
                               release_channels(json.loads(Path('flake.lock').read_text())))
    with Path(os.environ['GITHUB_OUTPUT']).open('a') as output:
        output.write('needed=' + ('false' if tag else 'true') + '\n')
        output.write('tag=' + (tag or '') + '\n')


if __name__ == '__main__':
    main()
