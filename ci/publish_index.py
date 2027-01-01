"""Publier l'index après vérification distante ; aucun secret de signature ici."""
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from ci.publication_index import TAG, render_flake, update_index, validate_index
from ci.release_bundle import PROFILES, VARIANTS, REQUIRED_ASSETS, asset_suffix, validate_bundle
from ci.release_tag import release_channels, release_tag


def gh(*arguments, payload=None):
    result = subprocess.run(['gh', *arguments], check=True, text=True,
                            input=None if payload is None else json.dumps(payload),
                            stdout=subprocess.PIPE)
    return result.stdout


def api(repository, path, payload=None, method=None):
    arguments = ['api', '--method', method or ('POST' if payload is not None else 'GET'),
                 f'repos/{repository}/{path}']
    if payload is not None:
        arguments += ['--input', '-']
    return json.loads(gh(*arguments, payload=payload))


def index_revision(repository):
    refs = api(repository, 'git/matching-refs/heads/publish')
    matches = [ref for ref in refs if ref['ref'] == 'refs/heads/publish']
    return matches[0]['object']['sha'] if matches else None


def read_index(repository):
    revision = index_revision(repository)
    if revision is None:
        return None, None
    content = api(repository, f'contents/index.json?ref={revision}')
    index = json.loads(base64.b64decode(content['content']))
    return revision, validate_index(index)


def write_index(repository, previous_revision, index):
    tree = api(repository, 'git/trees', {'tree': [
        {'path': name, 'mode': '100644', 'type': 'blob', 'content': content}
        for name, content in (
            ('index.json', json.dumps(index, indent=2, ensure_ascii=False) + '\n'),
            ('flake.nix', render_flake(index, repository)),
        )
    ]})
    commit = api(repository, 'git/commits', {
        'message': f"Publication vérifiée : {index['latest']}",
        'tree': tree['sha'], 'parents': [previous_revision] if previous_revision else [],
    })
    # La protection de publish exige cette validation sur le SHA exact de
    # l'index, émise par GitHub Actions. Un échec laisse la référence intacte.
    status = {
        'state': 'success', 'context': 'publish-index-verified',
        'description': 'Artefacts publiés et index vérifiés',
    }
    if os.environ.get('GITHUB_RUN_ID'):
        status['target_url'] = f"https://github.com/{repository}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    api(repository, f"statuses/{commit['sha']}", status)
    if previous_revision:
        # Le nouveau commit a exactement le parent lu : force=false refuse
        # un index concurrent. Aucun nettoyage ne suit un conflit.
        api(repository, 'git/refs/heads/publish', {'sha': commit['sha'], 'force': False}, 'PATCH')
    else:
        api(repository, 'git/refs', {'ref': 'refs/heads/publish', 'sha': commit['sha']})
    return commit['sha']


def verify_release(repository, release, tag, directory):
    if (release['tag_name'] != tag or release['draft'] or release['prerelease']
            or not release.get('published_at')):
        raise ValueError('Release non publique ou identité incorrecte')
    names = [asset['name'] for asset in release['assets']]
    if any(names.count(name) != 1 for name in REQUIRED_ASSETS):
        raise ValueError('Release publique incomplète')
    gh('release', 'download', tag, '--repo', repository, '--dir', str(directory))
    if validate_bundle(directory, repository) != tag:
        raise ValueError('Contenu distant incompatible avec le tag')
    hashes = {}
    for name in REQUIRED_ASSETS + (('publication.json',) if (directory / 'publication.json').exists() else ()):
        with (directory / name).open('rb') as stream:
            hashes[name] = hashlib.file_digest(stream, 'sha256').hexdigest()
    return hashes


def validate_candidate(directory, repository, commit, channels):
    tag = validate_bundle(directory, repository)
    match = TAG.fullmatch(tag)
    if not match or match[1] != commit:
        raise ValueError('Commit de publication incompatible avec le workflow')
    for profile in PROFILES:
        for variant in VARIANTS:
            build = json.loads((directory / f'build-{asset_suffix(profile, variant)}.json').read_text())
            if build['commit'] != commit or build['channels'] != channels[profile]:
                raise ValueError('Une variante ne correspond pas au candidat CI')
    publication_file = directory / 'publication.json'
    if publication_file.exists():
        publication = json.loads(publication_file.read_text())
        if (publication['version'] != 1
                or publication['target'] != {'commit': commit, 'channels': channels}
                or set(publication['variants']) != {'default', 'latest', 'testing-default', 'testing-latest'}
                or any(state['status'] != 'updated' or state['commit'] != commit
                       for state in publication['variants'].values())):
            raise ValueError('Candidat incomplet ou contenant une variante en échec')
    elif tag != release_tag('main', commit, channels):
        raise ValueError('Les artefacts ne correspondent pas au workflow')
    return tag


def publish(repository, commit, sequence, build_needed, lock_file=Path('flake.lock'), published_tag=None):
    channels = release_channels(json.loads(lock_file.read_text()))
    tag = published_tag or release_tag('main', commit, channels)
    if build_needed:
        # Pas d'upload --clobber et pas de remplacement d'une release existante.
        directory = Path('dist/release')
        tag = validate_candidate(directory, repository, commit, channels)
        files = REQUIRED_ASSETS + (('publication.json',) if (directory / 'publication.json').exists() else ())
        notes = ['--notes', 'Quatre archives signées GLF ; initrd local. Références dans publish/index.json.']
        if (directory / 'publication.json').exists():
            from ci.assemble_release import release_notes
            notes_file = Path('dist/release-notes.md')
            notes_file.write_text(release_notes(json.loads((directory / 'publication.json').read_text())))
            notes = ['--notes-file', str(notes_file)]
        gh('release', 'create', tag, '--repo', repository, '--target', commit,
           '--title', f'Secure Boot GLF stable et testing {commit[:12]}',
           *notes,
           '--draft', '--latest=false', *[str(directory / name) for name in files])
        gh('release', 'edit', tag, '--repo', repository, '--draft=false', '--latest=false')
    release = api(repository, f'releases/tags/{tag}')
    with tempfile.TemporaryDirectory(prefix='glf-published-') as temporary:
        assets = verify_release(repository, release, tag, Path(temporary))
        if validate_candidate(Path(temporary), repository, commit, channels) != tag:
            raise ValueError('Publication distante hors du candidat CI')
    revision, previous = read_index(repository)
    index = update_index(previous, dict(commit=commit, tag=tag, sequence=sequence,
                                       publishedAt=release['published_at'], assets=assets, channels=channels))
    if index != previous:
        revision = write_index(repository, revision, index)
    if index_revision(repository) != revision:
        raise ValueError('Index modifié concurremment ; nettoyage refusé')
    # Compatibilité des glf-update déjà installés et présentation GitHub.
    # Le nouveau consommateur ignore cet alias. Toujours désigner la sélection
    # de l'index, jamais la release d'un ancien pipeline terminé tardivement.
    gh('release', 'edit', index['latest'], '--repo', repository, '--latest')
    from ci.prune_releases import prune
    prune(repository, index, revision, datetime.now(timezone.utc))


if __name__ == '__main__':
    publish(os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_SHA'],
            int(os.environ['GITHUB_RUN_NUMBER']), os.environ['BUILD_NEEDED'] == 'true',
            published_tag=os.environ.get('RELEASE_TAG') or None)
