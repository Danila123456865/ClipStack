import tempfile
import unittest
from pathlib import Path

from storage import ClipStore


class ClipStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = ClipStore(Path(self.temp_dir.name) / "test.sqlite3")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_add_and_skip_consecutive_duplicate(self):
        first_id = self.store.add("hello")
        duplicate_id = self.store.add("hello")
        self.assertIsNotNone(first_id)
        self.assertIsNone(duplicate_id)
        self.assertEqual(len(self.store.list()), 1)

    def test_search_and_category_filter(self):
        self.store.add("print('hello')", "Code")
        self.store.add("https://example.com", "Link")
        self.assertEqual(len(self.store.list(query="hello")), 1)
        self.assertEqual(len(self.store.list(mode="category:Link")), 1)

    def test_favorite_and_delete(self):
        clip_id = self.store.add("important")
        self.store.set_favorite(clip_id, True)
        self.assertEqual(len(self.store.list(mode="favorites")), 1)
        self.store.delete(clip_id)
        self.assertEqual(self.store.list(), [])

    def test_clear(self):
        self.store.add("one")
        self.store.add("two")
        self.store.clear()
        self.assertEqual(self.store.list(), [])


if __name__ == "__main__":
    unittest.main()
