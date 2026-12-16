import json
import tempfile
from datetime import date, datetime, timedelta
from io import StringIO
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

import requests
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from conteudo.models import Artigo
from core import indicadores


class HomeTests(TestCase):
    def test_home_tem_destaque_da_analise_de_acoes(self):
        response = self.client.get(reverse('core:home'))

        self.assertContains(response, 'Análise de ações')
        self.assertContains(response, f'href="{reverse("estudo_caso:index")}"')

    def test_home_tem_links_para_todos_os_artigos_e_simuladores(self):
        response = self.client.get(reverse('core:home'))

        self.assertContains(response, f'href="{reverse("conteudo:lista")}" class="fq-ver-todos"')
        self.assertContains(response, f'href="{reverse("simuladores:index")}" class="fq-ver-todos"')

    def test_home_mostra_os_tres_publicados_mais_recentes(self):
        agora = timezone.now()
        for numero in range(4):
            artigo = Artigo.objects.create(
                titulo=f'Artigo {numero}', slug=f'artigo-{numero}', resumo='Resumo.',
                corpo='Corpo.', status=Artigo.Status.PUBLICADO,
            )
            # Datas explícitas: criados no mesmo instante, a ordem ficaria ao acaso.
            Artigo.objects.filter(pk=artigo.pk).update(publicado_em=agora + timedelta(days=numero))
        Artigo.objects.create(
            titulo='Rascunho', slug='rascunho', resumo='Resumo.', corpo='Corpo.',
            status=Artigo.Status.RASCUNHO,
        )

        response = self.client.get(reverse('core:home'))

        recentes = list(response.context['artigos_recentes'])
        self.assertEqual(len(recentes), 3)
        self.assertNotIn('rascunho', [artigo.slug for artigo in recentes])
        self.assertNotIn('artigo-0', [artigo.slug for artigo in recentes])

    def test_rodape_tem_aviso_de_conteudo_educacional(self):
        response = self.client.get(reverse('core:home'))

        self.assertContains(response, 'Não é recomendação de investimento')


class SaudeTests(TestCase):
    def test_responde_ok_sem_consultar_o_banco(self):
        with self.assertNumQueries(0):
            response = self.client.get(reverse('core:saude'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b'ok')


class SeoTests(TestCase):
    """Descrição, prévia de link, robots.txt, sitemap e favicon (09/11/2026)."""

    def test_pagina_tem_descricao_e_previa_da_propria_rota(self):
        html = self.client.get(reverse('simuladores:juros_compostos')).content.decode()
        self.assertIn('<meta name="description" content="Simule quanto um valor inicial', html)
        self.assertIn('og:title" content="Simulador de juros compostos', html)
        self.assertIn('og:image" content="http://testserver/static/img/previa.png"', html)

    def test_artigo_usa_titulo_e_resumo_proprios(self):
        Artigo.objects.create(
            titulo='Título do artigo', slug='titulo-do-artigo', resumo='Resumo do artigo.',
            corpo='Corpo.', status=Artigo.Status.PUBLICADO,
        )
        html = self.client.get('/artigos/titulo-do-artigo/').content.decode()
        self.assertIn('og:title" content="Título do artigo"', html)
        self.assertIn('<meta name="description" content="Resumo do artigo.">', html)

    def test_canonical_ignora_a_query_string(self):
        html = self.client.get('/artigos/?categoria=RENDA_FIXA').content.decode()
        self.assertIn('<link rel="canonical" href="http://testserver/artigos/">', html)

    def test_robots_bloqueia_a_analise_e_aponta_o_sitemap(self):
        texto = self.client.get('/robots.txt').content.decode()
        self.assertIn('Disallow: /estudo-caso/analise/', texto)
        self.assertIn('Disallow: /estudo-caso/aviso/', texto)
        self.assertIn('Sitemap: http://testserver/sitemap.xml', texto)

    def test_sitemap_lista_publicados_e_esconde_rascunho(self):
        for slug, status in (('publicado', Artigo.Status.PUBLICADO), ('rascunho', Artigo.Status.RASCUNHO)):
            Artigo.objects.create(titulo=slug, slug=slug, resumo='R.', corpo='C.', status=status)
        xml = self.client.get('/sitemap.xml').content.decode()
        self.assertIn('/artigos/publicado/', xml)
        self.assertNotIn('/artigos/rascunho/', xml)
        self.assertIn('/simuladores/juros-compostos/', xml)

    def test_favicon_redireciona_para_o_arquivo_estatico(self):
        r = self.client.get('/favicon.ico')
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r['Location'].endswith('favicon.ico'))


