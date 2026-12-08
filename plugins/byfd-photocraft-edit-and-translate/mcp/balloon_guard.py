"""Confina a camada de limpeza ao interior dos balões.

Problema que resolve: limpar com retângulos brancos (select.rect + edit.fill) faz o
branco vazar por cima da borda do balão e da arte em volta, principalmente em
balões ovais, estreitos ou com pontas.

Como funciona:
1. Lê a imagem ORIGINAL do arquivo da página (o caminho do documento).
2. Para cada camada de texto, acha o balão branco que está embaixo dela e calcula o
   interior do balão (região branca + buracos pequenos, que são as letras originais).
   Camadas de texto que não estão dentro de um balão (texto sobre a arte) ficam de fora.
3. Pinta de PRETO, na máscara da camada "Limpeza", uma faixa em volta de cada balão
   (fora do interior). Ali a limpeza fica escondida e a página original aparece:
   a borda do balão e a arte voltam exatamente como eram.

Precisa de numpy, scipy e Pillow no Python do plugin.
Uso pela linha de comando (com o PhotoCraft aberto):
  python balloon_guard.py --doc 4 [--layer Limpeza] [--band 30] [--dry] [--preview p.png]
"""
import json
import sys

try:
    import numpy as np
    from PIL import Image
    from scipy import ndimage as ndi
except ImportError as e:  # pragma: no cover
    np = None
    _IMPORT_ERROR = e


def _disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def compute(path, text_bounds, band=30, white=200, close=7, opening=4, max_hole=15000, min_cover=0.6, exclude_pad=10, protect=()):
    """Devolve (F, interiors, used, skipped). F = pixels onde a limpeza deve ser escondida."""
    if np is None:
        raise RuntimeError(f'balloon_guard precisa de numpy, scipy e Pillow: {_IMPORT_ERROR}')
    g = np.asarray(Image.open(path).convert('L'))
    H, W = g.shape
    # abertura: corta "pontes" finas de branco entre o balão e a arte clara em volta
    # (cabelo, pontas do balão). Encolher o interior é seguro: só devolve o original.
    # O componente final usa o branco cru perto da parte aberta, para não perder o
    # branco fino entre as letras e a borda.
    raw = g >= white
    lab, _ = ndi.label(ndi.binary_opening(raw, _disk(opening)) if opening else raw)
    interiors = np.zeros((H, W), bool)
    done = {}
    used, skipped = [], []
    pad = close + 2
    for name, (x, y, w, h) in text_bounds:
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            skipped.append(name)
            continue
        sub = lab[y0:y1, x0:x1]
        ids, counts = np.unique(sub[sub > 0], return_counts=True)
        if not len(ids):
            skipped.append(name)
            continue
        k = int(ids[np.argmax(counts)])
        if k not in done:
            ys, xs = np.nonzero(lab == k)
            by0, by1 = max(0, ys.min() - pad), min(H, ys.max() + pad + 1)
            bx0, bx1 = max(0, xs.min() - pad), min(W, xs.max() + pad + 1)
            core = lab[by0:by1, bx0:bx1] == k
            if opening:
                core = raw[by0:by1, bx0:bx1] & ndi.binary_dilation(core, _disk(opening + 1))
                cl, _ = ndi.label(core)
                ids2, c2 = np.unique(cl[cl > 0], return_counts=True)
                core = cl == ids2[np.argmax(c2)]
            comp = np.pad(core, pad)
            closed = ndi.binary_closing(comp, _disk(close))
            holes = ndi.binary_fill_holes(closed) & ~closed
            hl, hn = ndi.label(holes)
            if hn:
                sizes = ndi.sum(holes, hl, range(1, hn + 1))
                small = np.zeros(hn + 1, bool)
                small[1:] = sizes <= max_hole
                closed |= small[hl]
            # close=7 também cobre letras que encostam na borda (ex.: "BESIDES" largo):
            # assim a máscara não devolve pedaços do texto original.
            filled = closed[pad:-pad, pad:-pad]
            done[k] = (by0, by1, bx0, bx1, filled)
        by0, by1, bx0, bx1, filled = done[k]
        full = np.zeros((H, W), bool)
        full[by0:by1, bx0:bx1] = filled
        if full[y0:y1, x0:x1].mean() < min_cover:
            skipped.append(name)
            continue
        interiors |= full
        used.append(name)
    if not interiors.any():
        return np.zeros((H, W), bool), interiors, used, skipped
    dist = ndi.distance_transform_edt(~interiors)
    F = (dist > 0) & (dist <= band)
    # texto fora de balão (limpo de propósito sobre a arte): não mexer
    names = dict(text_bounds)
    for n in skipped:
        x, y, w, h = names[n]
        F[max(0, y - exclude_pad):y + h + exclude_pad, max(0, x - exclude_pad):x + w + exclude_pad] = False
    # áreas protegidas: texto original que atravessava a borda do balão (a limpeza ali é proposital)
    for x, y, w, h in protect or ():
        F[max(0, y):y + h, max(0, x):x + w] = False
    return F, interiors, used, skipped


