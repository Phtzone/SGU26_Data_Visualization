"""Regression checks for the files opened during the defense."""
import json
import re
import unittest
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


class HandoffTests(unittest.TestCase):
    def test_local_links(self):
        for name in ("README.md", "demo/README.md", "demo/QA.md"):
            source = ROOT / name
            for link in re.findall(r"\]\(([^)]+)\)", source.read_text(encoding="utf8")):
                if not link.startswith(("http:", "https:", "#")):
                    target = unquote(link.split("#")[0])
                    self.assertTrue((source.parent / target).exists(), (name, link))

    def test_notebook_navigation(self):
        source = next((ROOT / "notebooks").glob("*.ipynb"))
        cells = json.loads(source.read_bytes())["cells"]
        text = "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "markdown")
        anchors = re.findall(r'<a id="([^"]+)"', text)
        self.assertEqual(len(anchors), len(set(anchors)))
        links = set(re.findall(r"\]\(#([^)]+)\)", text))
        self.assertTrue({"viet-nam", "muc-luc", "tai-lieu"} <= links)
        self.assertTrue({f"chuong-{i}" for i in range(1, 9)} <= links)
        self.assertFalse(links.difference(anchors))

    def test_office_deliverables(self):
        for stage, count in (("midterm", 12), ("final", 16)):
            for file in (ROOT / "reports" / stage / f"{stage}.docx", ROOT / "slides" / f"{stage}.pptx"):
                with self.subTest(file=file.name), ZipFile(file) as archive:
                    self.assertIsNone(archive.testzip())
                    self.assertTrue(file.with_suffix(".pdf").read_bytes().startswith(b"%PDF-"))
                    parts = ["word/document.xml"]
                    if file.suffix == ".pptx":
                        parts = [n for n in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+.xml", n)]
                        self.assertEqual(len(parts), count)
                        for i in range(1, count + 1):
                            notes = archive.read(f"ppt/notesSlides/notesSlide{i}.xml")
                            self.assertGreater(len("".join(ElementTree.fromstring(notes).itertext())), 30)
                    text = " ".join("".join(ElementTree.fromstring(archive.read(n)).itertext()) for n in parts)
                    self.assertIsNone(re.search(r"power ?bi|notebook html|tệp html", text, re.I))
                    if stage == "final":
                        for value in ("11,08", "112,12", "75,3%", "4,48"):
                            self.assertIn(value, text)
