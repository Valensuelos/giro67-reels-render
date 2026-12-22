"""Verificações locais que não usam WordPress nem credenciais."""
import sys
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import render


class RenderUnitTest(unittest.TestCase):
    def test_site_url(self):
        self.assertEqual(render.ensure_site('https://giro67.com.br/'),
                         'https://giro67.com.br')
        with self.assertRaises(ValueError):
            render.ensure_site('http://giro67.com.br')
        with self.assertRaises(ValueError):
            render.ensure_site('https://giro67.com.br.evil.test')

    def test_image_domain(self):
        self.assertEqual(
            render.ensure_media_url('https://giro67.com.br/wp-content/uploads/photo.jpg'),
            'https://giro67.com.br/wp-content/uploads/photo.jpg')
        with self.assertRaises(ValueError):
            render.ensure_media_url('https://127.0.0.1/secret')
        with self.assertRaises(ValueError):
            render.ensure_media_url('http://giro67.com.br/uploads/image.jpg')

    def test_content_wrap(self):
        canvas = Image.new('RGB', (render.WIDTH, render.HEIGHT))
        painter = render.ImageDraw.Draw(canvas)
        lines = render.wrapped_lines(painter, 'Notícia ' * 120, render.font(40), 700, 3)
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[-1].endswith('…'))

    def test_create_frame(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            path = str(Path(temp) / 'frame.png')
            photo = Image.new('RGBA', (1400, 900), '#4c8db2')
            meta = {'title': 'Teste de reportagem do portal',
                    'summary': 'Resumo curto para o Reels.'}
            render.make_frame(meta, path=path, photo=photo)
            with Image.open(path) as img:
                self.assertEqual(img.size, (1080, 1920))

    def test_fixed_headline_and_video_window(self):
        import tempfile
        from PIL import ImageDraw
        from news_layout import (headline_layout, TITLE_FONT_SIZE, TITLE_LINES,
                                 TITLE_Y, PHOTO_TOP, PHOTO_BOTTOM, TITLE_WIDTH,
                                 TITLE_HEIGHT)
        from video_media import frame_photo_bottom, make_overlay
        short = 'Giro 67 informa'
        long = ('Governo de Mato Grosso do Sul anuncia novas medidas '
                'para apoiar famílias atingidas pelas fortes chuvas '
                'em diversos municípios da região')
        canvas = Image.new('RGB', (1080,1920))
        painter = ImageDraw.Draw(canvas)
        ft, rows, step = headline_layout(painter, short)
        self.assertEqual(' '.join(rows), short)
        ft2, rows2, step2 = headline_layout(painter, long)
        self.assertEqual(ft.size, TITLE_FONT_SIZE)
        self.assertEqual(ft2.size, TITLE_FONT_SIZE)
        self.assertEqual(step, step2)
        self.assertLessEqual(len(rows2), TITLE_LINES)
        self.assertTrue(rows2[-1].endswith('…'))
        self.assertTrue(long.startswith(' '.join(rows2).rstrip('…')))
        for i, row in enumerate(rows2):
            left, top, right, bottom = painter.textbbox((0,0),row,font=ft2)
            self.assertLessEqual(right-left, TITLE_WIDTH)
            self.assertLessEqual(i*step2+bottom-top, TITLE_HEIGHT)
        with tempfile.TemporaryDirectory() as temp:
            frames=[]
            for index,title in enumerate((short,long)):
                frame=str(Path(temp)/f'frame{index}.png')
                overlay=str(Path(temp)/f'overlay{index}.png')
                render.make_frame({'title':title,'summary':'Resumo curto.'},
                                  path=frame,photo=canvas)
                self.assertEqual(frame_photo_bottom(frame), PHOTO_BOTTOM)
                make_overlay(frame,overlay)
                with Image.open(overlay) as im:
                    self.assertEqual(im.getpixel((500,PHOTO_TOP+20))[3],0)
                    self.assertEqual(im.getpixel((500,PHOTO_BOTTOM+20))[3],255)
                with Image.open(frame) as im:
                    self.assertEqual(im.getpixel((76,1432)), (237,23,56))
                    frames.append(im.crop((72,1462,976,1640)).tobytes())
            self.assertEqual(frames[0],frames[1])



if __name__ == '__main__':
    unittest.main()
