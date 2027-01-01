"""Assemble four independent, immutable variants into one self-contained release."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from ci.release_bundle import (PROFILES, VARIANTS, REQUIRED_ASSETS, asset_suffix,
                               independent_tag, validate_bundle, variant_identity)
from ci.release_tag import release_channels


def files_for(suffix):
    return (f'glf-secureboot-{suffix}.tar.gz', f'release-{suffix}.json', f'build-{suffix}.json')


def read(path):
    return json.loads(path.read_text())


def assemble(directory, previous, repository, commit, channels, previous_tag=None):
    """Never replace a partial/corrupt fresh artifact with an older one."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    states = {}
    identities = {}
    for profile in PROFILES:
        for variant in VARIANTS:
            suffix = asset_suffix(profile, variant)
            files = files_for(suffix)
            present = [(directory / name).is_file() for name in files]
            if any(present) and not all(present):
                raise ValueError(f'Artefact incomplet : {suffix}')
            fresh = all(present)
            if not fresh:
                if previous is None:
                    raise ValueError(f'Aucune archive precedente valide : {suffix}')
                for name in files:
                    shutil.copyfile(Path(previous) / name, directory / name)
            descriptor = read(directory / files[1])
            build = read(directory / files[2])
            if fresh and (build['commit'] != commit or build['branch'] != 'main'
                          or build['channels'] != channels[profile]):
                raise ValueError(f'Artefact hors du candidat CI : {suffix}')
            states[suffix] = {'status': 'updated' if fresh else 'retained',
                              'commit': build['commit'],
                              'previousTag': None if fresh else previous_tag}
            identities[suffix] = variant_identity(descriptor, build)

    tag = independent_tag('main', commit, identities)
    for suffix in states:
        name = directory / f'release-{suffix}.json'
        descriptor = read(name)
        descriptor['bundleVersion'] = 3
        descriptor['url'] = f'https://github.com/{repository}/releases/download/{tag}/glf-secureboot-{suffix}.tar.gz'
        name.write_text(json.dumps(descriptor, sort_keys=True) + '\n')
    # Validate hashes, pairs, profiles and the identity of the complete result
    # before the first GitHub mutation. Archives and build manifests are intact.
    if validate_bundle(directory, repository) != tag:
        raise ValueError('Identite de publication incoherente')
    publication = {'version': 1, 'target': {'commit': commit, 'channels': channels},
                   'variants': states}
    (directory / 'publication.json').write_text(json.dumps(publication, sort_keys=True) + '\n')
    return tag, publication


def release_notes(publication):
    lines = ['## Archives Secure Boot', '', '| Variante | Resultat | Commit de l’archive |',
             '| --- | --- | --- |']
    for suffix, state in publication['variants'].items():
        label = 'Nouvelle archive' if state['status'] == 'updated' else 'Archive precedente conservee (parcours CI en echec)'
        lines.append(f"| {suffix} | {label} | {state['commit']} |")
    return '\n'.join(lines) + '\n\nLes erreurs des builds et signatures restent visibles dans les jobs et le statut validate.\n'


def main():
    repository = os.environ['GITHUB_REPOSITORY']
    directory = Path('dist/release')
    directory.mkdir(parents=True, exist_ok=True)
    fresh = [suffix for p in PROFILES for v in VARIANTS
             for suffix in (asset_suffix(p, v),)
             if any((directory / f).exists() for f in files_for(suffix))]
    if not fresh:
        print('Aucune nouvelle archive signee ; Latest reste inchangee.')
        return
    with tempfile.TemporaryDirectory() as temp:
        previous = None
        previous_tag = None
        if len(fresh) < 4:
            from ci.publish_index import read_index
            _, index = read_index(repository)
            if index is None:
                raise ValueError('Aucune publication indexée pour conserver une variante')
            result = subprocess.run(['gh', 'api', f"repos/{repository}/releases/tags/{index['latest']}"],
                                    check=True, capture_output=True, text=True)
            release = json.loads(result.stdout)
            previous_tag = release['tag_name']
            branch_hash = hashlib.sha256(b'main').hexdigest()[:12]
            if (release['draft'] or release['prerelease']
                    or not re.fullmatch(f'secureboot-bundle-{branch_hash}-[a-f0-9]{{40}}-[a-f0-9]{{64}}', previous_tag)):
                raise ValueError('Latest ne designe pas une publication main valide')
            if not set(REQUIRED_ASSETS) <= {a['name'] for a in release['assets']}:
                raise ValueError('Publication precedente incomplete')
            command = ['gh', 'release', 'download', previous_tag, '--repo', repository, '--dir', temp]
            for name in REQUIRED_ASSETS:
                command += ['--pattern', name]
            subprocess.run(command, check=True)
            if validate_bundle(temp, repository) != previous_tag:
                raise ValueError('Publication precedente incoherente')
            previous = temp
        tag, publication = assemble(directory, previous, repository, os.environ['GITHUB_SHA'],
                                    release_channels(read(Path('flake.lock'))), previous_tag)
    notes = release_notes(publication)
    Path('dist/release-notes.md').write_text(notes)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a') as stream:
            stream.write(notes)
    print(tag)


if __name__ == '__main__':
    main()
