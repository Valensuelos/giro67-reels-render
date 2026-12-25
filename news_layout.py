"""Compositor editorial Giro 67; geometria compartilhada com vídeo."""
import re
import urllib.error
from PIL import Image, ImageDraw, ImageFont, ImageOps, PngImagePlugin
from photo_quality import prepare_photo

WIDTH, HEIGHT = 1080, 1920
PHOTO_TOP, PHOTO_BOTTOM = 403, 1151
NAVY, RED, WHITE = '#07172f', '#ed1738', '#ffffff'


def face(size, bold=False):
    name = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    try:
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/' + name, size)
    except OSError:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            return ImageFont.load_default(size=size)


def gradient(w, h, a, b):
    s = Image.new('RGB', (1, h))
    s.putdata([tuple(round(x+(z-x)*y/max(1,h-1)) for x,z in zip(a,b)) for y in range(h)])
    return s.resize((w,h)).convert('RGBA')


def photo_overlay(im, photo_bottom=PHOTO_BOTTOM):
    """Só desenha na janela fotográfica; preserva transparência para vídeo."""
    grad = Image.new('RGBA', (1, 220))
    grad.putdata([(5,16,35,round(220*(y/219)**2)) for y in range(220)])
    im.alpha_composite(grad.resize((WIDTH,220)), (0, photo_bottom-220))
    d = ImageDraw.Draw(im)
    d.rectangle((0,PHOTO_TOP,WIDTH,PHOTO_TOP+5), fill=RED)
    d.rectangle((0,photo_bottom-7,WIDTH,photo_bottom-1), fill=RED)
    d.rounded_rectangle((72,photo_bottom-98,455,photo_bottom-31), radius=8, fill=RED)
    d.text((94,photo_bottom-82),'ÚLTIMAS NOTÍCIAS',font=face(33,True),fill=WHITE)


TITLE_FONT_SIZE = 76
SUMMARY_FONT_SIZE = 38


