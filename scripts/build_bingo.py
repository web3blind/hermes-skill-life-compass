"""Build a reproducible, blank, year-neutral XLSX using only the standard library.

No network, user-data input, or runtime configuration. Only the bundled template
is written; refuse to overwrite a modified copy so filled wishes cannot be lost.
"""
from pathlib import Path
from io import BytesIO
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
HEADERS = ("Номер", "Тип", "Желание или подарок", "Заметка (необязательно)")


def inline_cell(ref, text, style=0):
    return (f'<c r="{ref}" s="{style}" t="inlineStr"><is><t>'
            f'{escape(text)}</t></is></c>')


def build_bytes():
    """Return the same XLSX bytes on every run, with no identity or timestamps."""
    rows = ['<row r="1" ht="30" customHeight="1">' + ''.join(
        inline_cell(f'{col}1', text, 1)
        for col, text in zip('ABCD', HEADERS)) + '</row>']
    for number in range(1, 26):
        row = number + 1
        kind = 'Желание' if number <= 24 else 'Подарок себе'
        rows.append(f'<row r="{row}" ht="36" customHeight="1">'
                    f'<c r="A{row}"><v>{number}</v></c>'
                    + inline_cell(f'B{row}', kind)
                    + f'<c r="C{row}" s="0"/><c r="D{row}" s="0"/></row>')
    parts = {
        '[Content_Types].xml': '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
<Override PartName="/xl/tables/table1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.table+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
</Types>''',
        '_rels/.rels': f'''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
</Relationships>''',
        'docProps/core.xml': '''<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Бинго желаний — пустой шаблон</dc:title></cp:coreProperties>''',
        'xl/workbook.xml': f'''<workbook xmlns="{MAIN}" xmlns:r="{REL}"><bookViews><workbookView/></bookViews><sheets><sheet name="Бинго" sheetId="1" r:id="rId1"/></sheets></workbook>''',
        'xl/_rels/workbook.xml.rels': f'''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{REL}/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="{REL}/styles" Target="styles.xml"/></Relationships>''',
        'xl/styles.xml': f'''<styleSheet xmlns="{MAIN}">
<fonts count="2"><font><sz val="12"/><name val="Calibri"/></font><font><b/><sz val="12"/><name val="Calibri"/></font></fonts>
<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>
<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf><xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf></cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>''',
        'xl/worksheets/sheet1.xml': f'''<worksheet xmlns="{MAIN}" xmlns:r="{REL}">
<dimension ref="A1:D26"/><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/><selection pane="bottomLeft" activeCell="C2" sqref="C2"/></sheetView></sheetViews><sheetFormatPr defaultRowHeight="36"/>
<cols><col min="1" max="1" width="10" customWidth="1"/><col min="2" max="2" width="22" customWidth="1"/><col min="3" max="3" width="55" customWidth="1"/><col min="4" max="4" width="45" customWidth="1"/></cols>
<sheetData>{''.join(rows)}</sheetData><tableParts count="1"><tablePart r:id="rId1"/></tableParts></worksheet>''',
        'xl/worksheets/_rels/sheet1.xml.rels': f'''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{REL}/table" Target="../tables/table1.xml"/></Relationships>''',
        'xl/tables/table1.xml': f'''<table xmlns="{MAIN}" id="1" name="WishBingo" displayName="WishBingo" ref="A1:D26" totalsRowShown="0"><autoFilter ref="A1:D26"/><tableColumns count="4">{''.join(f'<tableColumn id="{n}" name="{escape(text)}"/>' for n, text in enumerate(HEADERS, 1))}</tableColumns><tableStyleInfo name="TableStyleMedium2" showFirstColumn="0" showLastColumn="0" showRowStripes="1" showColumnStripes="0"/></table>''',
    }
    output = BytesIO()
    with ZipFile(output, 'w', compression=ZIP_DEFLATED) as archive:
        for name, text in sorted(parts.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, text.encode('utf-8'))
    return output.getvalue()


def main():
    target = Path(__file__).resolve().parents[1] / 'templates' / 'bingo-blank.xlsx'
    data = build_bytes()
    if target.exists() and target.read_bytes() != data:
        raise SystemExit('Refusing to overwrite a modified template. Keep personal copies elsewhere.')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    print('Blank Bingo template generated; no personal data used.')


if __name__ == '__main__':
    main()
