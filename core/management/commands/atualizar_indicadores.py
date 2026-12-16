import json
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
from django.core.management.base import BaseCommand

from core import indicadores as ind

FUSO = ZoneInfo('America/Sao_Paulo')


class Command(BaseCommand):
    help = (
        'Consulta no SGS do Banco Central a meta Selic e o IPCA e grava core/dados/indicadores.json. '
        'Se algo falhar, avisa no stderr, mantém o arquivo anterior e termina sem erro (não quebra o build).'
    )

    def _baixar(self, url):
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        return r.json()

    def handle(self, *args, **opcoes):
        agora = datetime.now(FUSO)
        try:
            # Selic: série diária, lida por janela de datas para achar desde quando a meta atual vale
            # (se ela ficou igual por mais de ANOS_DA_SELIC anos, "desde" fica no início da janela).
            inicio = agora.date().replace(year=agora.year - ind.ANOS_DA_SELIC, day=1)
            selic = self._baixar(ind.URL_SGS_PERIODO.format(
                codigo=ind.SGS_META_SELIC, inicio=inicio.strftime('%d/%m/%Y'), fim=agora.strftime('%d/%m/%Y')))
            mes = self._baixar(ind.URL_SGS.format(codigo=ind.SGS_IPCA_MES, n=3))
            doze = self._baixar(ind.URL_SGS.format(codigo=ind.SGS_IPCA_12M, n=3))
            dados = ind.montar(selic, mes, doze, agora.date(), agora)
        except (requests.RequestException, ValueError, ind.IndicadoresInvalidos) as erro:
            print(f'AVISO: indicadores não atualizados ({erro}); vale o arquivo anterior.', file=sys.stderr)
            return
        texto = json.dumps(dados, ensure_ascii=False, indent=2) + '\n'
        ind.ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
        ind.ARQUIVO.write_bytes(texto.encode('utf-8'))   # LF, como os demais arquivos de dados
        self.stdout.write(
            f"Indicadores gravados: Selic {dados['selic_meta']}% (desde {dados['selic_desde']}), "
            f"IPCA {dados['ipca_referencia']}: {dados['ipca_mes']}% no mês, {dados['ipca_12m']}% em 12 meses."
        )
