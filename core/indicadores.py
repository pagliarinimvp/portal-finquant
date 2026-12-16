"""Indicadores do Banco Central para a caixa dos artigos (3.10, desde 15/12/2026).

Regras fixas, sem IA: o comando `atualizar_indicadores` consulta o SGS no build, valida os
números e grava `core/dados/indicadores.json`. As visitas nunca consultam o Banco Central.
"""
import json
from datetime import date, datetime
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parent / 'dados' / 'indicadores.json'
URL_SGS = 'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados/ultimos/{n}?formato=json'
URL_SGS_PERIODO = (
    'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados'
    '?formato=json&dataInicial={inicio}&dataFinal={fim}'
)
ANOS_DA_SELIC = 3        # janela para achar desde quando a meta atual vale (o SGS aceita até 10 anos)
SGS_META_SELIC = 432     # meta Selic (% ao ano), definida pelo Copom
SGS_IPCA_MES = 433       # IPCA, variação mensal (%), do IBGE
SGS_IPCA_12M = 13522     # IPCA, variação acumulada em 12 meses (%), do IBGE

# Faixas plausíveis: valor fora delas é recusado e o arquivo anterior fica.
FAIXA_SELIC = (0.0, 50.0)
FAIXA_IPCA = (-5.0, 30.0)


class IndicadoresInvalidos(Exception):
    """A resposta do Banco Central veio fora do formato ou da faixa esperada."""


def _data(texto):
    return datetime.strptime(texto, '%d/%m/%Y').date()


def ultimo_valor(linhas, hoje, faixa):
    """Último ponto da série com data até `hoje` (a série 432 traz datas futuras).

    `linhas` é a lista do SGS: [{'data': 'DD/MM/AAAA', 'valor': '13.75'}, ...].
    Devolve (data, valor) ou levanta IndicadoresInvalidos.
    """
    try:
        pontos = [(_data(p['data']), float(p['valor'])) for p in linhas]
    except (KeyError, TypeError, ValueError) as erro:
        raise IndicadoresInvalidos(f'resposta fora do formato: {erro}') from erro
    pontos = [p for p in pontos if p[0] <= hoje]
    if not pontos:
        raise IndicadoresInvalidos('nenhum ponto com data até hoje')
    data, valor = max(pontos)
    if not faixa[0] <= valor <= faixa[1]:
        raise IndicadoresInvalidos(f'valor {valor} fora da faixa {faixa}')
    return data, valor


def vigente_desde(linhas, hoje):
    """Data em que a meta Selic atual passou a valer: o início da sequência final de valores iguais."""
    pontos = sorted((_data(p['data']), float(p['valor'])) for p in linhas if _data(p['data']) <= hoje)
    atual = pontos[-1][1]
    inicio = pontos[-1][0]
    for data, valor in reversed(pontos):
        if valor != atual:
            break
        inicio = data
    return inicio


def montar(selic, ipca_mes, ipca_12m, hoje, agora):
    """Monta o dicionário gravado no JSON, a partir das três séries já lidas."""
    data_selic, valor_selic = ultimo_valor(selic, hoje, FAIXA_SELIC)
    data_mes, valor_mes = ultimo_valor(ipca_mes, hoje, FAIXA_IPCA)
    data_12m, valor_12m = ultimo_valor(ipca_12m, hoje, FAIXA_IPCA)
    if (data_mes.year, data_mes.month) != (data_12m.year, data_12m.month):
        raise IndicadoresInvalidos('IPCA do mês e de 12 meses são de meses diferentes')
    return {
        'selic_meta': valor_selic,
        'selic_data': data_selic.isoformat(),
        'selic_desde': vigente_desde(selic, hoje).isoformat(),
        'ipca_mes': valor_mes,
        'ipca_12m': valor_12m,
        'ipca_referencia': f'{data_mes.year:04d}-{data_mes.month:02d}',
        'consultado_em': agora.isoformat(timespec='seconds'),
    }


def ler(caminho=None):
    """Lê o JSON gravado; devolve None se não existir ou estiver ilegível (a caixa some)."""
    try:
        dados = json.loads(Path(caminho or ARQUIVO).read_text(encoding='utf-8'))
        for chave in ('selic_meta', 'selic_desde', 'ipca_mes', 'ipca_12m', 'ipca_referencia', 'consultado_em'):
            dados[chave]
        date.fromisoformat(dados['selic_desde'])
        date.fromisoformat(f"{dados['ipca_referencia']}-01")
        datetime.fromisoformat(dados['consultado_em'])
        return dados
    except (OSError, ValueError, KeyError, TypeError):
        return None
