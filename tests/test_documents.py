import tempfile, unittest, importlib.util
from pathlib import Path
from jarvis.advanced import extract_document

class DocumentTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('docx'),'optional python-docx missing')
    def test_real_docx_extraction(self):
        from docx import Document
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'sample.docx';d=Document();d.add_paragraph('JARVIS project roadmap');table=d.add_table(rows=1,cols=2);table.cell(0,0).text='Milestone';table.cell(0,1).text='Voice';d.save(p)
            text=extract_document(p);self.assertIn('JARVIS project roadmap',text);self.assertIn('Milestone | Voice',text)
    @unittest.skipUnless(importlib.util.find_spec('pypdf'),'optional pypdf missing')
    def test_real_pdf_extraction(self):
        # A minimal one-page PDF with actual text, generated as raw PDF objects.
        objs=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
        stream=b'BT /F1 12 Tf 20 100 Td (JARVIS PDF test) Tj ET';objs.append(b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream')
        pdf=b'%PDF-1.4\n';offsets=[0]
        for i,obj in enumerate(objs,1):offsets.append(len(pdf));pdf+=str(i).encode()+b' 0 obj\n'+obj+b'\nendobj\n'
        xref=len(pdf);pdf+=b'xref\n0 6\n0000000000 65535 f \n'+b''.join(f'{x:010d} 00000 n \n'.encode() for x in offsets[1:])+b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n'+str(xref).encode()+b'\n%%EOF\n'
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'sample.pdf';p.write_bytes(pdf);self.assertIn('JARVIS PDF test',extract_document(p))
