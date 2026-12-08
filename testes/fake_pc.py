"""PhotoCraft de mentira: aceita os comandos que o plugin usa, confere os parâmetros contra a
documentação dos comandos (lida do código-fonte do PhotoCraft) e desenha o resultado, para testar o
fluxo inteiro sem o programa."""
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import raster

PERMITIDOS = {
    'document.inspect': {'document'},
    'document.activate': {'document', 'offset'},
    'layer.select': {'layer', 'mode', 'makeVisible', 'deselect'},
    'layer.duplicate': {'layer', 'inPlace', 'withLinks', 'name', 'document', 'documentName'},
    'select.lasso': {'points', 'mode', 'antiAlias', 'feather', 'polygonal', 'historyName'},
    'edit.fill': {'contents', 'color', 'pattern', 'colorAdaptation', 'mode', 'opacity', 'preserveTransparency'},
    'paint.gradient': {'from', 'to', 'style', 'colors', 'gradient', 'stops', 'transparency', 'method', 'smoothness',
                       'reverse', 'dither', 'opacity', 'mode', 'layer', 'target', 'classic'},
    'select.deselect': set(),
    'type.create': {'x', 'y', 'text', 'box', 'name', 'align', 'orientation', 'aboveSelected', 'font', 'fontStyle',
                    'weight', 'italic', 'size', 'color', 'tracking', 'leading', 'baselineShift'},
    'type.edit': {'layer', 'text', 'replace', 'runs', 'box', 'point', 'move', 'transform', 'antialias', 'name', 'kerning'},
    'layer.layerStyle.stroke': {'size', 'position', 'color', 'from', 'to', 'method', 'smoothness', 'style', 'angle',
                                'opacity', 'blend', 'overprint', 'add'},
    'paint.remove': {'points', 'size', 'hardness', 'opacity', 'flow', 'spacing', 'smoothing', 'layer', 'target', 'strokes',
                     'closeLoops', 'sampleAllLayers', 'newLayer'},
    'edit.contentAwareFill': {'sampling', 'margin', 'area', 'channel', 'samplingStrokes', 'fillEdits', 'sampleAllLayers',
                              'colorAdaptation', 'rotationAdaptation', 'scale', 'mirror', 'output', 'layer', 'seed'},
    'layer.layerMask.revealAll': {'layer'},
    'paint.stroke': {'points', 'size', 'hardness', 'opacity', 'flow', 'color', 'mode', 'target', 'zoom', 'layer'},
}
FONTES = {}


def hexrgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


