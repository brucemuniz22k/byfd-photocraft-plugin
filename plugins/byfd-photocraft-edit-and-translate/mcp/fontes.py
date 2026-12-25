"""Fontes instaladas por categoria e folha de amostras (para a skill font-finder)."""
import os
import re

import texto

CATEGORIAS = [
    ('hq', ('comic', 'manga', 'anime', 'wild words', 'wildwords', 'komika', 'lula borges', 'blambot', 'anime ace',
            'badaboom', 'sound', 'sfx', 'kirby', 'digital strip', 'smack', 'balloon', 'letter')),
    ('manuscrita', ('script', 'brush', 'hand', 'marker', 'pen', 'signature', 'calligraph', 'ink', 'chalk',
                    'scrawl', 'casual', 'kristen', 'segoe print', 'mistral', 'vivaldi', 'freestyle')),
    ('titulo', ('title', 'display', 'impact', 'poster', 'bangers', 'black', 'heavy', 'ultra', 'stencil',
                'headline', 'cooper', 'showcard', 'jokerman', 'chiller', 'bauhaus', 'broadway', 'algerian')),
    ('serifa', ('times', 'garamond', 'georgia', 'serif', 'roman', 'cambria', 'bodoni', 'book', 'century',
                'palatino', 'baskerville', 'constantia', 'rockwell')),
    ('sem_serifa', ('arial', 'helvetica', 'sans', 'segoe', 'calibri', 'verdana', 'tahoma', 'gothic', 'franklin',
                    'trebuchet', 'candara', 'corbel', 'bahnschrift', 'noto', 'roboto', 'open', 'lato')),
]


def categoria(familia):
    n = familia.lower()
    for cat, chaves in CATEGORIAS:
        if any(c in n for c in chaves):
            return cat
    return 'outra'


def listar(args):
    idx = texto.indice_fontes()
    cat_pedida = args.get('categoria')
    busca = (args.get('busca') or '').lower()
    out = {}
    for k, estilos in sorted(idx.items()):
        fam = next(iter(estilos.values()))[2]
        cat = categoria(fam)
        if cat_pedida and cat != cat_pedida:
            continue
        if busca and busca not in k:
            continue
        out.setdefault(cat, []).append({'familia': fam, 'estilos': sorted(estilos)})
    lula = texto.estilos_da_familia(texto.FONTE_SUGERIDA)
    res = {'total': sum(len(v) for v in out.values()), 'por_categoria': {c: len(v) for c, v in out.items()},
           'lula_borges': lula or 'não instalada', 'fontes': out}
    if args.get('amostra'):
        fams = args.get('familias') or [f['familia'] for v in out.values() for f in v][:int(args.get('max') or 24)]
        res['amostra'] = amostra(fams, args.get('texto') or 'GARY & PIT  Especial de Natal  ÁÉÇÃÕ 123',
                                 args['amostra'], args.get('fundo'), args.get('cor'))
    return res


def amostra(familias, frase, caminho, fundo=None, cor=None):
    from PIL import Image, ImageDraw, ImageFont
    fundo = fundo or '#ffffff'
    cor = cor or '#000000'
    alt, larg, tam = 92, 1400, 54
    img = Image.new('RGB', (larg, alt * max(1, len(familias))), fundo)
    d = ImageDraw.Draw(img)
    rot = ImageFont.load_default()
    feitas, faltando = [], []
    n = 0
    for fam in familias:
        y = n * alt
        try:
            arq, ind, nome, est = texto.achar_fonte(fam, 'normal')
            f = ImageFont.truetype(arq, tam, index=ind)
        except Exception:
            faltando.append(fam)
            continue
        d.text((10, y + 4), f'{n + 1}. {nome} ({est})', fill='#888888', font=rot)
        d.text((10, y + 20), frase, fill=cor, font=f)
        d.line((0, y + alt - 1, larg, y + alt - 1), fill='#dddddd')
        feitas.append(nome)
        n += 1
    img.crop((0, 0, larg, max(alt, n * alt))).save(caminho)
    return {'arquivo': caminho, 'numeradas': feitas, 'nao_encontradas': faltando}
