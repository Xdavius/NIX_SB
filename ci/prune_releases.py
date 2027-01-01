"""Nettoyer uniquement les releases expirées et absentes de l'index publié."""
from datetime import datetime, timezone
import json
import re

from ci.publication_index import WINDOW, timestamp, validate_index

TAG = re.compile(r'secureboot-(?:(?:current|testing)(?:-latest|-bundle)?|bundle)-[a-f0-9]{12}-[a-f0-9]{40}(?:-[a-f0-9]{64})?')


def obsolete_releases(releases, index, now=None):
    validate_index(index)
    now = now or datetime.now(timezone.utc)
    keep = {entry['tag'] for entry in index['publications']}
    candidates = [release for release in releases
                  if not release['draft'] and TAG.fullmatch(release['tag_name'])]
    if not keep <= {release['tag_name'] for release in candidates}:
        raise ValueError('Release référencée absente ; nettoyage refusé')
    return [release['tag_name'] for release in candidates
            if release['tag_name'] not in keep
            and timestamp(release['published_at']) < now - WINDOW]


def prune(repository, index, revision, now=None):
    from ci.publish_index import gh, index_revision
    pages = json.loads(gh('api', '--paginate', '--slurp', f'repos/{repository}/releases?per_page=100'))
    releases = [release for page in pages for release in page]
    for tag in obsolete_releases(releases, index, now):
        if index_revision(repository) != revision:
            raise ValueError('Index modifié concurremment ; nettoyage refusé')
        print(f'Suppression de la release expirée et du tag : {tag}', flush=True)
        gh('release', 'delete', tag, '--repo', repository, '--yes', '--cleanup-tag')
