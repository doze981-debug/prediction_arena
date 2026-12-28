from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

path = Path('deliverables/Script_YouTube_Prediction_Arena.docx')
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with ZipFile(path) as archive:
    assert archive.testzip() is None
    root = ET.fromstring(archive.read('word/document.xml'))
    paragraphs = root.findall('.//w:p', ns)
    texts = [''.join(p.itertext()) for p in paragraphs]
    text = ' '.join(t.text or '' for t in root.findall('.//w:t', ns))
    assert all(t in text for t in ['I risultati predittivi', 'I risultati del trading simulato',
                                  '95,94%', '164,72%', '144,21%', 'Foundation model e previsioni di mercato'])
    chapter_headings = []
    for p in paragraphs:
        style = p.find('w:pPr/w:pStyle', ns)
        if style is not None and style.get('{'+ns['w']+'}val') == 'Heading2':
            title = ''.join(t.text or '' for t in p.findall('.//w:t', ns))
            if title[:2].isdigit():
                chapter_headings.append(title)
    assert len(chapter_headings) == 12
    assert len(root.findall('.//w:tbl', ns)) == 6
    print({'file': str(path), 'chapters': len(chapter_headings),
           'tables': len(root.findall('.//w:tbl', ns)), 'bytes': path.stat().st_size,
           'numerical_and_structure_checks': 'passed'})
