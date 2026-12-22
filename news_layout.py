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
TITLE_Y, TITLE_HEIGHT, TITLE_LINES = 1192, 248, 3
TITLE_X, TITLE_WIDTH = 104, 870


def headline_rows(draw, title, ft, width=TITLE_WIDTH):
    """Quebra todo o título, sem reticências ou limite de caracteres."""
    rows = []
    line = ''
    for word in title.split():
        candidate = (line + ' ' + word).strip()
        if draw.textlength(candidate, font=ft) <= width-4:
            line = candidate
            continue
        if line:
            rows.append(line)
        line = ''
        while draw.textlength(word, font=ft) > width-4:
            n = len(word)
            while n > 1 and draw.textlength(word[:n], font=ft) > width-4:
                n -= 1
            rows.append(word[:n])
            word = word[n:]
        line = word
    if line:
        rows.append(line)
    return rows


def headline_layout(draw, title, summary=''):
    """Área e fonte fixas; encurta o texto, nunca a janela de mídia."""
    ft = face(TITLE_FONT_SIZE, True)
    step = round(TITLE_FONT_SIZE * 1.10)

    def fit(value):
        rows = headline_rows(draw, value, ft)
        if not rows or len(rows) > TITLE_LINES:
            return None
        for i, row in enumerate(rows):
            left, top, right, bottom = draw.textbbox((0,0), row, font=ft)
            if right-left > TITLE_WIDTH or i*step+bottom-top > TITLE_HEIGHT:
                return None
        return rows

    rows = fit(title)
    if rows:
        return ft, rows, step

    # Uma frase completa do próprio título é preferível ao corte.
    sentences = re.split(r'(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ])', title)
    if len(sentences) > 1 and len(sentences[0].split()) >= 5:
        rows = fit(sentences[0])
        if rows:
            return ft, rows, step

    # Sem inferir fatos: preserva palavras originais e sinaliza a abreviação.
    words = title.split()
    for n in range(len(words)-1, 0, -1):
        prefix = ' '.join(words[:n]).rstrip(' ,;:-–—')
        if prefix:
            rows = fit(prefix+'…')
            if rows:
                return ft, rows, step

    # Caso excepcional (uma palavra sem espaços longa demais).
    # Usa uma frase da descrição somente se couber integralmente.
    for sentence in re.split(r'(?<=[.!?])\s+', summary):
        if len(sentence.split()) >= 4:
            rows = fit(sentence)
            if rows:
                return ft, rows, step
    prefix = words[0] if words else title
    for n in range(len(prefix), 0, -1):
        rows = fit(prefix[:n]+'…')
        if rows:
            return ft, rows, step
    return ft, ['Notícia do Giro 67'], step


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
