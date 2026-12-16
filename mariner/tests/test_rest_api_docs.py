import pathlib
import unittest

from mariner.server.app import app


DOCS_PATH: pathlib.Path = (
    pathlib.Path(__file__).resolve().parents[2] / "docs" / "rest-api.rst"
)


@unittest.skipUnless(DOCS_PATH.is_file(), "the docs are not in this checkout")
class RestApiDocsTest(unittest.TestCase):
    """docs/rest-api.rst has a section titled "<METHOD> <path>" per endpoint."""

    def test_every_api_endpoint_is_documented(self) -> None:
        docs = DOCS_PATH.read_text(encoding="utf-8")
        for rule in app.url_map.iter_rules():
            if not rule.rule.startswith("/api/"):
                continue
            for method in sorted((rule.methods or set()) - {"HEAD", "OPTIONS"}):
                heading = f"{method} {rule.rule}"
                with self.subTest(heading):
                    self.assertTrue(
                        f"\n{heading}\n" in docs,
                        f"{heading} has no section in {DOCS_PATH.name}",
                    )
