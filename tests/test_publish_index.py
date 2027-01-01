import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from ci import publish_index as p
from ci.publication_index import update_index
from ci.release_bundle import REQUIRED_ASSETS
from test_publication_index import NOW, entry
import test_release_bundle


class PublishIndexTests(unittest.TestCase):
    def setUp(self):
        fixture = test_release_bundle.ReleaseBundleTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        (self.work / 'dist').mkdir()
        (self.work / 'dist/release').symlink_to(fixture.root)
        (self.work / 'flake.lock').write_text('{}')
        self.channels = {profile: {'commit': char * 40} for profile, char in zip(('current', 'testing'), 'bc')}
        self.release = dict(tag_name=fixture.tag, draft=False, prerelease=False,
                            published_at=NOW.isoformat().replace('+00:00', 'Z'),
                            assets=[{'name': name} for name in REQUIRED_ASSETS])
        cwd = Path.cwd()
        os.chdir(self.work)
        self.addCleanup(os.chdir, cwd)
        self.patches = [
            patch.object(p, 'release_channels', return_value=self.channels),
            patch.object(p, 'read_index', return_value=(None, None)),
            patch.object(p, 'write_index', return_value='new-index'),
            patch.object(p, 'index_revision', return_value='new-index'),
            patch('ci.prune_releases.prune'),
            patch.object(p, 'api', return_value=self.release),
            patch.object(p, 'gh', side_effect=self.gh),
        ]
        self.channels_mock, self.read, self.write, self.revision, self.prune, self.api, self.command = [
            mock.start() for mock in self.patches]
        for mock in self.patches:
            self.addCleanup(mock.stop)

    def gh(self, *args, **kwargs):
        if args[:2] == ('release', 'download'):
            destination = Path(args[args.index('--dir') + 1])
            for name in REQUIRED_ASSETS + (('publication.json',) if (self.fixture.root / 'publication.json').exists() else ()):
                shutil.copyfile(self.fixture.root / name, destination / name)
        return ''

    def publish(self, needed=True):
        p.publish('fixture/repo', 'a' * 40, 10, needed, published_tag=self.fixture.tag if not needed else None)

    def independent_candidate(self):
        from ci.assemble_release import assemble
        for name in REQUIRED_ASSETS:
            if name.startswith('release-'):
                path = self.fixture.root / name
                descriptor = json.loads(path.read_text())
                descriptor['hash'] = descriptor['archiveHash']
                path.write_text(json.dumps(descriptor))
        tag, _ = assemble(self.fixture.root, None, 'fixture/repo', 'a' * 40, self.channels)
        self.fixture.tag = tag
        self.release['tag_name'] = tag
        self.release['assets'].append({'name': 'publication.json'})

    def test_independent_bundle_is_verified_and_indexed_with_publication_metadata(self):
        self.independent_candidate()
        self.publish()
        self.assertEqual(self.write.call_args.args[2]['latest'], self.fixture.tag)
        self.assertIn('publication.json', self.write.call_args.args[2]['publications'][0]['assets'])
        self.assertIn('dist/release/publication.json', self.command.call_args_list[0].args)
        create = self.command.call_args_list[0].args
        self.assertIn('--notes-file', create)
        self.assertNotIn('--notes', create)
        notes = Path(create[create.index('--notes-file') + 1]).read_text()
        self.assertIn('| Variante | Resultat | Commit de l’archive |', notes)
        for suffix in ('default', 'latest', 'testing-default', 'testing-latest'):
            self.assertIn(f'| {suffix} | Nouvelle archive | {"a" * 40} |', notes)

    def test_existing_independent_bundle_retries_without_upload(self):
        self.independent_candidate()
        self.publish(False)
        self.assertEqual(self.command.call_args_list[0].args[:2], ('release', 'download'))
        self.write.assert_called_once()

    def test_failed_or_retained_variant_never_announces_revision(self):
        self.independent_candidate()
        path = self.fixture.root / 'publication.json'
        publication = json.loads(path.read_text())
        publication['variants']['testing-latest']['status'] = 'retained'
        path.write_text(json.dumps(publication))
        with self.assertRaisesRegex(ValueError, 'variante en échec'):
            self.publish()
        self.command.assert_not_called()
        self.write.assert_not_called()
        self.prune.assert_not_called()

    def test_verify_remote_assets_before_index_and_cleanup(self):
        events = []
        self.command.side_effect = lambda *a, **k: (events.append(a[:2]), self.gh(*a, **k))[1]
        self.read.side_effect = lambda *a: (events.append('read'), (None, None))[1]
        self.write.side_effect = lambda *a: (events.append('write'), 'new-index')[1]
        self.prune.side_effect = lambda *a: events.append('prune')
        self.publish()
        self.assertEqual(events, [('release', 'create'), ('release', 'edit'), ('release', 'download'), 'read', 'write', ('release', 'edit'), 'prune'])
        create = self.command.call_args_list[0].args
        self.assertIn('--draft', create)
        self.assertIn('--latest=false', create)
        self.assertEqual(len([arg for arg in create if arg.startswith('dist/release/')]), 12)
        index = self.write.call_args.args[2]
        self.assertEqual(index['latest'], self.fixture.tag)
        self.assertEqual(len(index['publications'][0]['assets']), 12)

    def test_missing_local_variant_stops_before_api_mutations(self):
        (self.fixture.root / 'glf-secureboot-testing-latest.tar.gz').unlink()
        with self.assertRaises(FileNotFoundError):
            self.publish()
        self.command.assert_not_called()
        self.write.assert_not_called()
        self.prune.assert_not_called()

    def test_failed_publication_never_changes_index(self):
        for failed_command in ('create', 'edit', 'download'):
            with self.subTest(command=failed_command):
                def fail(*args, **kwargs):
                    if args[:2] == ('release', failed_command):
                        raise subprocess.CalledProcessError(1, args)
                    return self.gh(*args, **kwargs)
                self.command.side_effect = fail
                with self.assertRaises(subprocess.CalledProcessError):
                    self.publish()
                self.read.assert_not_called()
                self.write.assert_not_called()
                self.prune.assert_not_called()

    def test_corrupt_remote_archive_preserves_index(self):
        def corrupt(*args, **kwargs):
            self.gh(*args, **kwargs)
            if args[:2] == ('release', 'download'):
                (Path(args[args.index('--dir') + 1]) / 'glf-secureboot-latest.tar.gz').write_bytes(b'broken')
            return ''
        self.command.side_effect = corrupt
        with self.assertRaisesRegex(ValueError, 'Hash archive'):
            self.publish()
        self.read.assert_not_called()
        self.prune.assert_not_called()

    def test_incomplete_or_draft_remote_release_preserves_index(self):
        for change in ({'assets': self.release['assets'][:-1]}, {'draft': True}, {'prerelease': True}):
            self.api.return_value = self.release | change
            with self.assertRaises(ValueError):
                self.publish(False)
            self.write.assert_not_called()
            self.prune.assert_not_called()

    def test_existing_release_repairs_failed_index_update_without_reupload(self):
        self.publish(False)
        self.assertEqual([call.args[:2] for call in self.command.call_args_list], [('release', 'download'), ('release', 'edit')])
        self.write.assert_called_once()
        self.prune.assert_called_once()

    def test_index_conflict_never_runs_cleanup(self):
        self.write.side_effect = subprocess.CalledProcessError(1, 'non-fast-forward')
        with self.assertRaises(subprocess.CalledProcessError):
            self.publish()
        self.prune.assert_not_called()

    def test_failed_index_visibility_never_runs_cleanup(self):
        self.revision.return_value = 'concurrent-index'
        with self.assertRaisesRegex(ValueError, 'concurremment'):
            self.publish()
        self.prune.assert_not_called()

    def test_old_pipeline_never_moves_legacy_latest_backwards(self):
        newer = entry(20)
        self.read.return_value = ('previous-index', update_index(None, newer, NOW))
        self.publish()
        self.assertEqual(self.write.call_args.args[2]['latest'], newer['tag'])
        self.assertEqual(self.command.call_args.args,
                         ('release', 'edit', newer['tag'], '--repo', 'fixture/repo', '--latest'))

    def test_legacy_label_failure_keeps_verified_index_and_prevents_cleanup(self):
        def fail(*args, **kwargs):
            if '--latest' in args:
                raise subprocess.CalledProcessError(1, args)
            return self.gh(*args, **kwargs)
        self.command.side_effect = fail
        with self.assertRaises(subprocess.CalledProcessError):
            self.publish()
        self.write.assert_called_once()
        self.prune.assert_not_called()

    def test_idempotent_retry_retries_cleanup_without_new_commit(self):
        self.publish(False)
        index = self.write.call_args.args[2]
        self.read.return_value = ('new-index', index)
        self.write.reset_mock()
        self.publish(False)
        self.write.assert_not_called()
        self.prune.assert_called()


