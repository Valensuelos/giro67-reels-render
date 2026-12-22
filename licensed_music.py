"""Carrega a trilha licenciada da hospedagem do portal."""
import base64
import os
import subprocess
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

MAX_BYTES = 8 * 1024 * 1024
HOSTS = ('giro67.com.br', 'www.giro67.com.br')


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Redirecionamento da trilha não permitido.')


def _request(url, auth):
    parsed = urllib.parse.urlsplit(url)
    path = urllib.parse.unquote(parsed.path)
    if (parsed.scheme != 'https' or parsed.hostname not in HOSTS
            or parsed.port not in (None, 443) or parsed.username
            or parsed.password or parsed.fragment or parsed.query
            or '..' in path.split('/') or '\\' in path
            or not path.lower().endswith(('.mp3', '.m4a'))):
        raise ValueError('URL da trilha inválida.')
    headers = {'User-Agent': 'Giro67-Reels-Renderer/1.4'}
    if path.startswith('/wp-content/uploads/') and not auth:
        # Biblioteca de mídia do próprio portal, sem enviar credenciais.
        pass
    elif auth and ':' in auth and auth.split(':', 1)[0]:
        token = base64.b64encode(auth.encode('utf-8')).decode('ascii')
        headers['Authorization'] = 'Basic ' + token
    else:
        raise ValueError('Autenticação da trilha não configurada.')
    return urllib.request.Request(url, headers=headers)


def prepare_music(seconds, filename):
    """Retorna False sem configuração; falhas são tratadas pelo chamador."""
    url = os.environ.get('ANR_SOUNDTRACK_URL', '').strip()
    if not url:
        return False
    auth = os.environ.get('ANR_SOUNDTRACK_AUTH', '')
    req = _request(url, auth)
    duration = max(3.0, min(45.0, float(seconds)))
    fade_start = max(0.0, duration-1.2)
    try:
        volume = max(0, min(100, int(os.environ.get('ANR_SOUNDTRACK_VOLUME', '72')))) / 100.0
    except ValueError:
        volume = 0.72
    opener = urllib.request.build_opener(_NoRedirect)
    with tempfile.TemporaryDirectory(prefix='anr-music-') as tmp:
        source = Path(tmp)/('source' + Path(urllib.parse.urlsplit(url).path).suffix.lower())
        target = Path(tmp)/'music.wav'
        with opener.open(req, timeout=15) as response:
            data = response.read(MAX_BYTES+1)
        if not 1024 <= len(data) <= MAX_BYTES:
            raise ValueError('Tamanho inválido da trilha.')
        source.write_bytes(data)
        subprocess.run([
            'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
            '-stream_loop', '-1', '-i', str(source), '-map', '0:a:0',
            '-t', str(duration),
            '-af', f'volume={volume:.2f},afade=t=in:d=0.20,afade=t=out:st={fade_start:.3f}:d=1.20',
            '-ac', '2', '-ar', '44100', '-c:a', 'pcm_s16le', str(target)
        ], check=True, timeout=45, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        Path(filename).write_bytes(target.read_bytes())
    return True
