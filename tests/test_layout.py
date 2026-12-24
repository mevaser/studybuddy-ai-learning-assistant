"""Inspect the original source without importing AWS clients or calling providers."""
import ast
import unittest
from pathlib import Path
from urllib.parse import unquote
import re

ROOT = Path(__file__).resolve().parents[1]


class LayoutTests(unittest.TestCase):
    def test_lambda_exports(self):
        handlers = list((ROOT / "backend/lambdas").glob("*/lambda_function.py"))
        self.assertEqual(len(handlers), 13)
        for path in handlers:
            with self.subTest(function=path.parent.name):
                tree = ast.parse(path.read_bytes())
                self.assertTrue(any(isinstance(node, ast.FunctionDef) for node in tree.body))

    def test_frontend_entry_points(self):
        for name in ("index", "pages-chat", "pages-teacher", "users-profile"):
            self.assertTrue((ROOT / "frontend" / (name + ".html")).is_file(), name)

    def test_readme_paths(self):
        for url in re.findall(r"\]\(([^)]+)\)", (ROOT / "README.md").read_text(encoding="utf8")):
            if not url.startswith(("https://", "#")):
                self.assertTrue((ROOT / unquote(url)).exists(), url)
