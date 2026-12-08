#!/usr/bin/env python3
# extractors.py | Vitalia Kit v0.0.1 | 06-12-2026 21:09(GMT-04:00)
"""Adaptadores unificados de extracao (HTML e PDF) para o pipeline de legislacao (P10).

Guia didatico:
--------------
Por que usamos adaptadores de entrada em vez de dois pipelines diferentes?
1. O portal oficial da Camara Municipal de Cuiaba publica normas consolidadas em HTML,
   enquanto outros orgaos (e futuros lotes) publicam em PDF.
2. Ambos os adaptadores convertem os bytes brutos para a mesma estrutura
   `ExtractedDocument(text, total_pages, formato)`:
   - `HtmlExtractor` (BeautifulSoup): limpa tags de navegacao/script/estilo e retorna
     `total_pages=None` (HTML nao possui paginacao fisica).
   - `PdfExtractor` (PyMuPDF): extrai pagina a pagina injetando marcadores `[[PAGE:N]]`
     para que o chunker por artigo saiba exatamente em quais paginas cada dispositivo esta.
3. Daqui em diante, 100% do pipeline (chunking por artigo, embedding 768d, banco e busca)
   e identico para qualquer formato.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

import pymupdf
from bs4 import BeautifulSoup


@dataclass(frozen=True)
class ExtractedDocument:
    """Representa o texto limpo extraido de uma norma oficial, pronto para chunking."""

    text: str
    total_pages: int | None
    formato: str


class BaseExtractor(ABC):
    """Contrato comum para qualquer adaptador de formato de entrada (HTML, PDF)."""

    @abstractmethod
    def extract(self, raw_bytes: bytes) -> ExtractedDocument:
        """Extrai texto normalizado a partir dos bytes brutos do documento."""


def _normalize_whitespace(text: str) -> str:
    """Normaliza quebras de linha e espacos preservando a separacao entre paragrafos/artigos."""
    # Remove espacos no final de cada linha e colapsa multiplas linhas em branco
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    joined = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", joined).strip()


class HtmlExtractor(BaseExtractor):
    """Extrator de texto juridico para documentos HTML oficiais usando BeautifulSoup."""

    # Tags que nao fazem parte do texto normativo e poluiriam o indice vetorial
    _NOISE_TAGS = ("script", "style", "noscript", "nav", "header", "footer", "aside")

    def extract(self, raw_bytes: bytes) -> ExtractedDocument:
        """Decodifica HTML (UTF-8 com fallback Latin-1), remove ruido e preserva blocos."""
        try:
            html_str = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            html_str = raw_bytes.decode("latin-1", errors="replace")

        soup = BeautifulSoup(html_str, "html.parser")

        # Remove elementos de script, estilo e navegacao antes de extrair o texto
        for tag_name in self._NOISE_TAGS:
            for tag in soup.find_all(tag_name):
                tag.decompose()

        # Usa '\n' como separador de blocos para nao colar o fim de um artigo no inicio do proximo
        raw_text = soup.get_text(separator="\n")
        clean_text = _normalize_whitespace(raw_text)
        return ExtractedDocument(text=clean_text, total_pages=None, formato="html")


class PdfExtractor(BaseExtractor):
    """Extrator de texto juridico para PDFs pesquisaveis usando PyMuPDF (`pymupdf`)."""

    def extract(self, raw_bytes: bytes) -> ExtractedDocument:
        """Extrai cada pagina injetando `[[PAGE:N]]` para rastreio de pagina_inicio/pagina_fim."""
        doc = pymupdf.open(stream=raw_bytes, filetype="pdf")
        try:
            total_pages = len(doc)
            page_blocks: list[str] = []
            for page_num, page in enumerate(doc, start=1):
                # `page.get_text("text")` preserva a ordem natural de leitura da pagina
                page_text = _normalize_whitespace(page.get_text("text"))
                if page_text:
                    page_blocks.append(f"[[PAGE:{page_num}]]\n{page_text}")
                else:
                    page_blocks.append(f"[[PAGE:{page_num}]]")
        finally:
            doc.close()

        return ExtractedDocument(
            text="\n\n".join(page_blocks).strip(),
            total_pages=total_pages,
            formato="pdf",
        )


def get_extractor(formato: str) -> BaseExtractor:
    """Factory simples que seleciona o adaptador adequado ('html' ou 'pdf')."""
    fmt = formato.strip().lower()
    if fmt == "html":
        return HtmlExtractor()
    if fmt == "pdf":
        return PdfExtractor()
    raise ValueError(f"Formato nao suportado: '{formato}'. Utilize 'html' ou 'pdf'.")

