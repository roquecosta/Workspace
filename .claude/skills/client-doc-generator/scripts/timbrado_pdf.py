"""Aplica o papel timbrado da Dome atrás de cada página de um PDF.

O timbrado (assets/DomeTimbrado.docx) é uma imagem de página inteira (logo no
topo, grafismo ao centro, rodapé laranja) ancorada atrás do texto no header do
Word. Este script extrai essa imagem direto do .docx — o .docx continua sendo a
fonte única do timbrado — e a usa como fundo de cada página do PDF de conteúdo.

Uso:
    python timbrado_pdf.py <conteudo.pdf> <saida.pdf> [--docx caminho/DomeTimbrado.docx]

O PDF de conteúdo deve ser Carta (8.5 x 11 in), fundo transparente/branco e com
as margens do timbrado para não invadir logo e rodapé (ver SKILL.md):
    topo 34 mm · base 31 mm · laterais 25,4 mm

Dependências: pypdf, Pillow.
"""
import argparse
import io
import os
import re
import sys
import zipfile

from PIL import Image
from pypdf import PdfReader, PdfWriter, Transformation

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DOCX = os.path.join(HERE, '..', 'assets', 'DomeTimbrado.docx')
LETTER = (612.0, 792.0)  # pontos


def extract_letterhead_image(docx_path):
    """Devolve a imagem de fundo referenciada pelo header do timbrado."""
    with zipfile.ZipFile(docx_path) as z:
        rels = [n for n in z.namelist() if re.match(r'word/_rels/header\d*\.xml\.rels$', n)]
        for rel in rels:
            for target in re.findall(r'Target="(media/[^"]+)"', z.read(rel).decode('utf-8')):
                return Image.open(io.BytesIO(z.read('word/' + target))).convert('RGB')
    raise SystemExit('Nenhuma imagem de header encontrada em ' + docx_path)


def letterhead_page(img):
    """Converte a imagem numa página PDF tamanho Carta."""
    dpi = img.size[0] / 8.5
    buf = io.BytesIO()
    img.save(buf, format='PDF', resolution=dpi)
    buf.seek(0)
    return PdfReader(buf).pages[0]


def apply(content_pdf, out_pdf, docx_path=DEFAULT_DOCX):
    bg_template = letterhead_page(extract_letterhead_image(docx_path))
    content = PdfReader(content_pdf)
    writer = PdfWriter()
    for page in content.pages:
        bg = writer.add_blank_page(width=LETTER[0], height=LETTER[1])
        bw, bh = float(bg_template.mediabox.width), float(bg_template.mediabox.height)
        bg.merge_transformed_page(bg_template, Transformation().scale(LETTER[0] / bw, LETTER[1] / bh))
        cw, ch = float(page.mediabox.width), float(page.mediabox.height)
        if abs(cw - LETTER[0]) > 1 or abs(ch - LETTER[1]) > 1:
            print('aviso: página de conteúdo %.0fx%.0f pt, esperado Carta 612x792; escalando' % (cw, ch),
                  file=sys.stderr)
        bg.merge_transformed_page(page, Transformation().scale(LETTER[0] / cw, LETTER[1] / ch))
    if content.metadata:
        writer.add_metadata({k: v for k, v in content.metadata.items() if isinstance(v, str)})
    with open(out_pdf, 'wb') as f:
        writer.write(f)
    print('%d página(s) com timbrado -> %s' % (len(content.pages), out_pdf))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('content')
    ap.add_argument('out')
    ap.add_argument('--docx', default=DEFAULT_DOCX)
    a = ap.parse_args()
    apply(a.content, a.out, a.docx)
