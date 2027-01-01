"""Exercer le vrai verrouillage Nix sur deux dépôts Git locaux, sans réseau."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from ci.publication_index import render_flake, update_index
from ci.release_bundle import REQUIRED_ASSETS
from test_publication_index import NOW, entry


@unittest.skipUnless(os.environ.get('GLF_TEST_NIXPKGS') and shutil.which('nix'),
                     'Exécuter dans le shell CI Nix (accès au store requis)')
class PublicationFlakeTests(unittest.TestCase):
    def run_command(self, *args):
        result = subprocess.run(args, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def git(self, directory, *args):
        return self.run_command('git', '-C', str(directory), '-c', 'user.name=GLF fixture',
                                '-c', 'user.email=fixture@example.invalid', *args)

    def commit(self, directory):
        self.git(directory, 'add', '.')
        self.git(directory, 'commit', '-m', 'fixture')
        return self.git(directory, 'rev-parse', 'HEAD')

    def test_native_flake_keeps_published_source_until_index_advance(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, published, consumer = (root / name for name in ('source', 'published', 'consumer'))
            for directory in (source, published, consumer):
                directory.mkdir()
            self.git(source, 'init', '--initial-branch=main')
            self.git(published, 'init', '--initial-branch=publish')
            (source / 'marker').write_text('published A')
            sha_a = self.commit(source)
            first = entry(1, commit=sha_a)
            index = update_index(None, first, NOW)

            def announce(index):
                current = next(item for item in index['publications'] if item['tag'] == index['latest'])
                assets = root / current['tag']
                assets.mkdir()
                for name in REQUIRED_ASSETS:
                    (assets / name).write_text(json.dumps({'commit': current['commit'], 'asset': name}))
                flake = render_flake(index, 'fixture/repo')
                flake = flake.replace('git+https://github.com/fixture/repo.git', 'git+file://' + str(source))
                flake = flake.replace('https://github.com/fixture/repo/releases/download/' + current['tag'],
                                      'file://' + str(assets))
                (published / 'flake.nix').write_text(flake)
                (published / 'index.json').write_text(json.dumps(index))
                return self.commit(published)

            revision_a = announce(index)
            # main advances before artifacts are available; publish stays on A.
            (source / 'marker').write_text('published B')
            sha_b = self.commit(source)
            (consumer / 'flake.nix').write_text('''{
              inputs.publications.url = "git+file://PUBLISHED?ref=publish";
              inputs.nix-sb-source.follows = "publications/nix-sb-source";
              inputs.nix-sb-source.flake = false;
              inputs.nix-sb-default-release.follows = "publications/nix-sb-default-release";
              inputs.nix-sb-default-release.flake = false;
              outputs = { publications, nix-sb-source, nix-sb-default-release, ... }: {
                compatibility = {
                  source = nix-sb-source.rev;
                  metadata = builtins.fromJSON (builtins.readFile nix-sb-default-release);
                };
                selection = {
                  source = publications.inputs.nix-sb-source.rev;
                  index = publications.rev;
                  marker = builtins.readFile (publications.inputs.nix-sb-source + "/marker");
                  metadata = builtins.fromJSON (builtins.readFile publications.inputs.nix-sb-default-release);
                };
              };
            }'''.replace('PUBLISHED', str(published)))
            reference = 'path:' + str(consumer)
            def selection():
                return json.loads(self.run_command('nix', 'eval', '--json', reference + '#selection'))
            selected = selection()
            self.assertEqual(selected['source'], sha_a)
            self.assertEqual(selected['index'], revision_a)
            self.assertEqual(selected['marker'], 'published A')
            self.assertEqual(selected['metadata']['commit'], sha_a)
            index = update_index(index, entry(2, commit=sha_b), NOW)
            revision_b = announce(index)
            self.assertEqual(selection(), selected)  # Existing lock remains usable.
            self.run_command('nix', 'flake', 'update', 'publications', '--flake', reference)
            selected = selection()
            self.assertEqual(selected['source'], sha_b)
            self.assertEqual(selected['index'], revision_b)
            self.assertEqual(selected['metadata']['commit'], sha_b)
            self.assertEqual(selected['marker'], 'published B')
            # Old installed resolvers can still override the compatibility
            # paths. The actual consumer remains on the coherent publication B.
            arguments = ['--override-input', 'nix-sb-source',
                         f'git+file://{source}?ref=main&rev={sha_a}',
                         '--override-input', 'nix-sb-default-release',
                         f'file+file://{root / first["tag"]}/release-default.json']
            compatibility = json.loads(self.run_command('nix', 'eval', '--json', reference + '#compatibility', *arguments))
            self.assertEqual(compatibility['source'], sha_a)
            self.assertEqual(compatibility['metadata']['commit'], sha_a)
            self.assertEqual(selection(), selected)
