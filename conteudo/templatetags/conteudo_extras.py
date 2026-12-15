import math
import re
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import urlparse

import bleach
from django import template
from django.templatetags.static import static
from django.utils.html import strip_tags
from django.utils.safestring import mark_safe

register = template.Library()

TAGS_PERMITIDAS = [
    'p', 'br', 'strong', 'em', 'b', 'i',
    'h2', 'h3', 'h4',
    'a', 'img', 'figure', 'figcaption',
    'ul', 'ol', 'li',
    'blockquote', 'code', 'pre',
    # Quadros ("Em 30 segundos", sumário, "Na prática", glossário).
    'aside', 'dl', 'dt', 'dd',
]

# Os quadros só aceitam uma destas classes; qualquer outra é removida.
CLASSES_DE_QUADRO = {'fq-em-30s', 'fq-sumario', 'fq-na-pratica', 'fq-glossario'}

# Âncora das seções, usada pelos links do sumário.
ID_DE_SECAO = re.compile(r'^[a-z0-9-]{1,80}$')

PALAVRAS_POR_MINUTO = 200


def _atributo_permitido(tag, nome, valor):
    if tag == 'a':
        return nome in ('href', 'rel', 'target')
    if tag == 'img':
        return nome in ('src', 'alt', 'width', 'height')
    if tag == 'aside':
        return nome == 'class' and valor in CLASSES_DE_QUADRO
    if tag == 'h2':
        return nome == 'id' and bool(ID_DE_SECAO.match(valor))
    return False


def _abrir_em_nova_aba(attrs, new=False):
    # Links para a própria página (sumário, "#...") e para o próprio portal
    # ("/simuladores/...") ficam na mesma aba e sem nofollow, descartando
    # target/rel vindos do texto. "//dominio" é link externo sem protocolo.
    href = attrs.get((None, 'href'), '')
    if href.startswith('#') or (href.startswith('/') and not href.startswith('//')):
        attrs.pop((None, 'target'), None)
        attrs.pop((None, 'rel'), None)
        return attrs
    attrs[(None, 'rel')] = 'nofollow noopener'
    attrs[(None, 'target')] = '_blank'
    return attrs


@register.filter(name='corpo_seguro')
def corpo_seguro(valor):
    limpo = bleach.clean(valor, tags=TAGS_PERMITIDAS, attributes=_atributo_permitido)
    limpo = bleach.linkify(
        limpo,
        callbacks=[_abrir_em_nova_aba],
        skip_tags=['pre', 'code'],
        parse_email=False,
    )
    return mark_safe(_quadros_que_abrem_e_fecham(limpo))


class _LeitorDeCortes(HTMLParser):
    """Aponta o que o `corpo_seguro` vai alterar, com as mesmas regras dele (TAGS_PERMITIDAS e _atributo_permitido)."""

    def __init__(self):
        super().__init__()
        self.tags_fora = Counter()
        self.atributos_fora = {}
        self.avisos = []

    def handle_starttag(self, tag, attrs):
        if tag not in TAGS_PERMITIDAS:
            self.tags_fora[tag] += 1
            return
        for nome, valor in attrs:
            valor = valor or ''
            if tag == 'a' and nome == 'href':
                esquema = urlparse(valor).scheme.lower()
                if esquema and esquema not in bleach.ALLOWED_PROTOCOLS:
                    self.avisos.append(f'href removido em <a> (endereço não permitido): {valor}')
            elif _atributo_permitido(tag, nome, valor):
                continue
            elif tag == 'aside' and nome == 'class':
                self.avisos.append(f'classe de <aside> fora da lista: {valor}')
            elif tag == 'h2' and nome == 'id':
                self.avisos.append(f'id de <h2> fora do padrão: {valor}')
            else:
                self.atributos_fora.setdefault(tag, set()).add(nome)


def cortes_do_sanitizador(html):
    """O que o `corpo_seguro` vai mudar no corpo, em frases (lista vazia = nada)."""
    leitor = _LeitorDeCortes()
    leitor.feed(html or '')
    leitor.close()
    cortes = [
        f'tag não permitida <{tag}> ({n} {"vez" if n == 1 else "vezes"}): vira texto visível no artigo'
        for tag, n in leitor.tags_fora.items()
    ]
    cortes += [
        f'atributo removido em <{tag}>: {", ".join(sorted(nomes))}'
        for tag, nomes in leitor.atributos_fora.items()
    ]
    return cortes + leitor.avisos


# "Na prática" e glossário são consulta, não leitura corrida: aparecem
# fechados, com o título do quadro como botão para abrir (<details>).
# Roda depois do bleach, sobre o HTML já limpo e normalizado.
QUADROS_RECOLHIVEIS = {'fq-na-pratica': 'Na prática', 'fq-glossario': 'Glossário'}
_QUADRO_RECOLHIVEL = re.compile(
    r'<aside class="(fq-na-pratica|fq-glossario)">\s*(?:<h4>(.*?)</h4>)?(.*?)</aside>',
    re.DOTALL,
)


def _quadros_que_abrem_e_fecham(html):
    def trocar(achado):
        classe, titulo, resto = achado.groups()
        titulo = (titulo or '').strip() or QUADROS_RECOLHIVEIS[classe]
        return f'<details class="fq-quadro {classe}"><summary>{titulo}</summary>{resto}</details>'

    return _QUADRO_RECOLHIVEL.sub(trocar, html)


@register.filter(name='tempo_leitura')
def tempo_leitura(corpo):
    """Minutos de leitura do corpo, contando só as palavras (sem HTML)."""
    palavras = len(strip_tags(corpo or '').split())
    return max(1, math.ceil(palavras / PALAVRAS_POR_MINUTO))


@register.filter(name='capa_url')
def capa_url(caminho):
    """Endereço da capa, ou '' se não houver ou se o arquivo não estiver no deploy.

    Em produção, `static()` levanta ValueError para arquivo fora do manifesto
    do Whitenoise; a página abre sem a capa em vez de dar erro 500.
    """
    if not caminho:
        return ''
    try:
        return static(caminho)
    except ValueError:
        return ''
