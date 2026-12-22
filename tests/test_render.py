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

    def test_complete_headline_and_video_window(self):
        import tempfile
        from PIL import ImageDraw
        from news_layout import headline_layout, TITLE_FONT_SIZE, PHOTO_TOP
        from video_media import frame_photo_bottom, make_overlay
        title = ('Governo de Mato Grosso do Sul anuncia novas medidas '
                 'para apoiar famílias atingidas pelas fortes chuvas '
                 'em diversos municípios da região')
        canvas = Image.new('RGB', (1080,1920))
        ft,rows,step,height,bottom,summary = headline_layout(ImageDraw.Draw(canvas),title)
        self.assertEqual(ft.size,TITLE_FONT_SIZE)
        self.assertEqual(' '.join(rows), title)
        self.assertGreater(len(rows),3)
        self.assertLess(bottom,1151)
        self.assertEqual((bottom-PHOTO_TOP)%2,0)
        with tempfile.TemporaryDirectory() as temp:
            frame=str(Path(temp)/'frame.png')
            overlay=str(Path(temp)/'overlay.png')
            render.make_frame({'title':title,'summary':'Resumo curto.'},
                              path=frame,photo=canvas)
            self.assertEqual(frame_photo_bottom(frame),bottom)
            make_overlay(frame,overlay)
            with Image.open(overlay) as im:
                self.assertEqual(im.getpixel((500,PHOTO_TOP+20))[3],0)
                self.assertEqual(im.getpixel((500,bottom+20))[3],255)


if __name__ == '__main__':
    unittest.main()
