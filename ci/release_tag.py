"""Identite d'une publication commune aux deux channels GLF."""
import hashlib
import json
import re
import sys
from pathlib import Path

from ci.channels import channel_info

PROFILES = ('current', 'testing')


def release_channels(lock):
    return {profile: channel_info(lock, profile) for profile in PROFILES}


def release_tag(branch, commit, channels):
    if not re.fullmatch('[a-f0-9]{40}', commit) or set(channels) != set(PROFILES):
        raise ValueError('Commit ou profils invalides')
    branch_hash = hashlib.sha256(branch.encode()).hexdigest()[:12]
    channels_hash = hashlib.sha256(json.dumps(
        channels, sort_keys=True, separators=(',', ':')
    ).encode()).hexdigest()
    return f'secureboot-bundle-{branch_hash}-{commit}-{channels_hash}'


if __name__ == '__main__':
    branch, commit, lock_path = sys.argv[1:]
    print(release_tag(branch, commit, release_channels(json.loads(Path(lock_path).read_text()))))
