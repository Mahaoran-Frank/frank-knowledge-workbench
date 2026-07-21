import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app
from wiki_links import extract_wiki_link_targets, wiki_link_key


class WorkbenchApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_files_can_be_listed_and_opened(self):
        response = self.client.get("/api/files")
        self.assertEqual(response.status_code, 200)
        files = response.json()["files"]
        self.assertGreater(len(files), 0)

        first = files[0]
        collection, filename = first["id"].split(":", 1)
        opened = self.client.get(f"/api/files/{collection}/{filename}")
        self.assertEqual(opened.status_code, 200)
        self.assertEqual(opened.json()["name"], filename)
        self.assertTrue(opened.json()["markdown"])

    def test_invalid_collection_is_rejected(self):
        response = self.client.get("/api/files/private/test.md")
        self.assertEqual(response.status_code, 404)

    def test_settings_never_return_the_key(self):
        response = self.client.get("/api/settings")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("gemini_configured", payload)
        self.assertNotIn("api_key", payload)

    def test_wiki_link_parser_supports_aliases_and_headings(self):
        markdown = "关联 [[目标笔记]]、[[目标笔记#章节]] 和 [[另一篇.md|显示名称]]。"
        self.assertEqual(
            extract_wiki_link_targets(markdown),
            ["目标笔记", "目标笔记", "另一篇.md"],
        )
        self.assertEqual(wiki_link_key("目录/目标笔记.md"), "目标笔记")

    def test_backlinks_are_returned_for_the_open_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            sources = root / "sources"
            notes = root / "notes"
            sources.mkdir()
            notes.mkdir()
            (notes / "目标笔记.md").write_text("# 目标笔记\n", encoding="utf-8")
            (sources / "来源一.md").write_text(
                "参见 [[目标笔记]]，再次参见 [[目标笔记|别名]]。\n",
                encoding="utf-8",
            )
            (notes / "无关笔记.md").write_text("参见 [[其他笔记]]。\n", encoding="utf-8")

            with patch.dict("api.COLLECTIONS", {"sources": sources, "notes": notes}, clear=True):
                response = self.client.get("/api/files/notes/目标笔记.md/backlinks")

            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                response.json()["backlinks"],
                [
                    {
                        "id": "sources:来源一.md",
                        "name": "来源一.md",
                        "group": "sources",
                        "updated_at": response.json()["backlinks"][0]["updated_at"],
                        "count": 2,
                    }
                ],
            )


if __name__ == "__main__":
    unittest.main()
