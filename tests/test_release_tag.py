"""Les deux channels mouvants déterminent l'identité de la release."""
import unittest

from ci.release_tag import release_tag


class ReleaseTagTests(unittest.TestCase):
    def setUp(self):
        self.branch = 'main'
        self.commit = 'a' * 40
        self.channels = {'current': {'commit': 'b' * 40},
                         'testing': {'commit': 'c' * 40}}
        self.tag = release_tag(self.branch, self.commit, self.channels)

    def test_stable_independent_of_key_order(self):
        other = dict(reversed(list(self.channels.items())))
        self.assertEqual(self.tag, release_tag(self.branch, self.commit, other))

    def test_each_source_change_has_its_own_release(self):
        self.assertNotEqual(self.tag, release_tag('other', self.commit, self.channels))
        self.assertNotEqual(self.tag, release_tag(self.branch, 'd' * 40, self.channels))
        for profile in self.channels:
            other = {**self.channels, profile: {'commit': 'e' * 40}}
            self.assertNotEqual(self.tag, release_tag(self.branch, self.commit, other))

    def test_both_channels_required(self):
        with self.assertRaises(ValueError):
            release_tag(self.branch, self.commit, {'current': self.channels['current']})

    def test_invalid_commit_rejected(self):
        with self.assertRaises(ValueError):
            release_tag(self.branch, 'invalid', self.channels)
