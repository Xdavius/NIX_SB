"""Vérifier les quatre archives avant de rendre leur release commune publique."""
import base64
import hashlib
import json
from pathlib import Path
import sys

from ci.release_tag import PROFILES, release_tag

VARIANTS = ('default', 'latest')


def asset_suffix(profile, variant):
    if profile not in PROFILES or variant not in VARIANTS:
        raise ValueError('Profil ou variante invalide')
    # Les noms historiques sont ceux que glf-update utilise pour la stable.
    return variant if profile == 'current' else f'{profile}-{variant}'


REQUIRED_ASSETS = tuple(
    filename
    for profile in PROFILES
    for variant in VARIANTS
    for suffix in (asset_suffix(profile, variant),)
    for filename in (f'glf-secureboot-{suffix}.tar.gz',
                     f'release-{suffix}.json', f'build-{suffix}.json')
)


def validate_bundle(directory, repository):
    directory = Path(directory)
    common = None
    channels = {}
    urls = {}
    for profile in PROFILES:
        for variant in VARIANTS:
            suffix = asset_suffix(profile, variant)
            build = json.loads((directory / f'build-{suffix}.json').read_text())
            descriptor = json.loads((directory / f'release-{suffix}.json').read_text())
            identity = (build['branch'], build['commit'])
            if common is not None and identity != common:
                raise ValueError('Les quatre archives doivent partager commit et branche')
            common = identity
            if channels.setdefault(profile, build['channels']) != build['channels']:
                raise ValueError('Pins incompatibles dans le même profil')
            if build['profile'] != profile or build.get('kernelVariant', 'default') != variant:
                raise ValueError('Profil ou variante incohérents')
            if descriptor['version'] != 2 or descriptor['kernelVariant'] != variant or any(
                descriptor[key] != build[key] for key in ('profile', 'branch', 'commit')
            ):
                raise ValueError('Descripteur incompatible avec le build')
            archive = directory / f'glf-secureboot-{suffix}.tar.gz'
            with archive.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').digest()
            if descriptor['archiveHash'] != 'sha256-' + base64.b64encode(digest).decode():
                raise ValueError('Hash archive incorrect')
            urls[archive.name] = descriptor['url']

    tag = release_tag(*common, channels)
    base_url = f'https://github.com/{repository}/releases/download/{tag}'
    if any(url != f'{base_url}/{name}' for name, url in urls.items()):
        raise ValueError('URL incompatible avec la release commune')
    return tag


if __name__ == '__main__':
    print(validate_bundle(*sys.argv[1:]))
