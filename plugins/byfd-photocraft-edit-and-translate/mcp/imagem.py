"""Análise da página ORIGINAL (o arquivo aberto no PhotoCraft) para as ferramentas de limpeza,
cores e encaixe de texto.

Tudo aqui trabalha só com a imagem: não fala com o PhotoCraft. Precisa de numpy, scipy e Pillow.

Ideias principais:
- Interior do balão = região "lisa" (sem bordas fortes) ligada à caixa do texto. Funciona com balão
  branco, colorido e em degradê, porque o degradê é suave. As letras viram buracos, que são tapados.
- Cor do fundo = ajuste de um plano (cor = a + b·x + c·y) nos pixels do fundo. Se o plano quase não
  varia, o balão é liso; se varia, é degradê (e o plano dá as duas cores e a direção).
- Polígonos: o contorno exato dos pixels de uma máscara, para o Laço Poligonal do PhotoCraft.
"""
import math

try:
    import numpy as np
    from PIL import Image
    from scipy import ndimage as ndi
    _IMPORT_ERROR = None
except ImportError as e:  # pragma: no cover
    np = None
    _IMPORT_ERROR = e


def precisa_numpy():
    if np is None:
        raise RuntimeError(f'Esta ferramenta precisa de numpy, scipy e Pillow no Python do plugin '
                           f'(python -m pip install numpy scipy pillow): {_IMPORT_ERROR}')


