"""Peças do documento Word: estilos, parágrafos com marcas, equações, figuras e tabelas.

Precisa de python-docx e, para as equações, do arquivo MML2OMML.XSL que vem com
o Microsoft Office.
"""

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree

RAIZ = Path(__file__).resolve().parent.parent
XSL = Path(r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL")

SERIFA, SEM_SERIFA = "Cambria", "Arial"
TINTA, CINZA = RGBColor(0x19, 0x19, 0x19), RGBColor(0x66, 0x66, 0x66)


def v(x, casas=1):
    """Número com vírgula decimal."""
    return f"{x:.{casas}f}".replace(".", ",")


def pct(x):
    return f"{100 * x:.0f}%"


def milhar(x):
    return f"{x:,.0f}".replace(",", ".")


# --------------------------------------------------------------------------
# Peças do documento
# --------------------------------------------------------------------------

doc = Document()
secao = doc.sections[0]
secao.page_width, secao.page_height = Cm(21.0), Cm(29.7)
secao.left_margin = secao.right_margin = Cm(2.0)
secao.top_margin, secao.bottom_margin = Cm(2.0), Cm(1.8)
secao.header_distance, secao.footer_distance = Cm(1.0), Cm(0.9)


def fonte(alvo, nome, tamanho, negrito=None, italico=None, cor=None):
    alvo.font.name, alvo.font.size = nome, Pt(tamanho)
    rpr = alvo.element.get_or_add_rPr() if hasattr(alvo, "element") else alvo._element.get_or_add_rPr()
    fontes = rpr.find(qn("w:rFonts"))
    if fontes is None:
        fontes = OxmlElement("w:rFonts")
        rpr.insert(0, fontes)
    for atributo in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        fontes.attrib.pop(qn(atributo), None)  # a fonte do tema venceria a escolhida
    for atributo in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fontes.set(qn(atributo), nome)
    if negrito is not None:
        alvo.font.bold = negrito
    if italico is not None:
        alvo.font.italic = italico
    if cor is not None:
        alvo.font.color.rgb = cor


normal = doc.styles["Normal"]
fonte(normal, SERIFA, 10, cor=TINTA)
normal.paragraph_format.space_after = Pt(5)
normal.paragraph_format.line_spacing = 1.06
for nome, tamanho, antes, depois in (("Title", 15.5, 0, 5), ("Heading 1", 11.5, 9, 3)):
    estilo = doc.styles[nome]
    fonte(estilo, SEM_SERIFA, tamanho, True, False, TINTA)
    estilo.paragraph_format.space_before, estilo.paragraph_format.space_after = Pt(antes), Pt(depois)
    estilo.paragraph_format.keep_with_next = True
    borda = estilo.element.get_or_add_pPr().find(qn("w:pBdr"))
    if borda is not None:  # o estilo Title padrão vem com um fio embaixo
        estilo.element.pPr.remove(borda)

idioma = OxmlElement("w:lang")
idioma.set(qn("w:val"), "pt-BR")
normal.element.get_or_add_rPr().append(idioma)

MARCAS = re.compile(r"(\*\*.+?\*\*|_[^_]+?_|\^[^^]+?\^|\[\[.+?\]\])")


def escrever(p, texto, nome=SERIFA, tamanho=10, cor=None):
    """Texto com marcas simples: **negrito**, _itálico_, ^sobrescrito^ e [[link]]."""
    for pedaco in MARCAS.split(texto):
        if not pedaco:
            continue
        if pedaco.startswith("[["):
            ligar(p, pedaco[2:-2], nome, tamanho)
            continue
        negrito, italico, sobe = pedaco.startswith("**"), pedaco.startswith("_"), pedaco.startswith("^")
        r = p.add_run(pedaco.strip("*") if negrito else pedaco.strip("_") if italico else
                      pedaco.strip("^") if sobe else pedaco)
        fonte(r, nome, tamanho, negrito or None, italico or None, cor)
        r.font.superscript = sobe or None
    return p


def ligar(p, texto, nome, tamanho):
    """Link clicável; `texto|endereço` quando os dois são diferentes."""
    visivel, _, endereco = texto.partition("|")
    rid = p.part.relate_to(endereco or visivel, "http://schemas.openxmlformats.org/officeDocument/2006/"
                           "relationships/hyperlink", is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), rid)
    r = p.add_run(visivel)
    fonte(r, nome, tamanho, cor=RGBColor(0x1B, 0x64, 0xBE))
    link.append(r._element)
    p._element.append(link)


def paragrafo(texto, depois=5, **k):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(depois)
    return escrever(p, texto, **k)


def secao_titulo(texto):
    doc.add_heading(texto, 1)


