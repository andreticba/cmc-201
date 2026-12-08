# test_extractors.py | Vitalia Kit v0.0.1 | 06-12-2026 21:08(GMT-04:00)
"""Testes [TEST:NEW] para scripts/extractors.py (HtmlExtractor e PdfExtractor com [[PAGE:N]])."""

from __future__ import annotations

import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from extractors import get_extractor  # noqa: E402


def test_html_extractor_strips_scripts_styles_nav_and_returns_none_pages() -> None:
    html = """
    <html>
      <head><style>body { color: red; }</style><script>alert('xss');</script></head>
      <body>
        <nav>Menu Principal</nav>
        <main>
          <h1>Lei Organica de Cuiaba</h1>
          <p>Art. 1º O Municipio de Cuiaba integra a Republica Federativa do Brasil.</p>
          <p>§ 1º Todo o poder emana do povo.</p>
        </main>
      </body>
    </html>
    """
    extractor = get_extractor("html")
    doc = extractor.extract(html.encode("utf-8"))

    assert doc.formato == "html"
    assert doc.total_pages is None
    assert "alert('xss')" not in doc.text
    assert "color: red" not in doc.text
    assert "Menu Principal" not in doc.text
    assert "Art. 1º O Municipio de Cuiaba" in doc.text
    assert "§ 1º Todo o poder emana do povo." in doc.text


def test_pdf_extractor_preserves_page_markers_for_multipage_pdf() -> None:
    pdf_doc = pymupdf.open()
    page1 = pdf_doc.new_page()
    page1.insert_text((72, 72), "Art. 10. Dispositivo da pagina um.")
    page2 = pdf_doc.new_page()
    page2.insert_text((72, 72), "Art. 11. Dispositivo da pagina dois.")
    pdf_bytes = pdf_doc.tobytes()
    pdf_doc.close()

    extractor = get_extractor("pdf")
    doc = extractor.extract(pdf_bytes)

    assert doc.formato == "pdf"
    assert doc.total_pages == 2
    assert "[[PAGE:1]]" in doc.text
    assert "[[PAGE:2]]" in doc.text
    assert "Art. 10. Dispositivo da pagina um." in doc.text
    assert "Art. 11. Dispositivo da pagina dois." in doc.text

