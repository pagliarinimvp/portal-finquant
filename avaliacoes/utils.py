import hashlib

from django.core.cache import cache

from .models import Avaliacao

# Marca na sessão quem já enviou uma avaliação, para barrar a segunda resposta
# de quem não está logado (o usuário logado é barrado pelo banco).
CHAVE_SESSAO_AVALIOU = 'avaliacao_enviada'


def ja_avaliou(request):
    """Diz se quem fez a requisição já respondeu a avaliação.

    Evita respostas duplicadas, que distorcem as médias da análise do TCC.
    Para anônimos vale só no mesmo navegador (a sessão dura duas semanas);
    na exportação, as duplicadas restantes ainda precisam ser filtradas.
    """
    if request.session.get(CHAVE_SESSAO_AVALIOU):
        return True
    if request.user.is_authenticated:
        return Avaliacao.objects.filter(usuario=request.user).exists()
    return False


# Ids dos artigos que o visitante já avaliou nesta sessão ("Este artigo te ajudou?").
CHAVE_SESSAO_ARTIGOS = 'artigos_avaliados'


def avaliou_artigo(request, artigo):
    """Diz se quem fez a requisição já respondeu sobre este artigo (um voto por artigo)."""
    if artigo.pk in request.session.get(CHAVE_SESSAO_ARTIGOS, []):
        return True
    if request.user.is_authenticated:
        from .models import AvaliacaoArtigo
        return AvaliacaoArtigo.objects.filter(artigo=artigo, usuario=request.user).exists()
    return False


def envio_repetido(request, segundos=10):
    """Diz se o mesmo envio (mesmo navegador, mesma página e mesmo conteúdo) já chegou há pouco.

    Trava do duplo clique (06/12/2026): a marca na sessão só vale depois que a primeira resposta
    termina, e um segundo clique antes disso passava (IDs 18 e 22 da análise do TCC). O
    `cache.add` só grava se a chave não existe, então o segundo envio idêntico em até `segundos`
    é recusado. Cache local do processo: basta porque o gunicorn roda com 1 worker (render.yaml).
    """
    encaminhado = request.META.get('HTTP_X_FORWARDED_FOR', '')
    ip = encaminhado.split(',')[0].strip() or request.META.get('REMOTE_ADDR', '')
    campos = sorted((k, tuple(v)) for k, v in request.POST.lists() if k != 'csrfmiddlewaretoken')
    marca = repr((ip, request.META.get('HTTP_USER_AGENT', ''), request.path, campos))
    chave = 'envio-avaliacao:' + hashlib.sha256(marca.encode('utf-8')).hexdigest()
    return not cache.add(chave, True, segundos)


def marcar_artigo_avaliado(request, artigo):
    request.session[CHAVE_SESSAO_ARTIGOS] = request.session.get(CHAVE_SESSAO_ARTIGOS, []) + [artigo.pk]
