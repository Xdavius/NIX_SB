"""Détection depuis l'index publié, sans alias Latest ni appels réels."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from ci.release_needed import find_publication, main
from ci.release_bundle import REQUIRED_ASSETS
from ci.publication_index import update_index
from test_publication_index import NOW, entry


class ReleaseNeededTests(unittest.TestCase):
    def setUp(self):
        self.item = entry(10) | {'channels': {'current': {}, 'testing': {}}}
        self.index = update_index(None, self.item, NOW)
        self.release = dict(tag_name=self.item['tag'], draft=False, prerelease=False,
                            assets=[{'name': name} for name in REQUIRED_ASSETS])
        gh = patch('ci.release_needed.gh', return_value='[]')
        self.command = gh.start()
        self.addCleanup(gh.stop)

    def test_existing_verified_candidate_is_reused_by_exact_tag(self):
        with patch('ci.release_needed.read_index', return_value=('snapshot', self.index)), \
             patch('ci.release_needed.api', return_value=self.release) as api:
            self.assertEqual(find_publication('fixture/repo', self.item['commit'], self.item['channels']), self.item['tag'])
        self.assertEqual(api.call_args.args[1], 'releases/tags/' + self.item['tag'])

    def test_new_source_or_channels_require_build(self):
        with patch('ci.release_needed.read_index', return_value=('snapshot', self.index)):
            self.assertIsNone(find_publication('fixture/repo', 'f' * 40, self.item['channels']))
            self.assertIsNone(find_publication('fixture/repo', self.item['commit'], {'different': {}}))

    def test_bootstrap_without_publish_requires_build(self):
        with patch('ci.release_needed.read_index', return_value=(None, None)):
            self.assertIsNone(find_publication('fixture/repo', self.item['commit'], self.item['channels']))

    def test_complete_unindexed_publication_repairs_index_without_rebuild(self):
        release = self.release | {'assets': self.release['assets'] + [{'name': 'publication.json'}]}
        publication = {'version': 1, 'target': {'commit': self.item['commit'], 'channels': self.item['channels']},
                       'variants': {suffix: {'status': 'updated'} for suffix in
                                    ('default', 'latest', 'testing-default', 'testing-latest')}}
        self.command.side_effect = [json.dumps([[release]]), json.dumps(publication)]
        with patch('ci.release_needed.read_index', return_value=(None, None)):
            self.assertEqual(find_publication('fixture/repo', self.item['commit'], self.item['channels']), self.item['tag'])
        self.assertNotIn('/latest', str(self.command.call_args_list))

    def test_partial_unindexed_publication_requires_new_attempt(self):
        release = self.release | {'assets': self.release['assets'] + [{'name': 'publication.json'}]}
        publication = {'version': 1, 'target': {'commit': self.item['commit'], 'channels': self.item['channels']},
                       'variants': {'default': {'status': 'retained'}}}
        self.command.side_effect = [json.dumps([[release]]), json.dumps(publication)]
        with patch('ci.release_needed.read_index', return_value=(None, None)):
            self.assertIsNone(find_publication('fixture/repo', self.item['commit'], self.item['channels']))

    def test_missing_draft_or_incomplete_indexed_release_fails_closed(self):
        for change in ({'draft': True}, {'prerelease': True}, {'assets': []}):
            with patch('ci.release_needed.read_index', return_value=('snapshot', self.index)), \
                 patch('ci.release_needed.api', return_value=self.release | change):
                with self.assertRaises(ValueError):
                    find_publication('fixture/repo', self.item['commit'], self.item['channels'])
        with patch('ci.release_needed.read_index', side_effect=subprocess.CalledProcessError(1, 'gh')):
            with self.assertRaises(subprocess.CalledProcessError):
                find_publication('fixture/repo', self.item['commit'], self.item['channels'])

    def test_main_outputs_exact_tag_and_non_main_never_resolves_publish(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'flake.lock').write_text('{}')
            previous = Path.cwd()
            os.chdir(root)
            try:
                for branch, tag in [('main', self.item['tag']), ('feature', None)]:
                    output = root / 'output'
                    output.write_text('')
                    with patch.dict(os.environ, GITHUB_REF_NAME=branch, GITHUB_REPOSITORY='fixture/repo',
                                    GITHUB_SHA=self.item['commit'], GITHUB_OUTPUT=str(output)), \
                         patch('ci.release_needed.release_channels', return_value=self.item['channels']), \
                         patch('ci.release_needed.find_publication', return_value=tag) as find:
                        main()
                    self.assertEqual(output.read_text(), 'needed=' + ('false' if tag else 'true') + '\ntag=' + (tag or '') + '\n')
                    if branch != 'main':
                        find.assert_not_called()
            finally:
                os.chdir(previous)