class FakePC:
    def __init__(self, path, fontes=None, remove_falha=False):
        self.path = path
        im = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
        self.H, self.W = im.shape[:2]
        self.layers = [{'id': 1, 'name': 'Background', 'kind': 'Pixel', 'img': im, 'alpha': np.ones(im.shape[:2])}]
        self.active = 1
        self.sel = None
        self.next = 2
        self.log = []
        self.fontes = fontes or {}
        self.remove_falha = remove_falha
        self.abertos = []

    def lay(self, i):
        return next(l for l in self.layers if l['id'] == i)

    def call(self, method, params=None):
        params = params or {}
        self.log.append((method, params))
        if method == 'engine.commands':
            return [{'id': k, 'enabled': True} for k in PERMITIDOS]
        if method == 'app.open':
            self.abertos.append(params['path'])
            return {'path': params['path'], 'name': params['path'].split('/')[-1], 'warnings': []}
        assert method == 'engine.execute', method
        c, p = params['command'], params.get('params') or {}
        extra = set(p) - PERMITIDOS[c]
        assert not extra, f'{c}: parâmetro desconhecido {extra}'
        return getattr(self, 'c_' + c.replace('.', '_'))(p)

    # --- comandos
    def c_document_inspect(self, p):
        ls = []
        for l in reversed(self.layers):
            d = {'id': l['id'], 'name': l['name'], 'kind': l['kind'], 'visible': True, 'hasMask': False,
                 'bounds': l.get('bounds', [0, 0, self.W, self.H])}
            if l['kind'] == 'Type':
                d['text'] = {'text': l['text'], 'font': l['font'], 'sizePt': l['size']}
            ls.append(d)
        return {'name': 'pagina.png', 'path': self.path, 'width': self.W, 'height': self.H, 'resolution': 72,
                'layers': ls, 'activeLayer': self.active}

    def c_document_activate(self, p):
        return {'document': p['document']}

    def c_layer_select(self, p):
        self.lay(p['layer'])
        self.active = p['layer']
        return {}

    def c_layer_duplicate(self, p):
        src = self.lay(p['layer'])
        n = {'id': self.next, 'name': p.get('name', src['name'] + ' copy'), 'kind': src['kind'],
             'img': src['img'].copy(), 'alpha': src['alpha'].copy()}
        i = self.layers.index(src)
        self.layers.insert(i + 1, n)
        self.next += 1
        self.active = n['id']
        return {'layer': n['id']}

    def c_select_lasso(self, p):
        assert p.get('polygonal') is True and len(p['points']) >= 3
        m = raster.centros((self.H, self.W), [(p['points'], False)])
        mode = p.get('mode', 'replace')
        if mode == 'replace' or self.sel is None:
            self.sel = m if mode != 'subtract' else np.zeros_like(m)
        elif mode == 'add':
            self.sel |= m
        elif mode == 'subtract':
            self.sel &= ~m
        return {'selected': bool(self.sel.any())}

    def c_select_deselect(self, p):
        self.sel = None
        return {}

    def c_edit_fill(self, p):
        l = self.lay(self.active)
        assert l['kind'] == 'Pixel' and self.sel is not None
        l['img'][self.sel] = hexrgb(p['color'])
        return {}

    def c_paint_gradient(self, p):
        l = self.lay(p.get('layer', self.active))
        assert self.sel is not None
        (x0, y0), (x1, y1) = p['from'], p['to']
        c0, c1 = hexrgb(p['colors'][0]), hexrgb(p['colors'][-1])
        yy, xx = np.nonzero(self.sel)
        d = np.array([x1 - x0, y1 - y0], float)
        t = ((xx + 0.5 - x0) * d[0] + (yy + 0.5 - y0) * d[1]) / (d @ d)
        t = np.clip(t, 0, 1)[:, None]
        l['img'][yy, xx] = (1 - t) * c0 + t * c1
        return {}

    def c_type_create(self, p):
        fam = p['font']
        arq = self.fontes[(fam, p.get('fontStyle'))]
        px = p['size']  # 72 dpi
        f = ImageFont.truetype(arq, max(1, int(round(px))))
        img = Image.new('RGBA', (self.W, self.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        lead = p['leading']
        for i, linha in enumerate(p['text'].split('\n')):
            d.text((p['x'], p['y'] + i * lead), linha, font=f, fill=p['color'], anchor='ms')
        a = np.asarray(img)
        ys, xs = np.nonzero(a[..., 3])
        b = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        n = {'id': self.next, 'name': p.get('name', p['text'][:20]), 'kind': 'Type', 'rgba': a, 'text': p['text'],
             'font': fam, 'size': p['size'], 'bounds': [b[0], b[1], b[2] - b[0], b[3] - b[1]], 'p': p}
        self.layers.append(n)
        self.next += 1
        self.active = n['id']
        return {'layer': n['id'], 'boundsLTRB': b, 'bounds': b}

    def c_type_edit(self, p):
        l = self.lay(p['layer'])
        l['text'] = p['text']
        return {}

    def c_layer_layerStyle_stroke(self, p):
        l = self.lay(self.active)
        assert l['kind'] == 'Type'
        from scipy import ndimage as ndi
        a = l['rgba'].astype(np.float32)
        m = a[..., 3] > 0
        anel = ndi.binary_dilation(m, iterations=p['size']) & ~m
        c = hexrgb(p['color'])
        a[anel, :3] = c
        a[anel, 3] = 255
        l['rgba'] = a.astype(np.uint8)
        return {}

    def c_paint_remove(self, p):
        if self.remove_falha:
            raise RuntimeError('paint.remove: falha simulada')
        assert p.get('closeLoops') and p['strokes']
        l = self.lay(p['layer'])
        m = np.zeros((self.H, self.W), bool)
        for s in p['strokes']:
            pts = [q[:2] for q in s['points']]
            m |= raster.centros((self.H, self.W), [(pts, False)])
        self._inpaint(l, m)
        return {'damage': [0, 0, 0, 0]}

    def c_edit_contentAwareFill(self, p):
        assert self.sel is not None
        self._inpaint(self.lay(p['layer']), self.sel)
        return {}

    def _inpaint(self, l, m):
        from scipy import ndimage as ndi
        img = l['img']
        known = ~m
        for _ in range(60):
            if known.all():
                break
            acc = np.zeros_like(img)
            cnt = np.zeros(img.shape[:2])
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                sh = np.roll(np.roll(img * known[..., None], dy, 0), dx, 1)
                k = np.roll(np.roll(known, dy, 0), dx, 1)
                acc += sh
                cnt += k
            new = (~known) & (cnt > 0)
            img[new] = acc[new] / cnt[new][:, None]
            known = known | new
        del ndi

    def c_layer_layerMask_revealAll(self, p):
        return {}

    def c_paint_stroke(self, p):
        return {}

    # --- resultado
    def composto(self):
        out = np.zeros((self.H, self.W, 3), np.float32)
        for l in self.layers:
            if l['kind'] == 'Pixel':
                out = l['img'].copy()
            else:
                a = l['rgba'].astype(np.float32)
                al = a[..., 3:4] / 255
                out = out * (1 - al) + a[..., :3] * al
        return Image.fromarray(out.clip(0, 255).astype(np.uint8))


if __name__ == '__main__':
    print(json.dumps(sorted(PERMITIDOS)))
