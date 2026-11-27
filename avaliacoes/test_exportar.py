import csv
import tempfile
from io import StringIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from avaliacoes.models import Avaliacao, AvaliacaoArtigo
from conteudo.models import Artigo


class ExportarAvaliacoesTests(TestCase):
    def test_exporta_csv_sem_nome_de_usuario(self):
        user = get_user_model().objects.create_user('maria', password='x')
        Avaliacao.objects.create(
            usuario=user, nota=4, faixa_etaria='26_35', sexo='F',
            experiencia_investimentos=2, conteudo_ajudou=5,
            faixa_renda_familiar='2000_5000', comentario='Bom; claro', consentimento=True)
        artigo = Artigo.objects.create(titulo='Juros', slug='juros', resumo='r', corpo='c')
        AvaliacaoArtigo.objects.create(artigo=artigo, ajudou=True, comentario='')

        with tempfile.TemporaryDirectory() as pasta:
            call_command('exportar_avaliacoes', saida=pasta, stdout=StringIO())
            texto = (Path(pasta) / 'avaliacoes.csv').read_text(encoding='utf-8-sig')
            linhas = list(csv.DictReader(StringIO(texto), delimiter=';'))
            self.assertEqual(len(linhas), 1)
            self.assertEqual(linhas[0]['nota_navegacao'], '4')
            self.assertEqual(linhas[0]['experiencia_investimentos_rotulo'],
                             'Iniciante (poupança, Tesouro Direto, CDB)')
            self.assertEqual(linhas[0]['logado'], 'sim')
            self.assertEqual(linhas[0]['comentario'], 'Bom; claro')
            self.assertNotIn('maria', texto)
            artigos = (Path(pasta) / 'avaliacoes_artigos.csv').read_text(encoding='utf-8-sig')
            self.assertIn('juros', artigos)

    def test_banco_vazio_nao_quebra(self):
        with tempfile.TemporaryDirectory() as pasta:
            call_command('exportar_avaliacoes', saida=pasta, stdout=StringIO())
            self.assertTrue((Path(pasta) / 'avaliacoes.csv').exists())
