"""Glossário único do portal (3.9, desde 15/12/2026).

Regras fixas, sem IA e sem tabela nova: junta os quadros `fq-glossario` (`<dl><dt><dd>`) dos artigos
PUBLICADOS. Rascunho nunca entra. O texto das definições continua sendo o dos artigos; quem exibe deve
passá-lo pelo filtro `corpo_seguro`.
"""
import re
import unicodedata

from django.utils.text import slugify

from .models import Artigo

_QUADRO = re.compile(
    r'<aside\b[^>]*\bclass="[^"]*\bfq-glossario\b[^"]*"[^>]*>(.*?)</aside>', re.S | re.I)
_ITEM = re.compile(
    r'<dt\b[^>]*>((?:(?!<dt\b|</dt>).)*)</dt>\s*<dd\b[^>]*>((?:(?!<dd\b|</dd>).)*)</dd>', re.S | re.I)
_TAG = re.compile(r'<[^>]+>')


def _texto(html):
    return re.sub(r'\s+', ' ', _TAG.sub('', html)).strip()


def _chave(texto):
    """Minúscula e sem acento, para comparar e ordenar ("Ação" fica entre as letras A)."""
    sem_acento = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode('ascii')
    return re.sub(r'\s+', ' ', sem_acento).strip().casefold()


def itens_do_corpo(corpo):
    """Lista de (termo, definição em HTML) dos quadros de glossário de um corpo de artigo."""
    itens = []
    for quadro in _QUADRO.findall(corpo or ''):
        for dt, dd in _ITEM.findall(quadro):
            termo = _texto(dt)
            if termo and _texto(dd):
                itens.append((termo, dd.strip()))
    return itens


def termos_publicados():
    """Todos os termos dos artigos publicados, em ordem alfabética.

    Cada termo: {'termo', 'ancora', 'letra', 'definicoes': [{'html', 'artigos': [(titulo, url), ...]}]}.
    Termo repetido com a mesma definição vira uma definição só, com os dois artigos; com definições
    diferentes, cada uma aparece com o seu artigo (ver `divergencias`).
    """
    por_termo = {}
    artigos = Artigo.objects.filter(status=Artigo.Status.PUBLICADO).order_by('publicado_em', 'id')
    for artigo in artigos:
        origem = (artigo.titulo, artigo.get_absolute_url())
        for termo, definicao in itens_do_corpo(artigo.corpo):
            entrada = por_termo.setdefault(_chave(termo), {'termo': termo, 'definicoes': {}})
            existente = entrada['definicoes'].setdefault(_chave(_texto(definicao)), {'html': definicao, 'artigos': []})
            if origem not in existente['artigos']:
                existente['artigos'].append(origem)

    resultado, ancoras = [], set()
    for chave in sorted(por_termo):
        entrada = por_termo[chave]
        base = slugify(entrada['termo']) or 'termo'
        ancora, n = base, 2
        while ancora in ancoras:
            ancora, n = f'{base}-{n}', n + 1
        ancoras.add(ancora)
        letra = chave[:1].upper()
        resultado.append({
            'termo': entrada['termo'],
            'ancora': ancora,
            'letra': letra if letra.isalpha() else '#',
            'definicoes': list(entrada['definicoes'].values()),
        })
    return resultado


def divergencias(termos=None):
    """Termos com mais de uma definição diferente entre os artigos (o autor decide qual vale)."""
    termos = termos_publicados() if termos is None else termos
    return [t for t in termos if len(t['definicoes']) > 1]
