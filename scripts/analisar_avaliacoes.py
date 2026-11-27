"""Análise descritiva das avaliações do portal para o capítulo de resultados do TCC.

Uso: python scripts/analisar_avaliacoes.py [--pasta exportacao_avaliacoes] [--com-duplicadas]

Lê os CSVs de `manage.py exportar_avaliacoes`. Por padrão remove envios duplicados
(mesmas respostas, até 60 s de diferença) e diz quantos removeu; --com-duplicadas
mantém tudo. Só imprime: tabelas em texto, para o autor conferir e colar no artigo.
"""
import argparse
from pathlib import Path

import pandas as pd
from scipy.stats import spearmanr

ESCOLHAS = ['nota_navegacao', 'faixa_etaria', 'sexo', 'experiencia_investimentos',
            'conteudo_ajudou', 'faixa_renda_familiar']


def marcar_duplicadas(df):
    """Marca como duplicada a resposta idêntica à anterior, enviada até 60 s depois."""
    df = df.sort_values('criado_em').reset_index(drop=True)
    t = pd.to_datetime(df['criado_em'])
    igual = (df[ESCOLHAS + ['comentario']].fillna('').eq(
        df[ESCOLHAS + ['comentario']].fillna('').shift()).all(axis=1))
    df['duplicada'] = igual & (t.diff().dt.total_seconds() <= 60)
    return df


# Ordem natural das categorias de texto (o código em texto não ordena certo).
ORDEM = {'faixa_etaria': ['ATE_18', '18_25', '26_35', '36_45', '46_60', 'MAIS_60'],
         'faixa_renda_familiar': ['ATE_2000', '2000_5000', '5000_10000', 'MAIS_10000', 'NAO_INFORMAR'],
         'sexo': ['F', 'M', 'O', 'NI']}


def frequencias(df, coluna, rotulo=None):
    rot = rotulo or ('nota_rotulo' if coluna == 'nota_navegacao' else coluna + '_rotulo')
    ordem = df[[coluna, rot]].drop_duplicates()
    if coluna in ORDEM:
        ordem = ordem.assign(_o=ordem[coluna].map(ORDEM[coluna].index)).sort_values('_o')
    else:
        ordem = ordem.sort_values(coluna)
    cont = df[coluna].value_counts()
    tab = pd.DataFrame({'categoria': ordem[rot].values, 'n': [int(cont.get(c, 0)) for c in ordem[coluna]]})
    tab['%'] = (tab['n'] / len(df) * 100).round(1)
    return tab


def principal(args):
    pasta = Path(args.pasta)
    df = pd.read_csv(pasta / 'avaliacoes.csv', sep=';', encoding='utf-8-sig', keep_default_na=False)
    df = marcar_duplicadas(df)
    dup = int(df['duplicada'].sum())
    if not args.com_duplicadas:
        df = df[~df['duplicada']]
    print(f'Respostas analisadas: {len(df)} (duplicadas {"mantidas" if args.com_duplicadas else "removidas"}: {dup})')
    print(f'Período: {df["criado_em"].min()} a {df["criado_em"].max()}\n')

    print('== 1. Caracterização da amostra ==')
    for col, nome in [('faixa_etaria', 'Faixa etária'), ('sexo', 'Sexo'),
                      ('experiencia_investimentos', 'Experiência com investimentos'),
                      ('faixa_renda_familiar', 'Renda familiar')]:
        print(f'\n{nome}\n{frequencias(df, col).to_string(index=False)}')

    print('\n== 2. Avaliação da ferramenta ==')
    for col, nome in [('nota_navegacao', 'Navegação no site (1 a 5)'),
                      ('conteudo_ajudou', 'O conteúdo ajudou (1 a 5)')]:
        s = df[col]
        print(f'\n{nome}\n{frequencias(df, col).to_string(index=False)}')
        print(f'mediana {s.median():.1f} · média {s.mean():.2f} · dp {s.std():.2f} · '
              f'notas 4 e 5: {(s >= 4).mean() * 100:.1f}%')

    print('\n== 3. Cruzamentos (exploratórios) ==')
    rho, p = spearmanr(df['experiencia_investimentos'], df['conteudo_ajudou'])
    print(f'Spearman experiência × conteúdo ajudou: rho={rho:.2f}, p={p:.3f}, n={len(df)}')
    for col in ['faixa_etaria', 'experiencia_investimentos']:
        g = df.groupby(col + '_rotulo')['conteudo_ajudou'].agg(['count', 'median', 'mean']).round(2)
        print(f'\nConteúdo ajudou por {col}\n{g.to_string()}')

    print('\n== 4. Comentários livres ==')
    com = df[df['comentario'].str.strip() != '']
    print(f'{len(com)} de {len(df)} responderam.')
    for _, r in com.iterrows():
        print(f'- [{r["id"]}] {r["comentario"].strip()}')

    art = pd.read_csv(pasta / 'avaliacoes_artigos.csv', sep=';', encoding='utf-8-sig', keep_default_na=False)
    print('\n== 5. "Este artigo te ajudou?" ==')
    if art.empty:
        print('Sem respostas.')
    else:
        print(art.groupby(['artigo_titulo', 'ajudou']).size().to_string())


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--pasta', default='exportacao_avaliacoes')
    ap.add_argument('--com-duplicadas', action='store_true')
    principal(ap.parse_args())
