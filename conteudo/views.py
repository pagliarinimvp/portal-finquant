import json
from datetime import date, datetime

from django.utils.safestring import mark_safe
from django.views.generic import DetailView, ListView

from avaliacoes.utils import avaliou_artigo
from core import indicadores

from .models import Artigo
from .templatetags.conteudo_extras import capa_url

AUTOR = 'Marcos Vinicius Pagliarini'
AUTOR_LINKEDIN = 'https://www.linkedin.com/in/pagliarinimvp/'


class ArtigoListView(ListView):
    model = Artigo
    template_name = 'conteudo/artigo_list.html'
    context_object_name = 'artigos'
    paginate_by = 9

    def get_queryset(self):
        artigos = Artigo.objects.filter(status=Artigo.Status.PUBLICADO)
        # Categoria desconhecida na URL é ignorada: mostra a lista inteira.
        self.categoria_atual = self.request.GET.get('categoria', '')
        if self.categoria_atual in Artigo.Categoria.values:
            artigos = artigos.filter(categoria=self.categoria_atual)
        else:
            self.categoria_atual = ''
        return artigos

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['categorias'] = Artigo.Categoria.choices
        contexto['categoria_atual'] = self.categoria_atual
        return contexto


class ArtigoDetailView(DetailView):
    model = Artigo
    template_name = 'conteudo/artigo_detail.html'
    context_object_name = 'artigo'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def get_queryset(self):
        if self.request.user.is_staff:
            return Artigo.objects.all()
        return Artigo.objects.filter(status=Artigo.Status.PUBLICADO)

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        # Prévia do link (Google, WhatsApp): o próprio artigo, não o padrão do site.
        contexto['seo_titulo'] = self.object.titulo
        contexto['seo_descricao'] = self.object.resumo
        contexto['seo_tipo'] = 'article'   # as datas e a seção ficam em extra_head do template
        contexto['ja_avaliou_artigo'] = avaliou_artigo(self.request, self.object)
        contexto['url_absoluta'] = self.request.build_absolute_uri(self.object.get_absolute_url())
        contexto['leia_tambem'] = self._leia_tambem(self.object)
        url_capa = capa_url(self.object.capa)
        if url_capa:
            contexto['seo_imagem'] = self.request.build_absolute_uri(url_capa)
            contexto['seo_imagem_alt'] = self.object.capa_alt
        if self.object.status == Artigo.Status.PUBLICADO:
            contexto['jsonld_artigo'] = self._jsonld(self.object, contexto)
            contexto['indicadores'] = self._indicadores()
        return contexto

    @staticmethod
    def _indicadores():
        """Caixa 'Indicadores do Banco Central' (3.10): None se o arquivo não existe ou está ruim."""
        d = indicadores.ler()
        if not d:
            return None
        ano, mes = d['ipca_referencia'].split('-')
        return {
            'selic_meta': d['selic_meta'],
            'selic_desde': date.fromisoformat(d['selic_desde']),
            'ipca_mes': d['ipca_mes'],
            'ipca_12m': d['ipca_12m'],
            'ipca_ref': date(int(ano), int(mes), 1),
            'consultado_em': datetime.fromisoformat(d['consultado_em']),
        }

    @staticmethod
    def _jsonld(artigo, contexto):
        """Dados estruturados schema.org Article (06/12/2026), para o Google mostrar data e imagem.

        Sai já escapado para dentro de <script>: '<', '>' e '&' viram \\uXXXX, então um título com
        '</script>' não fecha a tag.
        """
        dados = {
            '@context': 'https://schema.org',
            '@type': 'Article',
            'headline': artigo.titulo,
            'description': artigo.resumo,
            'mainEntityOfPage': contexto['url_absoluta'],
            'articleSection': artigo.get_categoria_display(),
            'inLanguage': 'pt-BR',
            'author': {
                '@type': 'Person',
                'name': AUTOR,
                'url': AUTOR_LINKEDIN,
            },
            'publisher': {'@type': 'Organization', 'name': 'Portal FinQuant'},
        }
        if contexto.get('seo_imagem'):
            dados['image'] = [contexto['seo_imagem']]
        if artigo.publicado_em:
            dados['datePublished'] = artigo.publicado_em.isoformat()
        modificado = artigo.revisado_em or artigo.publicado_em
        if modificado:
            dados['dateModified'] = modificado.isoformat()
        texto = json.dumps(dados, ensure_ascii=False)
        texto = texto.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
        return mark_safe(texto)

    @staticmethod
    def _leia_tambem(artigo, quantidade=3):
        """Até 3 artigos publicados: primeiro os da mesma categoria, depois os mais recentes."""
        publicados = Artigo.objects.filter(status=Artigo.Status.PUBLICADO).exclude(pk=artigo.pk)
        escolhidos = list(publicados.filter(categoria=artigo.categoria)[:quantidade])
        if len(escolhidos) < quantidade:
            outros = publicados.exclude(pk__in=[a.pk for a in escolhidos]).exclude(categoria=artigo.categoria)
            escolhidos += list(outros[:quantidade - len(escolhidos)])
        return escolhidos