def topico(titulo, texto):
    """Parágrafo com subtítulo na mesma linha, como nas revistas do grupo Nature."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    fonte(p.add_run(titulo + " "), SEM_SERIFA, 9.2, True)
    return escrever(p, texto)


def figura(numero, legenda, descricao, largura=16.4):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(4), Pt(2)
    p.paragraph_format.keep_with_next = True
    imagem = p.add_run().add_picture(str(RAIZ / "figuras" / f"figura{numero}.png"), width=Cm(largura))
    imagem._inline.docPr.set("descr", descricao)  # texto alternativo para leitores de tela
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.LEFT
    c.paragraph_format.space_after, c.paragraph_format.line_spacing = Pt(9), 1.0
    escrever(c, f"**Figura {numero}.** {legenda}", SEM_SERIFA, 8)


def fio(p, lado, tamanho=4, cor="B9B9B9", espaco=4):
    ppr = p._element.get_or_add_pPr()
    bordas = ppr.find(qn("w:pBdr"))
    if bordas is None:
        bordas = OxmlElement("w:pBdr")
        ppr.append(bordas)
    b = OxmlElement(f"w:{lado}")
    for k, x in (("val", "single"), ("sz", str(tamanho)), ("space", str(espaco)), ("color", cor)):
        b.set(qn(f"w:{k}"), x)
    bordas.append(b)


MATHML = "http://www.w3.org/1998/Math/MathML"
para_omml = etree.XSLT(etree.parse(str(XSL)))


def equacao(numero, *partes):
    """Equações nativas do Word, centralizadas, com o número à direita."""
    t = doc.add_table(rows=1, cols=len(partes) + 1)
    t.autofit = False
    largura = 16.0 / len(partes)
    for celula, mathml in zip(t.rows[0].cells, partes):
        celula.width = Cm(largura)
        p = celula.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        bloco = OxmlElement("m:oMathPara")  # sozinha no parágrafo, a equação sai em tamanho cheio
        bloco.append(para_omml(etree.fromstring(f'<math xmlns="{MATHML}">{mathml}</math>')).getroot())
        p._element.append(bloco)
    ultima = t.rows[0].cells[-1]
    ultima.width = Cm(1.0)
    ultima.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    ultima.paragraphs[0].add_run(f"({numero})")
    for celula in t.rows[0].cells:
        celula.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        celula.paragraphs[0].paragraph_format.space_after = Pt(0)
    f = doc.add_paragraph()
    f.paragraph_format.space_after, f.paragraph_format.line_spacing = Pt(0), Pt(5)


def mi(x):
    return f"<mi>{x}</mi>"


def mo(x):
    return f"<mo>{x}</mo>"


def fracao(a, b):
    return f"<mfrac><mrow>{a}</mrow><mrow>{b}</mrow></mfrac>"


def derivada(x):
    d = '<mi mathvariant="normal">d</mi>'
    return fracao(d + mi(x), d + mi("t"))


def funcao(nome, conteudo):
    return f'<mi mathvariant="normal">{nome}</mi><mfenced><mrow>{conteudo}</mrow></mfenced>'


def indice(x, i):
    return f"<msub><mi>{x}</mi><mn>{i}</mn></msub>"


FINO = "<mtext>\u2009</mtext>"


def tabela(cabecalho, linhas, larguras, titulo, destaque=()):
    c = doc.add_paragraph()
    c.paragraph_format.space_before, c.paragraph_format.space_after = Pt(4), Pt(3)
    c.paragraph_format.keep_with_next, c.paragraph_format.line_spacing = True, 1.0
    escrever(c, titulo, SEM_SERIFA, 8)
    t = doc.add_table(rows=0, cols=len(cabecalho))
    t.alignment, t.autofit = WD_TABLE_ALIGNMENT.CENTER, False
    for i, linha in enumerate([cabecalho, *linhas]):
        celulas = t.add_row().cells
        for j, (celula, texto) in enumerate(zip(celulas, linha)):
            celula.width = Cm(larguras[j])
            celula.vertical_alignment = WD_ALIGN_VERTICAL.BOTTOM
            p = celula.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.space_after = p.paragraph_format.space_before = Pt(1.1)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.keep_with_next = i < len(linhas)
            escrever(p, texto, SEM_SERIFA, 7.8, CINZA if i == 0 else None)
            if i and i - 1 in destaque:
                for r in p.runs:
                    r.font.bold = True
            bordas = OxmlElement("w:tcBorders")
            for lado, ligado in (("top", i == 0), ("bottom", i in (0, len(linhas)))):
                if ligado:
                    b = OxmlElement(f"w:{lado}")
                    for k, x in (("val", "single"), ("sz", "6"), ("space", "0"), ("color", "666666")):
                        b.set(qn(f"w:{k}"), x)
                    bordas.append(b)
            celula._element.get_or_add_tcPr().append(bordas)
    f = doc.add_paragraph()
    f.paragraph_format.space_after, f.paragraph_format.line_spacing = Pt(5), 0.6


def campo(p, instrucao):
    for tipo, texto in (("begin", None), (None, instrucao), ("end", None)):
        r = p.add_run()
        fonte(r, SEM_SERIFA, 8, cor=CINZA)
        if tipo:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), tipo)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = texto
        r._element.append(e)