def disco(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def hexcor(c):
    c = np.clip(np.round(np.asarray(c, float)), 0, 255).astype(int)
    return '#%02x%02x%02x' % tuple(int(v) for v in c[:3])


def dist_cor(a, b):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    return np.sqrt(((a - b) ** 2).sum(-1))


def caixa_ok(box, W, H):
    x, y, w, h = [int(round(v)) for v in box]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return None
    return x0, y0, x1, y1


class Pagina:
    """A página original carregada do disco, com os cálculos que são reaproveitados."""

    def __init__(self, path, liso=4.0):
        precisa_numpy()
        if not path:
            raise RuntimeError('O documento não tem arquivo no disco (doc["path"] vazio). '
                               'Abra a página a partir de um arquivo de imagem.')
        im = Image.open(path)
        im.load()
        self.rgb = np.asarray(im.convert('RGB')).astype(np.float32)
        self.H, self.W = self.rgb.shape[:2]
        self.lum = self.rgb @ np.array([0.299, 0.587, 0.114], np.float32)
        self.liso = liso
        self._lab = None

    # ---------- regiões lisas ----------
    def rotulos(self):
        """Rótulos das regiões lisas (inclinação < `liso` níveis por pixel), já sem pontes finas."""
        if self._lab is None:
            b = ndi.gaussian_filter(self.lum, 1.0)
            mag = np.hypot(ndi.sobel(b, 1), ndi.sobel(b, 0)) / 8.0
            lisa = mag < self.liso
            lisa = ndi.binary_opening(lisa, disco(2))
            self._lab, self._n = ndi.label(lisa)
            self._objs = ndi.find_objects(self._lab)
        return self._lab

    # ---------- balão ----------
    def _cor_rotulo(self, j, max_amostras=4000):
        sl = self._objs[j - 1]
        m = self._lab[sl] == j
        cols = self.rgb[sl][m]
        if len(cols) > max_amostras:
            cols = cols[np.random.default_rng(0).choice(len(cols), max_amostras, replace=False)]
        return np.median(cols, 0)

    def _juntar_tiras(self, comp, k, ids, c, dist_max=18.0, frac_min=0.1, area_max=9.0):
        """Soma a `comp` (rótulo k) as outras regiões lisas da caixa que são pedaços do mesmo balão
        (ex.: a metade de cima e a de baixo, separadas pelas linhas de texto).

        Um pedaço entra se tem a mesma cor de fundo, não é muito maior que a caixa e tem ao menos
        `frac_min` dos pixels dentro da caixa. Arte lisa que só encosta no canto da caixa (balão
        oval, caixa retangular) ou o balão vizinho que a caixa pega de raspão ficam com ~1-6%.
        Devolve (comp, local); local=False quando k é uma região grande (página, arte lisa)."""
        x0, y0, x1, y1 = c
        lim = area_max * (x1 - x0) * (y1 - y0)

        def area(s):
            return (s[0].stop - s[0].start) * (s[1].stop - s[1].start)

        if area(self._objs[k - 1]) > lim:
            return comp, False  # região grande: fica como estava
        cor_k = self._cor_rotulo(k)
        sub = self._lab[y0:y1, x0:x1]
        for j in ids:
            j = int(j)
            if j == k:
                continue
            sj = self._objs[j - 1]
            if area(sj) > lim:
                continue
            pedaco = self._lab[sj] == j
            if (sub == j).sum() < frac_min * pedaco.sum():
                continue
            if dist_cor(self._cor_rotulo(j), cor_k) > dist_max:
                continue
            comp[sj] |= pedaco
        return comp, True

    def _fechar(self, comp, c, fecho, buraco_max):
        """Interior do balão: fecho morfológico das regiões lisas e buracos (letras) tapados."""
        x0, y0, x1, y1 = c
        yy, xx = np.nonzero(comp)
        pad = fecho + 3
        by0, by1 = max(0, yy.min() - pad), min(self.H, yy.max() + pad + 1)
        bx0, bx1 = max(0, xx.min() - pad), min(self.W, xx.max() + pad + 1)
        core = np.pad(comp[by0:by1, bx0:bx1], pad)
        fechado = ndi.binary_closing(core, disco(fecho))
        cheio = ndi.binary_fill_holes(fechado)
        buracos = cheio & ~fechado
        hl, hn = ndi.label(buracos)
        if hn:
            caixa = np.zeros_like(core)
            cy0, cx0 = y0 - by0 + pad, x0 - bx0 + pad
            caixa[max(0, cy0 - 6):cy0 + (y1 - y0) + 6, max(0, cx0 - 6):cx0 + (x1 - x0) + 6] = True
            tam = ndi.sum(buracos, hl, range(1, hn + 1))
            na_caixa = ndi.sum(buracos & caixa, hl, range(1, hn + 1))
            tapar = np.zeros(hn + 1, bool)
            tapar[1:] = (tam <= buraco_max) | (na_caixa >= 0.5 * tam)
            fechado |= tapar[hl]
        interior = np.zeros((self.H, self.W), bool)
        interior[by0:by1, bx0:bx1] = fechado[pad:-pad, pad:-pad]
        return interior

    def balao(self, box, cobertura_min=0.25, fecho=5, buraco_max=15000, margem_aberto=None):
        """Interior do balão que contém a caixa de texto `box` [x, y, w, h].

        Devolve None quando a caixa não está num balão (texto sobre a arte), ou um dict com:
          interior: máscara (H×W) do interior, letras incluídas;
          fundo: máscara só dos pixels de fundo (sem letras), usada para medir a cor;
          bbox: (x0, y0, x1, y1) do interior; id: rótulo do balão; aberto: True se o balão não
          tem borda fechada e a limpeza foi limitada à volta do texto.
        """
        c = caixa_ok(box, self.W, self.H)
        if not c:
            return None
        x0, y0, x1, y1 = c
        lab = self.rotulos()
        sub = lab[y0:y1, x0:x1]
        ids, counts = np.unique(sub[sub > 0], return_counts=True)
        if not len(ids):
            return None
        k = int(ids[np.argmax(counts)])
        sl = self._objs[k - 1]
        comp = np.zeros((self.H, self.W), bool)
        comp[sl] = lab[sl] == k
        # Letras grandes com linhas juntas partem o interior do balão em tiras (o filtro de região
        # lisa corta os corredores estreitos entre as linhas e a borda). Junta as tiras de mesma cor
        # que tocam a caixa e não saem da vizinhança dela; o fecho abaixo religa as tiras.
        comp, local = self._juntar_tiras(comp, k, ids, (x0, y0, x1, y1))
        # texto denso cobre quase toda a caixa: num balão pequeno basta um pouco de fundo nela
        # (a checagem do interior, mais abaixo, é a que garante que é balão)
        if comp[y0:y1, x0:x1].mean() < (min(cobertura_min, 0.1) if local else cobertura_min):
            return None
        yy0, xx0 = np.nonzero(comp)
        ys = slice(int(yy0.min()), int(yy0.max()) + 1)
        xs = slice(int(xx0.min()), int(xx0.max()) + 1)
        area_bbox = (ys.stop - ys.start) * (xs.stop - xs.start)
        toca_borda = ys.start == 0 or xs.start == 0 or ys.stop == self.H or xs.stop == self.W
        aberto = area_bbox > 0.35 * self.W * self.H or (toca_borda and area_bbox > 0.08 * self.W * self.H)
        if aberto:
            # balão sem borda (ou que vaza para o fundo da página): só em volta do texto, e só se a
            # volta do texto for mesmo fundo liso (senão é texto sobre a arte)
            anel = np.zeros_like(comp)
            anel[max(0, y0 - 10):y1 + 10, max(0, x0 - 10):x1 + 10] = True
            anel[y0:y1, x0:x1] = False
            if (comp & anel).sum() < 0.85 * anel.sum():
                return None
            m = margem_aberto if margem_aberto is not None else int(0.35 * min(x1 - x0, y1 - y0)) + 8
            lim = np.zeros_like(comp)
            lim[max(0, y0 - m):y1 + m, max(0, x0 - m):x1 + m] = True
            comp &= lim
        fundo = comp.copy()
        interior = self._fechar(comp, (x0, y0, x1, y1), fecho, buraco_max)
        # letras = pixels da caixa fora das regiões lisas e bem mais escuros (ou claros) que o fundo
        lum_fundo = float(np.median(self.lum[comp]))
        escuro = (lab[y0:y1, x0:x1] == 0) & (np.abs(self.lum[y0:y1, x0:x1] - lum_fundo) > 60)
        # letras = traços escuros que não saem da caixa; borda do balão e traços da arte que entram
        # nos cantos da caixa atravessam a beirada dela e não contam
        tl, tn = ndi.label(escuro)
        if tn:
            beirada = np.unique(np.concatenate([tl[0], tl[-1], tl[:, 0], tl[:, -1]]))
            letras = escuro & ~np.isin(tl, beirada[beirada > 0])
        else:
            letras = escuro

        def cobre_letras(m):
            return float(m[y0:y1, x0:x1][letras].mean()) if letras.any() else 1.0

        # Letras grandes ou linhas juntas deixam faixas de texto que o fecho normal não tapa (sobraria
        # texto). Em balão pequeno, fecha com raios maiores, mas só DENTRO da caixa do texto (+4 px):
        # fora dela fica o fecho normal, para não cobrir pontas e bicos da borda do balão.
        if local and cobre_letras(interior) < 0.99:
            perto = np.zeros_like(interior)
            perto[max(0, y0 - 4):y1 + 4, max(0, x0 - 4):x1 + 4] = True
            base = interior
            for r in (8, 11, 14, 18, 24, 30):
                if r <= fecho:
                    continue
                interior = base | (self._fechar(comp, (x0, y0, x1, y1), r, buraco_max) & perto)
                if cobre_letras(interior) >= 0.99:
                    break
        cobre = cobre_letras(interior)
        # a caixa do texto tem que ficar dentro do balão; se não, é texto sobre a arte
        if interior[y0:y1, x0:x1].mean() < 0.8:
            return None
        yy, xx = np.nonzero(interior)
        return {'interior': interior, 'fundo': fundo, 'id': k, 'aberto': bool(aberto), 'cobre_letras': cobre,
                'bbox': (int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1)}

    # ---------- cor do fundo ----------
    def cor_fundo(self, fundo, interior=None, max_amostras=40000):
        """Ajusta um plano de cor nos pixels de fundo.

        Devolve {'liso': bool, 'cor': hex} ou, para degradê,
        {'liso': False, 'de': hex, 'para': hex, 'p0': [x, y], 'p1': [x, y], 'complexo': bool}.
        """
        ys, xs = np.nonzero(fundo)
        if len(ys) > max_amostras:
            sel = np.random.default_rng(0).choice(len(ys), max_amostras, replace=False)
            ys, xs = ys[sel], xs[sel]
        cols = self.rgb[ys, xs]
        med = np.median(cols, 0)
        A = np.stack([np.ones_like(xs, dtype=np.float64), xs.astype(np.float64), ys.astype(np.float64)], 1)
        coef, *_ = np.linalg.lstsq(A, cols.astype(np.float64), rcond=None)
        pred = A @ coef
        resid = float(np.sqrt(((cols - pred) ** 2).mean()))
        area = interior if interior is not None else fundo
        ay, ax = np.nonzero(area)
        lumc = coef @ np.array([0.299, 0.587, 0.114])
        g = np.array([lumc[1], lumc[2]])
        if np.hypot(*g) < 1e-9:
            return {'liso': True, 'cor': hexcor(med), 'ruido': round(resid, 1)}
        u = g / np.hypot(*g)
        proj = ax * u[0] + ay * u[1]
        i0, i1 = int(np.argmin(proj)), int(np.argmax(proj))
        p0 = np.array([ax[i0], ay[i0]], float)
        p1 = np.array([ax[i1], ay[i1]], float)
        variacao = float(abs((proj[i1] - proj[i0]) * np.hypot(*g)))
        if variacao < 10:
            return {'liso': True, 'cor': hexcor(med), 'ruido': round(resid, 1)}
        # direção "limpa": quase vertical/horizontal vira exatamente vertical/horizontal
        ang = math.degrees(math.atan2(u[1], u[0])) % 180
        c0 = coef[0] + coef[1] * p0[0] + coef[2] * p0[1]
        c1 = coef[0] + coef[1] * p1[0] + coef[2] * p1[1]
        if abs(ang - 90) < 12:
            cx = float(ax.mean())
            p0[0] = p1[0] = cx
        elif ang < 12 or ang > 168:
            cy = float(ay.mean())
            p0[1] = p1[1] = cy
        return {'liso': False, 'de': hexcor(c0), 'para': hexcor(c1),
                'p0': [round(float(p0[0]), 1), round(float(p0[1]), 1)],
                'p1': [round(float(p1[0]), 1), round(float(p1[1]), 1)],
                'variacao': round(variacao, 1), 'complexo': resid > 12, 'ruido': round(resid, 1)}

    # ---------- texto ----------
    def mascara_texto(self, box, fundo=None, limiar=55):
        """Pixels de letra (e contorno) dentro da caixa. Com `fundo` (máscara do fundo do balão), letra é
        tudo que não é fundo e destoa da cor do fundo; sem ele (texto sobre a arte), é o que destoa da
        cor da moldura da caixa."""
        c = caixa_ok(box, self.W, self.H)
        if not c:
            return None, None
        x0, y0, x1, y1 = c
        reg = self.rgb[y0:y1, x0:x1]
        if fundo is not None and fundo[y0:y1, x0:x1].any():
            ref = np.median(self.rgb[y0:y1, x0:x1][fundo[y0:y1, x0:x1]], 0)
            m = ~fundo[y0:y1, x0:x1] & (dist_cor(reg, ref) > limiar)
        else:
            borda = np.concatenate([reg[0], reg[-1], reg[:, 0], reg[:, -1]])
            # cor MAIS FREQUENTE da moldura (não a mediana): se um lado da caixa pega arte ou a borda
            # do balão, a mediana vira um cinza que não é o fundo e as letras saem trocadas
            q = (borda // 16).astype(int)
            chave = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]
            vals, cnt = np.unique(chave, return_counts=True)
            ref = np.median(borda[chave == vals[np.argmax(cnt)]], 0)
            m = dist_cor(reg, ref) > limiar
        full = np.zeros((self.H, self.W), bool)
        full[y0:y1, x0:x1] = m
        return full, ref

    def altura_letra(self, texto):
        """Altura típica das letras (px) de uma máscara de texto: mediana das alturas dos pedaços."""
        lab, n = ndi.label(texto)
        if not n:
            return None
        objs = ndi.find_objects(lab)
        hs = sorted(s[0].stop - s[0].start for s in objs if s is not None)
        hs = [h for h in hs if h >= 4]
        if not hs:
            return None
        # pontuação e acentos são menores: usa o percentil 70
        return float(hs[int(0.7 * (len(hs) - 1))])

    def cores_texto(self, texto, fundo_ref):
        """Cor do miolo das letras e, se houver, do contorno em volta delas."""
        if texto is None or not texto.any():
            return None, None
        miolo = ndi.binary_erosion(texto, disco(1))
        if miolo.sum() < 0.2 * texto.sum():
            miolo = texto
        # cor MAIS FREQUENTE do miolo (não a mediana): a máscara pode pegar um pedaço de arte junto
        # (ex.: lateral cinza ao lado do texto) e a mediana vira uma mistura que não é a das letras
        pix = self.rgb[miolo]
        q = (pix // 16).astype(int)
        chave = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]
        vals, cnt = np.unique(chave, return_counts=True)
        cor = np.median(pix[chave == vals[np.argmax(cnt)]], 0)
        contorno = None
        # contorno: anel em volta do miolo, de cor uniforme, diferente do miolo e (mais uniforme
        # que o que está em volta dele ou diferente do fundo)
        ys, xs = np.nonzero(texto)
        pad = 14
        y0, y1 = max(0, ys.min() - pad), min(self.H, ys.max() + pad + 1)
        x0, x1 = max(0, xs.min() - pad), min(self.W, xs.max() + pad + 1)
        rgb = self.rgb[y0:y1, x0:x1]
        nucleo = texto[y0:y1, x0:x1] & (dist_cor(rgb, cor) < 45)
        if nucleo.sum() > 30:
            anel = ndi.binary_dilation(nucleo, disco(3)) & ~ndi.binary_dilation(nucleo, disco(1))  # pula o antisserrilhado
            cc = np.median(rgb[anel], 0)
            unif = float((dist_cor(rgb[anel], cc) < 40).mean())
            fora = ndi.binary_dilation(nucleo, disco(9)) & ~ndi.binary_dilation(nucleo, disco(6))
            unif_fora = float((dist_cor(rgb[fora], cc) < 40).mean()) if fora.any() else 0.0
            if dist_cor(cc, cor) > 70 and unif > 0.75 and (unif - unif_fora > 0.1 or dist_cor(cc, fundo_ref) > 45):
                lim = max(0.7, (unif + unif_fora) / 2)
                larg, ant = 1, ndi.binary_dilation(nucleo, disco(1))
                for k in range(2, 10):
                    cam = ndi.binary_dilation(nucleo, disco(k))
                    casca = cam & ~ant
                    if not casca.any() or (dist_cor(rgb[casca], cc) < 40).mean() < lim:
                        break
                    larg, ant = k, cam
                if larg:
                    contorno = {'cor': hexcor(cc), 'largura_px': larg}
        return hexcor(cor), contorno


# ---------- polígonos ----------
def contornos(mask, simplificar=0):
    """Contornos exatos (nos cantos dos pixels) de uma máscara booleana.

    Devolve [(pontos, eh_buraco)], com pontos [[x, y], ...] em coordenadas do documento.
    Os contornos externos vêm antes dos buracos.
    """
    precisa_numpy()
    m = np.pad(mask.astype(bool), 1)
    ys, xs = np.nonzero(m[1:-1, 1:-1])
    if not len(ys):
        return []
    y0, y1 = ys.min(), ys.max() + 1
    x0, x1 = xs.min(), xs.max() + 1
    sub = m[y0:y1 + 2, x0:x1 + 2]
    # coordenadas: o pixel sub[r, c] corresponde ao pixel (x0 + c - 1, y0 + r - 1) do documento
    p = sub[1:-1, 1:-1]
    cima = p & ~sub[:-2, 1:-1]
    baixo = p & ~sub[2:, 1:-1]
    esq = p & ~sub[1:-1, :-2]
    dir_ = p & ~sub[1:-1, 2:]
    nxt = {}

    def add(a, b):
        nxt.setdefault(a, []).append(b)

    for r, c in zip(*np.nonzero(cima)):
        X, Y = int(x0 + c), int(y0 + r)
        add((X, Y), (X + 1, Y))
    for r, c in zip(*np.nonzero(dir_)):
        X, Y = int(x0 + c), int(y0 + r)
        add((X + 1, Y), (X + 1, Y + 1))
    for r, c in zip(*np.nonzero(baixo)):
        X, Y = int(x0 + c), int(y0 + r)
        add((X + 1, Y + 1), (X, Y + 1))
    for r, c in zip(*np.nonzero(esq)):
        X, Y = int(x0 + c), int(y0 + r)
        add((X, Y + 1), (X, Y))
    laços = []
    while nxt:
        start = next(iter(nxt))
        a = start
        pts = [a]
        prev_dir = None
        while True:
            outs = nxt.get(a)
            if not outs:
                break
            if len(outs) == 1 or prev_dir is None:
                b = outs.pop(0)
            else:
                # vértice em diagonal: vira à direita (mantém regiões que só se tocam na quina separadas)
                def giro(o):
                    d = (o[0] - a[0], o[1] - a[1])
                    return prev_dir[0] * d[1] - prev_dir[1] * d[0]
                outs.sort(key=giro, reverse=True)
                b = outs.pop(0)
            if not outs:
                del nxt[a]
            prev_dir = (b[0] - a[0], b[1] - a[1])
            if b == start:
                break
            pts.append(b)
            a = b
        if len(pts) >= 3:
            laços.append(pts)
    out = []
    for pts in laços:
        pts = _sem_colineares(pts)
        if simplificar:
            pts = _rdp_fechado(pts, simplificar)
        if len(pts) < 3:
            continue
        area = _area(pts)
        # arestas montadas no sentido horário da tela (y para baixo): externo tem área positiva
        out.append(([[float(x), float(y)] for x, y in pts], area < 0))
    out.sort(key=lambda t: t[1])
    return out


def _area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s / 2


def _sem_colineares(pts):
    out = []
    n = len(pts)
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) != 0:
            out.append(b)
    return out