class VersaoEstaticoTests(TestCase):
    """Sufixo ?v= nos CSS/JS só em desenvolvimento (09/11/2026)."""

    @override_settings(DEBUG=False)
    def test_sem_sufixo_em_producao(self):
        html = self.client.get(reverse('core:home')).content.decode()
        self.assertNotIn('site.css?v=', html)

    @override_settings(DEBUG=True)
    def test_com_sufixo_em_desenvolvimento(self):
        html = self.client.get(reverse('core:home')).content.decode()
        self.assertIn('site.css?v=', html)


class SobreTests(TestCase):
    def test_sobre_abre_com_os_blocos_e_os_links(self):
        response = self.client.get(reverse('core:sobre'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Por que o portal existe')
        self.assertContains(response, 'O que você encontra aqui')
        self.assertContains(response, 'Marcos Vinicius Pagliarini')
        self.assertContains(response, 'https://www.linkedin.com/in/pagliarinimvp/')
        for rota in ('estudo_caso:index', 'conteudo:lista', 'simuladores:index'):
            self.assertContains(response, f'href="{reverse(rota)}"')

    def test_sobre_tem_titulo_proprio_e_link_no_menu(self):
        response = self.client.get(reverse('core:home'))
        self.assertContains(response, f'href="{reverse("core:sobre")}"')

        response = self.client.get(reverse('core:sobre'))
        self.assertContains(response, '<title>Sobre — Portal FinQuant</title>', html=False)


class IndicadoresTests(SimpleTestCase):
    """Indicadores do Banco Central (3.10): lógica pura e comando, sem rede."""

    HOJE = date(2026, 12, 15)
    AGORA = datetime(2026, 12, 15, 21, 0)

    SELIC = [
        {'data': '16/09/2026', 'valor': '14.00'},
        {'data': '17/09/2026', 'valor': '13.75'},
        {'data': '15/12/2026', 'valor': '13.75'},
        {'data': '27/01/2027', 'valor': '13.75'},   # a série 432 traz datas futuras
        {'data': '28/01/2027', 'valor': '99.00'},   # futuro: tem de ser ignorado, mesmo fora da faixa
    ]
    IPCA_MES = [{'data': '01/10/2026', 'valor': '0.14'}, {'data': '01/11/2026', 'valor': '0.36'}]
    IPCA_12M = [{'data': '01/10/2026', 'valor': '4.63'}, {'data': '01/11/2026', 'valor': '4.82'}]

    def test_ultimo_valor_ignora_datas_futuras(self):
        data, valor = indicadores.ultimo_valor(self.SELIC, self.HOJE, indicadores.FAIXA_SELIC)
        self.assertEqual((data, valor), (date(2026, 12, 15), 13.75))

    def test_vigente_desde_e_o_inicio_da_sequencia_final(self):
        self.assertEqual(indicadores.vigente_desde(self.SELIC, self.HOJE), date(2026, 9, 17))

    def test_montar_junta_as_tres_series(self):
        d = indicadores.montar(self.SELIC, self.IPCA_MES, self.IPCA_12M, self.HOJE, self.AGORA)
        self.assertEqual(d['selic_meta'], 13.75)
        self.assertEqual(d['selic_desde'], '2026-09-17')
        self.assertEqual((d['ipca_mes'], d['ipca_12m'], d['ipca_referencia']), (0.36, 4.82, '2026-11'))
        self.assertEqual(d['consultado_em'], '2026-12-15T21:00:00')

    def test_recusa_valor_fora_da_faixa(self):
        with self.assertRaises(indicadores.IndicadoresInvalidos):
            indicadores.ultimo_valor([{'data': '15/12/2026', 'valor': '99'}], self.HOJE, indicadores.FAIXA_SELIC)

    def test_recusa_resposta_fora_do_formato(self):
        for ruim in ([{'data': '2026-12-15', 'valor': '1'}], [{'valor': '1'}], [{'data': '15/12/2026', 'valor': 'x'}], []):
            with self.assertRaises(indicadores.IndicadoresInvalidos):
                indicadores.ultimo_valor(ruim, self.HOJE, indicadores.FAIXA_SELIC)

    def test_recusa_ipca_de_meses_diferentes(self):
        mes = [{'data': '01/11/2026', 'valor': '0.36'}]
        doze = [{'data': '01/10/2026', 'valor': '4.63'}]
        with self.assertRaises(indicadores.IndicadoresInvalidos):
            indicadores.montar(self.SELIC, mes, doze, self.HOJE, self.AGORA)

    def test_ler_devolve_none_sem_arquivo_ou_com_arquivo_ruim(self):
        with tempfile.TemporaryDirectory() as pasta:
            self.assertIsNone(indicadores.ler(Path(pasta) / 'nao_existe.json'))
            ruim = Path(pasta) / 'ruim.json'
            ruim.write_text('{nao e json', encoding='utf-8')
            self.assertIsNone(indicadores.ler(ruim))
            incompleto = Path(pasta) / 'incompleto.json'
            incompleto.write_text('{"selic_meta": 13.75}', encoding='utf-8')
            self.assertIsNone(indicadores.ler(incompleto))
            mes_ruim = Path(pasta) / 'mes_ruim.json'
            dados = indicadores.montar(self.SELIC, self.IPCA_MES, self.IPCA_12M, self.HOJE, self.AGORA)
            mes_ruim.write_text(json.dumps(dados), encoding='utf-8')
            self.assertIsNotNone(indicadores.ler(mes_ruim))
            mes_ruim.write_text(json.dumps({**dados, 'ipca_referencia': '2026-13'}), encoding='utf-8')
            self.assertIsNone(indicadores.ler(mes_ruim))

    def test_comando_grava_o_arquivo(self):
        respostas = {'432': self.SELIC, '433': self.IPCA_MES, '13522': self.IPCA_12M}

        def falso_get(url, timeout):
            codigo = url.split('sgs.')[1].split('/')[0]
            resposta = mock.Mock()
            resposta.raise_for_status.return_value = None
            resposta.json.return_value = respostas[codigo]
            return resposta

        with tempfile.TemporaryDirectory() as pasta:
            destino = Path(pasta) / 'indicadores.json'
            with mock.patch.object(indicadores, 'ARQUIVO', destino), \
                    mock.patch('core.management.commands.atualizar_indicadores.requests.get', falso_get), \
                    mock.patch('core.management.commands.atualizar_indicadores.datetime') as relogio:
                relogio.now.return_value = datetime(2026, 12, 15, 21, 0, tzinfo=ZoneInfo('America/Sao_Paulo'))
                call_command('atualizar_indicadores', stdout=StringIO())
            self.assertEqual(indicadores.ler(destino)['selic_meta'], 13.75)

    def test_comando_com_api_fora_do_ar_mantem_o_arquivo_anterior(self):
        with tempfile.TemporaryDirectory() as pasta:
            destino = Path(pasta) / 'indicadores.json'
            destino.write_text('antigo', encoding='utf-8')
            erro = StringIO()
            with mock.patch.object(indicadores, 'ARQUIVO', destino), \
                    mock.patch('core.management.commands.atualizar_indicadores.requests.get',
                               side_effect=requests.ConnectionError('sem rede')), \
                    mock.patch('sys.stderr', erro):
                call_command('atualizar_indicadores', stdout=StringIO())   # não levanta erro
            self.assertEqual(destino.read_text(encoding='utf-8'), 'antigo')
            self.assertIn('AVISO', erro.getvalue())


class GlossarioPaginaTests(TestCase):
    """Página /glossario/ (3.9, 15/12/2026)."""

    def setUp(self):
        # As migrações de dados já criam os artigos reais no banco de teste; aqui só valem os do teste.
        Artigo.objects.all().delete()

    def _artigo(self, slug, status=Artigo.Status.PUBLICADO, termo='Selic'):
        corpo = f'<p>Texto.</p><aside class="fq-glossario"><dl><dt>{termo}</dt><dd>Taxa básica.</dd></dl></aside>'
        return Artigo.objects.create(titulo=f'Artigo {slug}', slug=slug, resumo='r', corpo=corpo, status=status)

    def test_mostra_termo_ancora_e_link_do_artigo(self):
        self._artigo('a')
        resposta = self.client.get(reverse('core:glossario'))
        html = resposta.content.decode()
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('id="selic"', html)
        self.assertIn('Taxa básica.', html)
        self.assertIn('href="/artigos/a/"', html)

    def test_sem_termos_mostra_a_mensagem_de_pagina_vazia(self):
        resposta = self.client.get(reverse('core:glossario'))
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('conforme os artigos forem publicados', resposta.content.decode())

    def test_termo_de_rascunho_nao_aparece(self):
        self._artigo('r', status=Artigo.Status.RASCUNHO, termo='Segredo')
        self.assertNotIn('Segredo', self.client.get(reverse('core:glossario')).content.decode())

    def test_sitemap_lista_o_glossario(self):
        self.assertIn('/glossario/', self.client.get('/sitemap.xml').content.decode())
