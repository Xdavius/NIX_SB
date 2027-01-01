import json
import subprocess
import unittest
from unittest.mock import patch

from ci.prune_releases import obsolete_releases, prune
from ci.publication_index import update_index
from test_publication_index import NOW, entry


def release(item, **extra):
    return dict(tag_name=item['tag'], draft=False, published_at=item['publishedAt'], **extra)


class PruneReleasesTests(unittest.TestCase):
    def test_time_window_instead_of_fixed_release_count(self):
        items = [entry(n, age=n) for n in range(1, 31)]
        index = None
        for item in items:
            index = update_index(index, item, NOW)
        self.assertEqual(obsolete_releases([release(item) for item in items], index, NOW), [])

    def test_only_expired_unreferenced_releases_deleted(self):
        old, current, boundary = entry(1, age=169), entry(2), entry(3, age=168)
        index = update_index(None, current, NOW)
        self.assertEqual(obsolete_releases([release(item) for item in (old, current, boundary)], index, NOW), [old['tag']])

    def test_last_functional_release_is_protected_even_when_expired(self):
        old = entry(10, age=300)
        index = update_index(None, old, NOW)
        self.assertEqual(obsolete_releases([release(old)], index, NOW), [])

    def test_drafts_and_unrelated_releases_untouched(self):
        current = entry(10)
        index = update_index(None, current, NOW)
        releases = [release(current), release(entry(1, age=200), prerelease=False)]
        releases[1]['draft'] = True
        releases += [release(entry(2, age=200)) | {'tag_name': 'another-product'}]
        self.assertEqual(obsolete_releases(releases, index, NOW), [])

    def test_missing_indexed_release_fails_closed(self):
        with self.assertRaisesRegex(ValueError, 'absente'):
            obsolete_releases([], update_index(None, entry(1), NOW), NOW)

    def test_legacy_releases_expire_by_time(self):
        current = entry(10)
        index = update_index(None, current, NOW)
        old = release(entry(1, age=200)) | {'tag_name': 'secureboot-testing-' + 'a'*12 + '-' + 'b'*40}
        self.assertEqual(obsolete_releases([release(current), old], index, NOW), [old['tag_name']])

    def test_cleanup_retries_after_previous_partial_failure(self):
        current = entry(10)
        index = update_index(None, current, NOW)
        releases = [release(current), release(entry(1, age=200)), release(entry(2, age=201))]
        with patch('ci.publish_index.gh', return_value=json.dumps([releases[:1], releases[1:]])) as gh, \
             patch('ci.publish_index.index_revision', return_value='revision'):
            prune('fixture/repo', index, 'revision', NOW)
        self.assertEqual(gh.call_count, 3)
        self.assertEqual(gh.call_args.args[:2], ('release', 'delete'))
        self.assertIn('--cleanup-tag', gh.call_args.args)

    def test_changed_index_prevents_deletion(self):
        current = entry(10)
        releases = [release(current), release(entry(1, age=200))]
        with patch('ci.publish_index.gh', return_value=json.dumps([releases])) as gh, \
             patch('ci.publish_index.index_revision', return_value='newer'):
            with self.assertRaisesRegex(ValueError, 'concurremment'):
                prune('fixture/repo', update_index(None, current, NOW), 'old', NOW)
        self.assertEqual(gh.call_count, 1)

    def test_api_failure_prevents_deletion(self):
        with patch('ci.publish_index.gh', side_effect=subprocess.CalledProcessError(1, 'gh')) as gh:
            with self.assertRaises(subprocess.CalledProcessError):
                prune('fixture/repo', update_index(None, entry(1), NOW), 'revision', NOW)
        self.assertEqual(gh.call_count, 1)