def _rdp(pts, eps):
    if len(pts) < 3:
        return pts
    a, b = np.array(pts[0], float), np.array(pts[-1], float)
    ab = b - a
    nab = np.hypot(*ab)
    arr = np.array(pts[1:-1], float)
    if nab == 0:
        d = np.hypot(*(arr - a).T)
    else:
        d = np.abs(ab[0] * (arr[:, 1] - a[1]) - ab[1] * (arr[:, 0] - a[0])) / nab
    i = int(np.argmax(d))
    if d[i] > eps:
        esq = _rdp(pts[:i + 2], eps)
        dir_ = _rdp(pts[i + 1:], eps)
        return esq[:-1] + dir_
    return [pts[0], pts[-1]]


def _rdp_fechado(pts, eps):
    if len(pts) < 8:
        return pts
    # divide no ponto mais distante do primeiro para simplificar um laço fechado
    p0 = np.array(pts[0], float)
    d = [np.hypot(x - p0[0], y - p0[1]) for x, y in pts]
    k = int(np.argmax(d))
    a = _rdp(pts[:k + 1], eps)
    b = _rdp(pts[k:] + [pts[0]], eps)
    return a[:-1] + b[:-1]


def preencher_poligonos(shape, poligonos):
    """Rasteriza polígonos (como o Laço Poligonal sem suavização: pixel entra se o centro está dentro).
    Usado nos testes e na prévia."""
    precisa_numpy()
    from PIL import ImageDraw
    img = Image.new('L', (shape[1], shape[0]), 0)
    dr = ImageDraw.Draw(img)
    for pts, buraco in poligonos:
        dr.polygon([(x - 0.5, y - 0.5) for x, y in pts], fill=0 if buraco else 255)
    return np.asarray(img) > 0
