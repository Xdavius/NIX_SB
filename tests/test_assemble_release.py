"""Partial publication keeps complete old variants and never masks corruption."""
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from ci.assemble_release import assemble, files_for, main
from ci.release_bundle import PROFILES, VARIANTS, asset_suffix, validate_bundle
from ci.release_tag import release_tag


class AssembleReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.old = self.root / 'old'
        self.new = self.root / 'new'
        self.old.mkdir()
        self.new.mkdir()
        self.old_channels = {p: {'commit': c * 40} for p, c in zip(PROFILES, 'bd')}
        self.channels = {p: {'commit': c * 40} for p, c in zip(PROFILES, 'ef')}
        self.old_tag = release_tag('main', 'a' * 40, self.old_channels)
        for p in PROFILES:
            for v in VARIANTS:
                self.variant(self.old, p, v, 'a' * 40, self.old_channels, self.old_tag)
        self.assertEqual(validate_bundle(self.old, 'fixture/repo'), self.old_tag)

    def variant(self, directory, profile, variant, commit, channels, tag=None):
        suffix = asset_suffix(profile, variant)
        archive, descriptor, build = files_for(suffix)
        content = (suffix + commit).encode()
        (directory / archive).write_bytes(content)
        data = dict(profile=profile, branch='main', commit=commit, kernelVariant=variant)
        digest = 'sha256-' + base64.b64encode(hashlib.sha256(content).digest()).decode()
        (directory / descriptor).write_text(json.dumps(dict(data, version=2, hash=digest, archiveHash=digest,
            url=f'https://github.com/fixture/repo/releases/download/{tag}/{archive}')))
        (directory / build).write_text(json.dumps(dict(data, channels=channels[profile])))

    def fresh(self, exclude=('testing', 'latest')):
        for p in PROFILES:
            for v in VARIANTS:
                if (p, v) != exclude:
                    self.variant(self.new, p, v, 'c' * 40, self.channels)

    def assemble(self):
        return assemble(self.new, self.old, 'fixture/repo', 'c' * 40, self.channels, self.old_tag)

    def test_partial_release_preserves_bytes_and_provenance(self):
        self.fresh()
        tag, publication = self.assemble()
        self.assertEqual(validate_bundle(self.new, 'fixture/repo'), tag)
        for name in ('glf-secureboot-testing-latest.tar.gz', 'build-testing-latest.json'):
            self.assertEqual((self.new / name).read_bytes(), (self.old / name).read_bytes())
        retained = publication['variants']['testing-latest']
        self.assertEqual(retained, dict(status='retained', commit='a' * 40, previousTag=self.old_tag))
        descriptor = json.loads((self.new / 'release-testing-latest.json').read_text())
        self.assertIn(tag, descriptor['url'])
        self.assertEqual(descriptor['commit'], 'a' * 40)
        # A self-contained publication survives deletion of the previous release.
        shutil.rmtree(self.old)
        self.assertEqual(validate_bundle(self.new, 'fixture/repo'), tag)

    def test_failed_stable_variant_does_not_block_testing(self):
        self.fresh(('current', 'default'))
        _, publication = self.assemble()
        self.assertEqual(publication['variants']['default']['status'], 'retained')
        self.assertEqual(publication['variants']['testing-latest']['status'], 'updated')

    def test_bootstrap_with_four_successful_variants(self):
        self.fresh(None)
        tag, publication = assemble(self.new, None, 'fixture/repo', 'c' * 40, self.channels)
        self.assertEqual(validate_bundle(self.new, 'fixture/repo'), tag)
        self.assertTrue(all(v['status'] == 'updated' for v in publication['variants'].values()))

    def test_partial_bootstrap_without_previous_archive_fails(self):
        self.fresh()
        with self.assertRaisesRegex(ValueError, 'precedente'):
            assemble(self.new, None, 'fixture/repo', 'c' * 40, self.channels)

    def test_corrupt_fresh_archive_never_falls_back(self):
        self.fresh()
        (self.new / 'glf-secureboot-default.tar.gz').write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'Hash archive'):
            self.assemble()

    def test_incomplete_fresh_artifact_never_falls_back(self):
        self.fresh()
        (self.new / 'build-default.json').unlink()
        with self.assertRaisesRegex(ValueError, 'incomplet'):
            self.assemble()

    def test_wrong_candidate_never_published(self):
        self.fresh()
        for filename, key, value in [('build-default.json', 'commit', '9' * 40),
                                      ('build-default.json', 'channels', {'commit': '9' * 40})]:
            path = self.new / filename
            old = path.read_text()
            path.write_text(json.dumps(json.loads(old) | {key: value}))
            with self.assertRaisesRegex(ValueError, 'candidat'):
                self.assemble()
            path.write_text(old)

    def test_all_failed_leaves_latest_untouched(self):
        with patch('ci.assemble_release.Path', side_effect=lambda p: self.new if p == 'dist/release' else Path(p)), \
             patch.dict(os.environ, GITHUB_REPOSITORY='fixture/repo'), \
             patch('ci.assemble_release.subprocess.run') as run:
            main()
        run.assert_not_called()

    def test_partial_pipeline_downloads_previous_archives_and_reports_retention(self):
        self.fresh()
        work = self.root / 'work'
        (work / 'dist').mkdir(parents=True)
        (work / 'dist/release').symlink_to(self.new, target_is_directory=True)
        (work / 'flake.lock').write_text('{}')
        summary = work / 'summary.md'
        calls = []
        def run(command, **kwargs):
            calls.append(command)
            if command[:2] == ['gh', 'api']:
                release = dict(tag_name=self.old_tag, draft=False, prerelease=False,
                               assets=[{'name': p.name} for p in self.old.iterdir()])
                return subprocess.CompletedProcess(command, 0, json.dumps(release))
            self.assertEqual(command[:3], ['gh', 'release', 'download'])
            destination = Path(command[command.index('--dir') + 1])
            for path in self.old.iterdir():
                shutil.copyfile(path, destination / path.name)
            return subprocess.CompletedProcess(command, 0)
        cwd = Path.cwd()
        try:
            os.chdir(work)
            with patch.dict(os.environ, GITHUB_REPOSITORY='fixture/repo', GITHUB_SHA='c' * 40,
                            GITHUB_STEP_SUMMARY=str(summary)), \
                 patch('ci.assemble_release.release_channels', return_value=self.channels), \
                 patch('ci.assemble_release.subprocess.run', side_effect=run):
                main()
        finally:
            os.chdir(cwd)
        self.assertEqual(len(calls), 2)
        self.assertIn('testing-latest | Archive precedente conservee', summary.read_text())
        self.assertIn('Nouvelle archive', (work / 'dist/release-notes.md').read_text())
        self.assertEqual(json.loads((self.new / 'publication.json').read_text())['variants']['testing-latest']['status'], 'retained')

    @unittest.skipUnless(shutil.which('jq'), 'jq required')
    def test_repeated_partial_publication_is_not_mutated(self):
        self.fresh()
        tag, _ = self.assemble()
        work = self.root / 'work'
        (work / 'dist').mkdir(parents=True)
        repo = Path(__file__).resolve().parents[1]
        (work / 'ci').symlink_to(repo / 'ci', target_is_directory=True)
        (work / 'dist/release').symlink_to(self.new, target_is_directory=True)
        (work / 'dist/release-notes.md').write_text('Retained testing/latest')
        mock = work / 'gh'
        release = {'tag_name': tag, 'draft': False,
                   'assets': [{'name': p.name} for p in self.new.iterdir()]}
        mock.write_text(f'#!{sys.executable}\nimport sys\nassert sys.argv[1] == "api"\nprint({json.dumps([[release]])!r})\n')
        mock.chmod(0o755)
        result = subprocess.run(['bash', str(repo / 'ci/publish-release.sh')], cwd=work,
            env={**os.environ, 'GITHUB_REPOSITORY': 'fixture/repo', 'GITHUB_SHA': 'c' * 40,
                 'PATH': str(work) + ':' + os.environ['PATH']}, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('deja publiees', result.stdout)
