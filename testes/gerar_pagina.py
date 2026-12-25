"""Gera uma página de mangá sintética com casos difíceis, e o gabarito de cada caso."""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1000, 1400
import os

# Fonte negrito para desenhar a página de teste: Windows primeiro, depois Linux e macOS.
_CANDIDATAS = [os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', 'arialbd.ttf'),
               '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
               '/Library/Fonts/Arial Bold.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf']
FONT = next((f for f in _CANDIDATAS if os.path.isfile(f)), None)
if FONT is None:
    sys.exit('Nenhuma fonte negrito encontrada (Arial Bold ou DejaVu Sans Bold).')


def main(out):
    img = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(img)
    # arte: retícula no quadro de baixo, "cabelo" (linhas) e um prédio
    a = np.asarray(img).copy()
    yy, xx = np.mgrid[0:H, 0:W]
    tone = ((xx % 6 < 3) & (yy % 6 < 3)) & (yy > 900)
    a[tone] = (60, 60, 60)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    for i in range(0, 1000, 14):
        d.line([(i, 0), (i + 300, 380)], fill=(30, 30, 30), width=2)
    d.rectangle([600, 950, 900, 1350], fill=(120, 90, 60))
    f = ImageFont.truetype(FONT, 30)
    gab = {}

    # 1) balão branco liso, borda preta
    d.ellipse([80, 420, 420, 640], fill='white', outline='black', width=4)
    d.multiline_text((250, 530), 'HELLO THERE\nMY FRIEND!', font=f, fill='black', anchor='mm', align='center')
    gab['liso'] = {'caixa': [150, 495, 200, 72], 'fundo': '#ffffff', 'texto': '#000000'}

    # 2) balão em degradê vertical (branco -> azul claro)
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).ellipse([520, 420, 920, 660], fill=255)
    grad = np.zeros((H, W, 3), np.float32)
    t = np.clip((yy - 420) / 240.0, 0, 1)[..., None]
    grad[:] = (1 - t) * np.array([255, 255, 255]) + t * np.array([150, 190, 250])
    a = np.asarray(img).astype(np.float32)
    mm = np.asarray(m)[..., None] > 0
    a = np.where(mm, grad, a)
    img = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.ellipse([520, 420, 920, 660], outline='black', width=4)
    d.multiline_text((720, 540), 'WHAT IS\nGOING ON?', font=f, fill=(20, 20, 90), anchor='mm', align='center')
    gab['degrade'] = {'caixa': [640, 505, 165, 72], 'de': '#ffffff', 'para': '#96befa', 'texto': '#141e5a'}

    # 3) texto sobre a arte com contorno branco
    f2 = ImageFont.truetype(FONT, 44)
    d.text((110, 150), 'BOOM CRASH', font=f2, fill='black', stroke_width=4, stroke_fill='white')
    gab['arte'] = {'caixa': [104, 150, 300, 62], 'texto': '#000000', 'contorno': '#ffffff'}

    # 4) balão com letra encostando na borda (balão estreito)
    d.ellipse([480, 700, 700, 860], fill='white', outline='black', width=3)
    d.multiline_text((590, 780), 'BESIDES\nTHAT', font=f, fill='black', anchor='mm', align='center')
    gab['estreito'] = {'caixa': [523, 745, 135, 70]}

    # 5) balão sem borda sobre fundo branco (aberto)
    d.multiline_text((850, 800), 'HMM...', font=f, fill='black', anchor='mm')
    gab['aberto'] = {'caixa': [795, 784, 110, 32]}
    img.save(out)
    json.dump(gab, open(out + '.json', 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1])