class GitIndexTests(unittest.TestCase):
    def test_orphan_branch_contains_only_index_and_flake(self):
        index = update_index(None, entry(1), NOW)
        with patch.object(p, 'api', side_effect=[{'sha': 'tree'}, {'sha': 'commit'}, {}, {}]) as api:
            self.assertEqual(p.write_index('fixture/repo', None, index), 'commit')
        self.assertEqual({item['path'] for item in api.call_args_list[0].args[2]['tree']}, {'index.json', 'flake.nix'})
        self.assertNotIn('base_tree', api.call_args_list[0].args[2])
        self.assertEqual(api.call_args_list[1].args[2]['parents'], [])
        self.assertEqual(api.call_args_list[3].args[2], {'ref': 'refs/heads/publish', 'sha': 'commit'})

    def test_update_is_non_forced_child_of_exact_read_revision(self):
        index = update_index(None, entry(1), NOW)
        with patch.object(p, 'api', side_effect=[{'sha': 'tree'}, {'sha': 'new'}, {}, {}]) as api:
            p.write_index('fixture/repo', 'old', index)
        self.assertEqual(api.call_args_list[1].args[2]['parents'], ['old'])
        self.assertEqual(api.call_args.args[1:], ('git/refs/heads/publish', {'sha': 'new', 'force': False}, 'PATCH'))

    def test_exact_index_commit_is_validated_before_reference_update(self):
        index = update_index(None, entry(1), NOW)
        with patch.dict(os.environ, GITHUB_RUN_ID='42'), \
             patch.object(p, 'api', side_effect=[{'sha': 'tree'}, {'sha': 'new'}, {}, {}]) as api:
            p.write_index('fixture/repo', 'old', index)
        self.assertEqual([call.args[1] for call in api.call_args_list], [
            'git/trees', 'git/commits', 'statuses/new', 'git/refs/heads/publish'])
        self.assertEqual(api.call_args_list[2].args[2], {
            'state': 'success', 'context': 'publish-index-verified',
            'description': 'Artefacts publiés et index vérifiés',
            'target_url': 'https://github.com/fixture/repo/actions/runs/42',
        })

    def test_status_failure_never_updates_publish_reference(self):
        index = update_index(None, entry(1), NOW)
        with patch.object(p, 'api', side_effect=[
            {'sha': 'tree'}, {'sha': 'new'}, subprocess.CalledProcessError(1, 'gh'),
        ]) as api:
            with self.assertRaises(subprocess.CalledProcessError):
                p.write_index('fixture/repo', 'old', index)
        self.assertEqual(api.call_count, 3)
        self.assertFalse(any(call.args[1].startswith('git/refs') for call in api.call_args_list))

    def test_missing_branch_is_distinguished_from_api_failure(self):
        with patch.object(p, 'api', return_value=[]):
            self.assertEqual(p.read_index('fixture/repo'), (None, None))
        with patch.object(p, 'api', side_effect=subprocess.CalledProcessError(1, 'gh')):
            with self.assertRaises(subprocess.CalledProcessError):
                p.read_index('fixture/repo')

    def test_index_is_read_at_exact_branch_snapshot(self):
        index = update_index(None, entry(1), NOW)
        with patch.object(p, 'api', side_effect=[
            [{'ref': 'refs/heads/publish', 'object': {'sha': 'snapshot'}}],
            {'content': base64.b64encode(json.dumps(index).encode()).decode()},
        ]) as api:
            self.assertEqual(p.read_index('fixture/repo'), ('snapshot', index))
        self.assertEqual(api.call_args.args[1], 'contents/index.json?ref=snapshot')