def _text_block(draw, value, x, y, width, height, size, max_lines, bold, fill, wrap):
    """Tipografia fixa em todos os Reels; excesso de texto recebe reticências."""
    ft = face(size, bold)
    step = round(size * 1.10)
    limit = max(1, min(max_lines, 1 + (height - size) // step))
    rows = wrap(draw, value, ft, width, limit)
    for i, row in enumerate(rows):
        a, b, c, e = draw.textbbox((0, 0), row, font=ft)
        draw.text((x-a, y+i*step-b), row, font=ft, fill=fill)


MIN_PHOTO_BOTTOM = PHOTO_BOTTOM
TITLE_Y, TITLE_HEIGHT, TITLE_LINES = 1192, 248, 4
TITLE_X, TITLE_WIDTH = 104, 870


def headline_rows(draw, title, ft, width=TITLE_WIDTH):
    """Quebra apenas entre palavras; nunca fragmenta uma palavra."""
    rows, line = [], ''
    for word in title.split():
        if draw.textlength(word, font=ft) > width - 4:
            return []
        candidate = (line + ' ' + word).strip()
        if draw.textlength(candidate, font=ft) <= width - 4:
            line = candidate
        else:
            if line:
                rows.append(line)
            line = word
    if line:
        rows.append(line)
    return rows


HEADLINE_MIN_SIZE = 56
HEADLINE_SIZES = (76, 72, 68, 64, 60, HEADLINE_MIN_SIZE)
_ELLIPSIS = re.compile(r'\u2026|\.{2,}')
_ABBREVIATION = re.compile(r'\b(?:Dr|Dra|Sr|Sra|Prof|Profa|Av|Gov|Dep|Pres|etc|n|art|ex|pág|min|seg)\.$|\b[A-Z]\.$', re.I)
_STOPWORDS = frozenset('a o as os de da do das dos em no na nos nas ao aos por para com um uma uns umas e ou que se sua seu suas seus mais após sobre entre pelo pela pelos pelas nesta neste foi são ser'.split())


def _complete_sentences(value):
    """Frases fechadas por pontuação, sem reticências ou trechos cortados."""
    text = ' '.join(str(value or '').split())
    start = 0
    for match in re.finditer(r'[.!?]+(?=\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9“"]|$)', text):
        sentence = text[start:match.end()].strip()
        if _ABBREVIATION.search(sentence):
            continue
        start = match.end()
        if not _ELLIPSIS.search(sentence) and len(sentence.split()) >= 5:
            yield sentence


def _keywords(value):
    return {w for w in re.findall(r'[^\W\d_]+', value.casefold(), re.UNICODE)
            if len(w) >= 3 and w not in _STOPWORDS}


def headline_layout(draw, title, summary=''):
    """Mantém a janela editorial fixa e nunca publica um título cortado."""
    title = ' '.join(str(title or '').split())

    def fit(value, sizes=HEADLINE_SIZES):
        if not value or _ELLIPSIS.search(value):
            return None
        for size in sizes:
            ft = face(size, True)
            step = round(size * 1.10)
            rows = headline_rows(draw, value, ft)
            if not rows or len(rows) > TITLE_LINES:
                continue
            if all(
                right-left <= TITLE_WIDTH and i*step+bottom-top <= TITLE_HEIGHT
                for i, row in enumerate(rows)
                for left, top, right, bottom in [draw.textbbox((0, 0), row, font=ft)]
            ):
                return ft, rows, step
        return None

    # A manchete original sempre tem prioridade. Só a composição tipográfica
    # pode variar dentro da mesma janela; foto, resumo e rodapé não se movem.
    original = fit(title)
    if original:
        return original

    # Se o original tiver duas frases, sua primeira frase completa pode servir
    # de manchete, desde que caiba inteira.
    for sentence in _complete_sentences(title):
        if not title.startswith(sentence):
            break
        alternative = fit(sentence)
        if alternative:
            return alternative
        break

    # Alternativa editorial extraída de uma frase completa da própria matéria.
    # Exige assunto em comum; não inventa nomes, números ou fatos.
    keywords = _keywords(title)
    candidates = []
    for sentence in _complete_sentences(summary):
        shared = len(keywords & _keywords(sentence))
        if shared >= 2:
            alternative = fit(sentence)
            if alternative:
                candidates.append((shared, -len(sentence), alternative))
    if candidates:
        return max(candidates, key=lambda item: item[:2])[2]

    # Último recurso: tenta o título integral com fonte ainda legível.
    original = fit(title, (52, 48))
    if original:
        return original

    # Em caso excepcional, a geração falha em vez de publicar frase mutilada.
    raise ValueError('Manchete longa sem alternativa editorial completa que caiba no campo fixo.')


def make_news_frame(meta,path,photo,logo,image_from_url,safe_text,font,wrapped_lines,write_lines):
    raw_title=str(meta.get('title') or '')
    title=safe_text(raw_title,len(raw_title))
    summary=safe_text(meta.get('summary'),800)
    if not title or not summary:
        raise ValueError('Título e resumo são obrigatórios')
    if photo is None: photo=image_from_url(meta['image_url'])
    if logo is None and meta.get('logo_url'):
        try: logo=image_from_url(meta['logo_url'])
        except (ValueError,OSError,urllib.error.URLError):
            print('Logo indisponível; usando nome do portal.')
    im=gradient(WIDTH,HEIGHT,(6,19,43),(10,36,76))
    d=ImageDraw.Draw(im)
    d.polygon([(0,0),(335,0),(0,250)],fill='#102f5a')
    d.polygon([(0,0),(158,0),(0,119)],fill=RED)
    d.polygon([(1080,0),(1080,370),(880,370)],fill='#12305a')
    d.line((1050,24,925,325),fill='#244676',width=3)
    d.line((1015,24,890,325),fill='#244676',width=3)
    if logo is not None:
        logo=logo.convert('RGBA'); box=logo.getchannel('A').getbbox()
        if box: logo=logo.crop(box)
        logo.thumbnail((740,165),Image.Resampling.LANCZOS)
        im.alpha_composite(logo,((WIDTH-logo.width)//2,118+(165-logo.height)//2))
    else:
        d.text((540,198),'GIRO 67',font=face(114,True),fill=WHITE,anchor='mm')
    d=ImageDraw.Draw(im)
    d.text((540,318),'INFORMAÇÃO EM TEMPO REAL',font=face(30,True),fill='#d7e7fa',anchor='mm')
    ft,rows,step=headline_layout(d,title,summary)
    photo_bottom=PHOTO_BOTTOM
    photo=prepare_photo(photo,(WIDTH,photo_bottom-PHOTO_TOP))
    im.alpha_composite(photo.convert('RGBA'),(0,PHOTO_TOP))
    photo_overlay(im,photo_bottom)
    d=ImageDraw.Draw(im)
    title_y=TITLE_Y
    d.rectangle((72,1190,82,1433),fill=RED)
    for i,row in enumerate(rows):
        a,b,_,_=d.textbbox((0,0),row,font=ft)
        d.text((TITLE_X-a,title_y+i*step-b),row,font=ft,fill=WHITE)
    d.line((72,1462,976,1462),fill='#3b5678',width=2)
    _text_block(d,summary,72,1491,876,143,SUMMARY_FONT_SIZE,3,False,'#e1ebf8',wrapped_lines)
    d.rounded_rectangle((72,1663,920,1747),radius=12,fill=RED)
    d.text((98,1681),'GIRO67.COM.BR',font=face(40,True),fill=WHITE)
    d.text((889,1698),'LEIA MAIS  →',font=face(28,True),fill=WHITE,anchor='rm')
    d.line((72,1774,920,1774),fill='#354f76',width=2)
    info=PngImagePlugin.PngInfo()
    info.add_text('g67_photo_bottom',str(photo_bottom))
    im.convert('RGB').save(path,optimize=True,pnginfo=info)
