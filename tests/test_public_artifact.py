"""Offline artifact contracts, not a substitute for conversational model tests."""
import importlib.util
import json
from pathlib import Path
import re
import unittest
# Parse only the locally generated, allowlisted XLSX fixture, never external XML.
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}


class PublicArtifactTests(unittest.TestCase):
    def test_blank_accessible_table(self):
        with ZipFile(ROOT / 'templates/bingo-blank.xlsx') as z:
            self.assertIsNone(z.testzip())
            sheet = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
            rows = sheet.findall('s:sheetData/s:row', NS)
            self.assertEqual(len(rows), 26)
            for n, row in enumerate(rows[1:], 1):
                cells = row.findall('s:c', NS)
                number_cell = cells[0].find('s:v', NS)
                kind_cell = cells[1].find('s:is/s:t', NS)
                assert number_cell is not None and kind_cell is not None
                self.assertEqual(number_cell.text, str(n))
                kind = kind_cell.text
                self.assertEqual(kind, 'Желание' if n <= 24 else 'Подарок себе')
                for cell in cells[2:]:
                    self.assertEqual(len(cell), 0, 'Wish and note must be truly blank')
            self.assertEqual(len(rows[0].findall('s:c/s:is/s:t', NS)), 4)
            self.assertIsNone(sheet.find('s:mergeCells', NS))
            pane = sheet.find('s:sheetViews/s:sheetView/s:pane', NS)
            assert pane is not None
            self.assertEqual(pane.get('state'), 'frozen')
            table = ET.fromstring(z.read('xl/tables/table1.xml'))
            self.assertEqual(table.get('ref'), 'A1:D26')
            self.assertEqual(len(table.findall('s:tableColumns/s:tableColumn', NS)), 4)

    def test_xlsx_privacy_and_no_active_content(self):
        allowed = {'[Content_Types].xml', '_rels/.rels', 'docProps/core.xml',
                   'xl/workbook.xml', 'xl/_rels/workbook.xml.rels', 'xl/styles.xml',
                   'xl/worksheets/sheet1.xml', 'xl/worksheets/_rels/sheet1.xml.rels',
                   'xl/tables/table1.xml'}
        with ZipFile(ROOT / 'templates/bingo-blank.xlsx') as z:
            self.assertEqual(set(z.namelist()), allowed)
            self.assertEqual(z.comment, b'')
            for info in z.infolist():
                self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))
                self.assertFalse(info.extra or info.comment)
                xml = ET.fromstring(z.read(info.filename))
                for element in xml.iter():
                    self.assertNotEqual(element.get('TargetMode'), 'External')
                    self.assertNotEqual(element.tag.rsplit('}', 1)[-1], 'f')
                    self.assertNotEqual(element.get('state'), 'hidden')
            core = ET.fromstring(z.read('docProps/core.xml'))
            self.assertEqual(len(core), 1)
            self.assertEqual(core[0].tag, '{http://purl.org/dc/elements/1.1/}title')

    def test_reproducible_generator(self):
        spec = importlib.util.spec_from_file_location('build_bingo', ROOT / 'scripts/build_bingo.py')
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        actual = (ROOT / 'templates/bingo-blank.xlsx').read_bytes()
        self.assertEqual(module.build_bytes(), actual)
        self.assertEqual(module.build_bytes(), actual)

    def test_links_and_empty_existing_state(self):
        for path in ROOT.rglob('*.md'):
            if '.git' in path.parts:
                continue
            for link in re.findall(r'\]\(([^)]+)\)', path.read_text()):
                if '://' not in link and not link.startswith('#'):
                    self.assertTrue((path.parent / link.split('#')[0]).exists(), (path.name, link))
        state = json.loads((ROOT / 'examples/compass.example.json').read_text())
        self.assertEqual(state['feedback'], [])
        self.assertEqual(state['created_job_ids'], [])
        self.assertTrue(all(d['name'] is None and d['reminders'] == [] for d in state['directions']))

    def test_no_host_paths_or_credentials_in_distributable_files(self):
        patterns = [r'/' + r'home/[^\s]+', r'(?i)license:\s*' + 'Private',
                    r'\b[0-9]{8,12}:[A-Za-z0-9_-]{30,}\b',
                    r'-----BEGIN ' + r'(?:RSA |OPENSSH )?PRIVATE KEY-----']
        for path in ROOT.rglob('*'):
            if not path.is_file() or any(p in {'.git', '__pycache__'} for p in path.parts):
                continue
            if path.suffix == '.xlsx':
                with ZipFile(path) as z:
                    texts = [z.read(n).decode('utf-8') for n in z.namelist()]
            else:
                texts = [path.read_text(encoding='utf-8')]
            for text in texts:
                for pattern in patterns:
                    self.assertIsNone(re.search(pattern, text), path.relative_to(ROOT))


if __name__ == '__main__':
    unittest.main()
