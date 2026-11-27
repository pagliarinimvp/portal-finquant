"""Exporta as respostas da pesquisa para CSV, para a análise de qualidade do TCC.

Uso: python manage.py exportar_avaliacoes [--saida PASTA]

Grava, em UTF-8 com BOM (abre direto no Excel) e ponto e vírgula:
  avaliacoes.csv          uma linha por resposta do formulário do site
  avaliacoes_artigos.csv  uma linha por resposta do "Este artigo te ajudou?"

Cada coluna de escolha sai em duas versões: o código (para contas) e o
rótulo (para ler). O usuário vira só um "logado" (sim/não): o CSV nunca leva
nome de usuário. Os comentários são texto livre e podem conter dado pessoal,
por isso a pasta de saída (`exportacao_avaliacoes/`) fica no .gitignore.

Lê o banco apontado por DATABASE_URL (produção) ou o SQLite local, e só lê.
"""
from pathlib import Path

import pandas as pd
from django.core.management.base import BaseCommand

from avaliacoes.models import Avaliacao, AvaliacaoArtigo

ESCOLHAS = ['faixa_etaria', 'sexo', 'experiencia_investimentos', 'conteudo_ajudou',
            'faixa_renda_familiar']


def _data(valor):
    """Data e hora no fuso local, sem fuso no texto (o pandas/Excel não gostam dele)."""
    from django.utils import timezone
    return timezone.localtime(valor).strftime('%Y-%m-%d %H:%M:%S')


class Command(BaseCommand):
    help = 'Exporta Avaliacao e AvaliacaoArtigo para CSV (análise de qualidade do TCC).'

    def add_arguments(self, parser):
        parser.add_argument('--saida', default='exportacao_avaliacoes',
                            help='pasta de destino (padrão: exportacao_avaliacoes)')

    def handle(self, *args, **opcoes):
        pasta = Path(opcoes['saida'])
        pasta.mkdir(parents=True, exist_ok=True)

        linhas = []
        for a in Avaliacao.objects.order_by('criado_em'):
            linha = {'id': a.id, 'criado_em': _data(a.criado_em),
                     'logado': 'sim' if a.usuario_id else 'nao',
                     'nota_navegacao': a.nota, 'nota_rotulo': a.get_nota_display()}
            for campo in ESCOLHAS:
                linha[campo] = getattr(a, campo)
                linha[campo + '_rotulo'] = getattr(a, f'get_{campo}_display')()
            linha['comentario'] = a.comentario
            linha['consentimento'] = 'sim' if a.consentimento else 'nao'
            linhas.append(linha)
        self._gravar(pasta / 'avaliacoes.csv', linhas)

        linhas = []
        qs = AvaliacaoArtigo.objects.select_related('artigo').order_by('criado_em')
        for a in qs:
            linhas.append({
                'id': a.id, 'criado_em': _data(a.criado_em),
                'artigo_slug': a.artigo.slug, 'artigo_titulo': a.artigo.titulo,
                'versao_revisada_em': a.versao_revisada_em.isoformat() if a.versao_revisada_em else '',
                'ajudou': 'sim' if a.ajudou else 'nao',
                'logado': 'sim' if a.usuario_id else 'nao',
                'comentario': a.comentario,
            })
        self._gravar(pasta / 'avaliacoes_artigos.csv', linhas)

    def _gravar(self, caminho, linhas):
        df = pd.DataFrame(linhas)
        df.to_csv(caminho, index=False, sep=';', encoding='utf-8-sig')
        self.stdout.write(f'{caminho}: {len(df)} linha(s)')
