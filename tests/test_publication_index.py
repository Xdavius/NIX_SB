from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from ci.publication_index import render_flake, update_index, validate_index
from ci.release_bundle import REQUIRED_ASSETS
from ci.release_tag import release_tag

NOW = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)


def entry(sequence, age=0, commit=None, channels=None):
    commit = commit or f'{sequence:040x}'
    channels = channels or {'current': {}, 'testing': {}}
    return dict(commit=commit, tag=release_tag('main', commit, channels), sequence=sequence,
                publishedAt=(NOW - timedelta(hours=age)).isoformat().replace('+00:00', 'Z'),
                assets={name: 'a' * 64 for name in REQUIRED_ASSETS})


class PublicationIndexTests(unittest.TestCase):
    def test_all_publications_within_168_hours_including_same_day(self):
        index = None
        for number in range(1, 30):
            index = update_index(index, entry(number, age=30-number), NOW)
        self.assertEqual(len(index['publications']), 29)
        self.assertEqual(index['latest'], entry(29)['tag'])

    def test_sliding_window_boundary(self):
        index = update_index(None, entry(1, age=168.001), NOW)
        index = update_index(index, entry(2, age=168), NOW)
        index = update_index(index, entry(3, age=167.999), NOW)
        self.assertEqual({e['sequence'] for e in index['publications']}, {2, 3})

    def test_latest_survives_without_publication_for_more_than_a_week(self):
        old = entry(10, age=300)
        index = update_index(None, old, NOW)
        self.assertEqual(index['publications'], [old])
        self.assertEqual(update_index(index, old, NOW), index)

    def test_delayed_old_pipeline_does_not_replace_newer_publication(self):
        index = update_index(None, entry(10, age=1), NOW)
        index = update_index(index, entry(5), NOW)
        self.assertEqual(index['latest'], entry(10)['tag'])
        self.assertEqual(len(index['publications']), 2)

    def test_very_old_pipeline_cannot_remove_last_good_revision(self):
        index = update_index(None, entry(10, age=300), NOW)
        index = update_index(index, entry(5, age=400), NOW)
        self.assertEqual([e['sequence'] for e in index['publications']], [10])

    def test_multiple_publications_for_same_source_commit(self):
        first = entry(1, commit='a' * 40)
        second = entry(2, commit='a' * 40, channels={'current': {'rev': 'b'}, 'testing': {}})
        index = update_index(update_index(None, first, NOW), second, NOW)
        self.assertEqual(len(index['publications']), 2)

    def test_idempotent_retry_does_not_extend_retention(self):
        original = entry(10, age=24)
        index = update_index(None, original, NOW)
        self.assertEqual(update_index(index, original, NOW), index)
        with self.assertRaisesRegex(ValueError, 'immuable'):
            update_index(index, original | {'publishedAt': NOW.isoformat()}, NOW)

    def test_corrupt_index_fails_closed(self):
        index = update_index(None, entry(1), NOW)
        for change in ({'version': 2}, {'latest': 'unknown'}, {'publications': []}):
            with self.assertRaises(ValueError):
                validate_index(index | change)

    @unittest.skipUnless(shutil.which('nix-instantiate'), 'Nix requis')
    def test_generated_flake_contains_only_immutable_inputs(self):
        index = update_index(None, entry(1), NOW)
        with tempfile.TemporaryDirectory() as temporary:
            flake = Path(temporary) / 'flake.nix'
            flake.write_text(render_flake(index, 'fixture/repo'))
            result = subprocess.run(['nix-instantiate', '--eval', '--strict', '--json', '--expr',
                                     f'(import {flake}).inputs'], check=True, capture_output=True, text=True)
        inputs = json.loads(result.stdout)
        self.assertEqual(len(inputs), 9)
        self.assertIn('rev=' + entry(1)['commit'], inputs['nix-sb-source']['url'])
        for name, metadata in inputs.items():
            if name != 'nix-sb-source':
                self.assertIn('/download/' + entry(1)['tag'] + '/', metadata['url'])
                self.assertFalse(metadata['flake'])
        self.assertNotIn('/latest', render_flake(index, 'fixture/repo'))