def strokes_from(F):
    """Cobre F com traços em zigue-zague (uma lista de pontos por traço)."""
    chains, open_ = [], []
    for y in range(F.shape[0]):
        row = F[y]
        if not row.any():
            open_ = []
            continue
        d = np.diff(np.concatenate(([0], row.view(np.int8), [0])))
        runs = list(zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0] - 1))
        new_open = []
        claimed = set()
        for a, b in runs:
            hits = [i for i, (pa, pb, ci) in enumerate(open_) if pa <= b + 1 and a <= pb + 1]
            if len(hits) == 1 and hits[0] not in claimed:
                ci = open_[hits[0]][2]
                claimed.add(hits[0])
            else:
                ci = len(chains)
                chains.append([])
            chains[ci].append((a, b, y))
            new_open.append((a, b, ci))
        open_ = new_open
    out = []
    for ch in chains:
        pts = []
        for i, (a, b, y) in enumerate(ch):
            seg = [(a, y), (b, y)] if i % 2 == 0 else [(b, y), (a, y)]
            for px, py in seg:
                pts.append([float(px) + 0.5, float(py) + 0.5, 1.0])
        if len(pts) == 2 and pts[0][:2] == pts[1][:2]:
            pts[1][0] += 0.01
        out.append(pts)
    return out


def apply(ch, document=None, layer_name='Limpeza', band=30, dry=False, preview=None, **kw):
    if kw.get('protect'):
        kw['protect'] = [tuple(int(v) for v in r) for r in kw['protect']]
    ex = lambda c, p=None: ch.call('engine.execute', {'command': c, 'params': p or {}})
    if document is not None:
        ex('document.activate', {'document': document})
    doc = ex('document.inspect', {} if document is None else {'document': document})
    layers = doc['layers']
    target = next((l for l in layers if l['name'] == layer_name), None)
    if not target:
        raise RuntimeError(f'Camada "{layer_name}" não encontrada em {doc["name"]}.')
    texts = [(l['name'], tuple(l['bounds'])) for l in layers if l['kind'] == 'Type' and l.get('visible', True)]
    F, interiors, used, skipped = compute(doc['path'], texts, band=band, **kw)
    strokes = strokes_from(F)
    info = {'documento': doc['name'], 'baloes_com_texto': used, 'fora_de_balao': skipped,
            'pixels_escondidos': int(F.sum()), 'tracos': len(strokes)}
    if preview:
        g = np.asarray(Image.open(doc['path']).convert('RGB')).copy()
        g[interiors] = (g[interiors] * 0.6 + np.array([0, 120, 255]) * 0.4).astype(np.uint8)
        g[F] = (g[F] * 0.4 + np.array([255, 0, 0]) * 0.6).astype(np.uint8)
        Image.fromarray(g).save(preview)
        info['preview'] = preview
    if dry or not strokes:
        return info
    ex('layer.select', {'layer': target['id']})
    if not target.get('hasMask'):
        ex('layer.layerMask.revealAll', {'layer': target['id']})
    for pts in strokes:
        ex('paint.stroke', {'points': pts, 'size': 1.6, 'hardness': 1, 'opacity': 1, 'flow': 1,
                            'color': '#000000', 'mode': 'normal', 'target': 'mask', 'zoom': 1})
    return info


def main(argv):
    import argparse
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from photocraft_mcp import CH
    ap = argparse.ArgumentParser()
    ap.add_argument('--doc', type=int)
    ap.add_argument('--layer', default='Limpeza')
    ap.add_argument('--band', type=int, default=30)
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--preview')
    ap.add_argument('--white', type=int, default=200)
    ap.add_argument('--protect', default='', help='x,y,w,h;x,y,w,h (texto que atravessa a borda)')
    a = ap.parse_args(argv)
    prot = [[int(v) for v in r.split(',')] for r in a.protect.split(';') if r.strip()]
    print(json.dumps(apply(CH, a.doc, a.layer, a.band, a.dry, a.preview, white=a.white, protect=prot),
                     ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1:])
