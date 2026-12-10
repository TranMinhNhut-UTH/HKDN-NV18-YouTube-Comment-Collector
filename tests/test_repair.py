import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from openpyxl import Workbook
from collector.repair_submission import audit, ROOT

class RepairAuditTests(unittest.TestCase):
    def test_valid_plain_workbook(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as tmp:
            path = Path(tmp)/'plain.xlsx'
            wb = Workbook()
            ws = wb.active
            ws.append(['comment_id','text'])
            ws.append(['x','Bình luận nguyên bản'])
            wb.save(path)
            result = audit(path)
            self.assertIsNone(result['crc_error'])
            self.assertEqual(result['table_parts'],0)
            self.assertEqual(result['external_hyperlinks'],0)

    def test_broken_xml_rejected(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as tmp:
            path = Path(tmp)/'plain.xlsx'
            corrupt = Path(tmp)/'invalid.xlsx'
            wb = Workbook()
            wb.save(path)
            with ZipFile(path) as source, ZipFile(corrupt,'w',ZIP_DEFLATED) as target:
                for name in source.namelist():
                    value = source.read(name)
                    if name=='xl/worksheets/sheet1.xml':
                        value = value.replace(b'</worksheet>',b'\x01</worksheet>')
                    target.writestr(name,value)
            with self.assertRaises(AssertionError):
                audit(corrupt)
