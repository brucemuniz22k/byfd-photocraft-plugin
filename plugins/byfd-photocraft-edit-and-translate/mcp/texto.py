"""Encaixe do texto traduzido no balão.

Mede o texto com a própria fonte (Pillow) e procura o MAIOR tamanho em que o texto cabe no formato
do balão: cada linha ganha a largura que o balão tem naquela altura (balão oval = linhas do meio mais
largas). Quebra palavras longas com hífen, em sílaba. Depois cria a camada de texto no PhotoCraft
(centralizada, caixa alta) com a cor e o contorno pedidos.
"""
import os
import re
import sys
import unicodedata

import imagem as I

ESTILOS = {
    'normal': ['Regular', 'Normal', 'Book', 'Roman', 'Medium'],
    'italico': ['Italic', 'Oblique', 'Regular Italic'],
    'negrito': ['Bold', 'Heavy', 'Black'],
    'negrito_italico': ['Bold Italic', 'BoldItalic', 'Bold Oblique', 'Heavy Italic', 'Black Italic'],
}

_FONTES = None


def pastas_fontes():
    ds = []
    if os.name == 'nt':
        ds.append(os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts'))
        la = os.environ.get('LOCALAPPDATA')
        if la:
            ds.append(os.path.join(la, 'Microsoft', 'Windows', 'Fonts'))
    elif sys.platform == 'darwin':
        ds += ['/System/Library/Fonts', '/Library/Fonts', os.path.expanduser('~/Library/Fonts')]
    else:
        ds += ['/usr/share/fonts', '/usr/local/share/fonts', os.path.expanduser('~/.fonts'),
               os.path.expanduser('~/.local/share/fonts')]
    extra = os.environ.get('PHOTOCRAFT_FONT_DIRS')
    if extra:
        ds = extra.split(os.pathsep) + ds
    return [d for d in ds if os.path.isdir(d)]


def indice_fontes():
    """{familia_minuscula: {estilo: (arquivo, indice, familia, estilo)}}"""
    global _FONTES
    if _FONTES is not None:
        return _FONTES
    from PIL import ImageFont
    idx = {}
    for d in pastas_fontes():
        for raiz, _, arqs in os.walk(d):
            for a in arqs:
                if not a.lower().endswith(('.ttf', '.otf', '.ttc')):
                    continue
                p = os.path.join(raiz, a)
                for i in range(8 if a.lower().endswith('.ttc') else 1):
                    try:
                        f = ImageFont.truetype(p, 12, index=i)
                    except Exception:
                        break
                    fam, est = f.getname()
                    if fam:
                        idx.setdefault(fam.lower(), {})[est or 'Regular'] = (p, i, fam, est or 'Regular')
    _FONTES = idx
    return idx


def _norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]', '', s)


def _classe_estilo(nome):
    """(negrito, itálico) de um nome de estilo, em inglês ou português, mesmo com acento estragado."""
    n = _norm(nome.replace('_', ' '))
    if nome in ESTILOS:  # nomes do plugin: normal, italico, negrito, negrito_italico
        return ('negrito' in nome, 'italico' in nome)
    negrito = any(p in n for p in ('bold', 'negrito', 'heavy', 'black', 'neg'))
    italico = any(p in n for p in ('lic', 'obliq', 'oblq', 'inclin'))  # italic, itálico, it?lico
    return (negrito, italico)


def estilos_da_familia(familia):
    idx = indice_fontes()
    f = idx.get(familia.lower())
    if f is None:
        alvo = _norm(familia)
        for k, v in idx.items():
            if _norm(k) == alvo:
                f = v
                break
    return sorted(f) if f else None


# Fonte sugerida: Lula Borges (licença própria, instalada à parte). Não é requisito: se ela não estiver
# instalada, usa a primeira desta lista que existir na máquina (fontes de HQ comuns e, por fim, as do sistema).
FONTE_SUGERIDA = 'Lula Borges'
FONTES_ALTERNATIVAS = ['Lula Borges', 'Anime Ace 2.0 BB', 'Anime Ace', 'CC Wild Words', 'Wild Words',
                       'Komika Axis', 'Komika Text', 'Bangers', 'Comic Neue', 'Comic Sans MS', 'Chalkboard SE',
                       'Arial', 'Helvetica', 'Segoe UI', 'DejaVu Sans', 'Liberation Sans', 'Noto Sans']


def escolher_fonte(familia=None, estilo='normal'):
    """Fonte para o texto: (arquivo, indice, familia, estilo, aviso).
    Com "familia" pedida explicitamente, usa ela (erro se não existir, como antes).
    Sem "familia", tenta a sugerida e as alternativas na ordem; se a família não tiver o estilo pedido,
    aceita o normal dela. aviso diz qual alternativa foi usada (None se foi a sugerida)."""
    if familia:
        return (*achar_fonte(familia, estilo), None)
    idx = indice_fontes()
    candidatas = FONTES_ALTERNATIVAS + sorted(idx)  # por último, qualquer fonte instalada
    for est in ([estilo, 'normal'] if estilo != 'normal' else ['normal']):
        for fam in candidatas:
            try:
                v = achar_fonte(fam, est)
            except RuntimeError:
                continue
            if _norm(fam) == _norm(FONTE_SUGERIDA):
                return (*v, None)
            aviso = (f'A fonte sugerida "{FONTE_SUGERIDA}" não está instalada; usei "{v[2]}" ({v[3]}). '
                     'Instale a Lula Borges ou passe "fonte" com outra de sua preferência.')
            return (*v, aviso)
    raise RuntimeError('Nenhuma fonte encontrada nas pastas de fontes do sistema.')


def achar_fonte(familia, estilo='normal'):
    idx = indice_fontes()
    fam = idx.get(familia.lower())
    if fam is None:
        alvo = _norm(familia)
        fam = next((v for k, v in idx.items() if _norm(k) == alvo), None)
    if fam is None:
        parecidas = sorted({v[2] for f in idx.values() for v in f.values()
                            if any(p and p in _norm(v[2]) for p in [_norm(w) for w in familia.split()])})[:12]
        raise RuntimeError(f'Fonte "{familia}" não encontrada nas pastas de fontes. '
                           + (f'Parecidas: {", ".join(parecidas)}.' if parecidas else
                              'Instale a fonte (para todos os usuários ou só para você) ou escolha outra.'))
    v = _estilo_na_familia(fam, estilo)
    if v is not None:
        return v
    # A família não tem o estilo: procura uma "irmã" instalada com o mesmo nome e um sufixo
    # (ex.: "Lula Borges" só tem itálicos, "Lula Borges 3" tem Normal/Italic/Bold/Bold Italic).
    alvo = _norm(familia)
    for k in sorted(idx):
        if k != familia.lower() and _norm(k).startswith(alvo) and _norm(k) != alvo:
            v = _estilo_na_familia(idx[k], estilo)
            if v is not None:
                return v
    if estilo == 'normal':
        raise RuntimeError(f'A fonte "{familia}" não tem estilo normal (só {", ".join(sorted(fam))}). '
                           'Escolha o estilo pedido ou outra fonte.')
    raise RuntimeError(f'A fonte "{familia}" não tem o estilo "{estilo}". Estilos instalados: {", ".join(sorted(fam))}.')


def _estilo_na_familia(fam, estilo):
    """O arquivo do estilo pedido numa família ({estilo: (arquivo, indice, familia, estilo)}), ou None."""
    desejos = ESTILOS.get(estilo, [estilo])
    for d in desejos:
        for est, v in fam.items():
            if est.lower() == d.lower():
                return v
    for d in desejos:
        for est, v in fam.items():
            if d.lower() in est.lower():
                return v
    # Nomes em português ou com acento estragado pela fonte ("Itálico", "It?lico", "Negrito_Itálico"):
    # classifica cada estilo instalado em (negrito, itálico) e pega o que bate com o pedido.
    alvo = _classe_estilo(estilo) if estilo in ESTILOS else None
    if alvo is not None:
        for est, v in fam.items():
            if _classe_estilo(est) == alvo:
                return v
    return None


# ---------------------------------------------------------------- hifenização simples (PT-BR)
VOG = set('aeiouáéíóúâêôãõàüyAEIOUÁÉÍÓÚÂÊÔÃÕÀÜY')



def pontos_hifen(palavra):
    """Posições onde dá para quebrar a palavra (separação silábica aproximada do português).
    A sílaba nova começa na consoante (ou encontro/dígrafo) que vem antes de uma vogal:
    ca-sa, ad-vo-ga-do, cons-ti-tu-i-ção, pa-lha, a-bra-ço."""
    lw = palavra.lower()
    n = len(lw)
    pos = set()
    for i in range(1, n - 1):
        a, b, prox = lw[i - 1], lw[i], lw[i + 1]
        if not (a.isalpha() and b.isalpha() and prox.isalpha()):
            continue
        if b in VOG or prox not in VOG:
            continue
        if a in VOG:
            pos.add(i)
        elif lw[i - 1:i + 1] in ('ch', 'lh', 'nh') or (b in 'lr' and a in 'bcdfgkptv'):
            pos.add(i - 1)  # dígrafo ou encontro consonantal: ficam juntos na sílaba de baixo
        else:
            pos.add(i)
    letras = sum(ch.isalpha() for ch in lw)
    if letras < 7:
        return []  # palavra curta não se quebra
    return sorted(p for p in pos if p >= 3 and sum(ch.isalpha() for ch in lw[p:]) >= 3 and lw[p - 1].isalpha())


# ---------------------------------------------------------------- encaixe
def _larguras(regiao, cx, top, bot):
    """Largura livre (px) na linha entre as alturas top..bot, centrada em cx: o menor trecho
    contínuo da região que contém cx, nessas linhas."""
    H, W = regiao.shape
    t, b = max(0, int(top)), min(H, int(bot + 0.999))
    if b <= t:
        return 0, cx
    cxi = int(round(cx))
    esq, dir_ = 0, W
    for y in range(t, b):
        row = regiao[y]
        if cxi < 0 or cxi >= W or not row[cxi]:
            return 0, cx
        # extensão contínua em volta de cx
        l = cxi
        while l > 0 and row[l - 1]:
            l -= 1
        r = cxi
        while r < W - 1 and row[r + 1]:
            r += 1
        esq = max(esq, l)
        dir_ = min(dir_, r + 1)
    # largura simétrica em volta do centro (o texto é centralizado)
    meia = min(cx - esq, dir_ - cx)
    return max(0, 2 * meia), cx


def quebrar(palavras, larguras, medir, hifenizar=True):
    """Distribui as palavras nas linhas com as larguras dadas. Devolve as linhas ou None."""
    linhas = []
    i = 0
    fila = list(palavras)
    for wmax in larguras:
        if not fila:
            break
        atual = ''
        while fila:
            w = fila[0]
            teste = (atual + ' ' + w) if atual else w
            if medir(teste) <= wmax:
                atual = teste
                fila.pop(0)
                continue
            if not atual and hifenizar:
                # palavra sozinha não cabe: quebra com hífen no ponto mais à direita que cabe
                for p in reversed(pontos_hifen(w)):
                    if medir(w[:p] + '-') <= wmax:
                        atual = w[:p] + '-'
                        fila[0] = w[p:]
                        break
            break
        if not atual:
            return None
        linhas.append(atual)
        i += 1
    if fila:
        return None
    return linhas


def balancear(palavras, larguras, medir):
    """Mesma quantidade de linhas, mas com as linhas preenchendo o formato do balão por igual
    (evita uma palavra sozinha na primeira linha). Sem hífen. Devolve as linhas ou None."""
    n, m = len(larguras), len(palavras)
    INF = float('inf')
    custo = [[INF] * (m + 1) for _ in range(n + 1)]
    volta = [[None] * (m + 1) for _ in range(n + 1)]
    custo[0][0] = 0.0
    for k in range(n):
        wmax = larguras[k]
        if wmax <= 0:
            return None
        for i in range(m):
            if custo[k][i] == INF:
                continue
            for j in range(i + 1, m + 1):
                w = medir(' '.join(palavras[i:j]))
                if w > wmax:
                    break
                c = custo[k][i] + (1 - w / wmax) ** 2
                if c < custo[k + 1][j]:
                    custo[k + 1][j] = c
                    volta[k + 1][j] = i
    if custo[n][m] == INF:
        return None
    linhas, j = [], m
    for k in range(n, 0, -1):
        i = volta[k][j]
        linhas.append(' '.join(palavras[i:j]))
        j = i
    return linhas[::-1]


def encaixar(regiao, texto, fonte_arq, indice=0, tam_max=None, tam_min=8, entrelinha=1.08, folga=0.94,
             hifenizar=True):
    """Acha o maior tamanho (px) em que `texto` cabe em `regiao` (máscara booleana).

    Devolve {'tamanho_px', 'linhas', 'cx', 'baseline0', 'entrelinha_px', 'topo', 'base'} ou None.
    """
    from PIL import ImageFont
    import numpy as np
    ys, xs = np.nonzero(regiao)
    if not len(ys):
        return None
    y0, y1 = ys.min(), ys.max() + 1
    # centro: meio da região na altura do centro de massa
    cy = float(ys.mean())
    row = regiao[int(cy)]
    cols = np.nonzero(row)[0]
    cx = float((cols.min() + cols.max() + 1) / 2) if len(cols) else float(xs.mean())
    alt = y1 - y0
    palavras = texto.split()
    if not palavras:
        return None
    hi = int(tam_max or max(tam_min, alt * 0.6))
    lo = int(tam_min)
    cache = {}

    def tenta(s):
        if s in cache:
            return cache[s]
        f = ImageFont.truetype(fonte_arq, s, index=indice)
        asc, desc = f.getmetrics()
        medir = lambda t: f.getlength(t) / folga
        lh = s * entrelinha
        # altura visível de uma linha em caixa alta: da linha de base até o topo das maiúsculas
        bb = f.getbbox('ÁÉÇQJ', anchor='ls')
        topo_cap, fundo_cap = -bb[1], bb[3]
        res = None
        for n in range(1, 40):
            bloco = topo_cap + (n - 1) * lh + fundo_cap
            if bloco > alt:
                break
            # centraliza o bloco verticalmente em volta do centro do balão (limitado à região)
            topo = cy - bloco / 2
            topo = min(max(topo, y0), y1 - bloco)
            larg = []
            for k in range(n):
                base = topo + topo_cap + k * lh
                w, _ = _larguras(regiao, cx, base - topo_cap, base + fundo_cap)
                larg.append(w)
            linhas = quebrar(palavras, larg, medir, hif)
            if linhas and len(linhas) == n:
                if not any(l.endswith('-') for l in linhas):
                    linhas = balancear(palavras, larg, medir) or linhas
                res = {'tamanho_px': s, 'linhas': linhas, 'cx': float(cx), 'baseline0': float(topo + topo_cap),
                       'entrelinha_px': lh, 'topo': float(topo), 'base': float(topo + bloco),
                       'larguras': [round(medir(l) * folga, 1) for l in linhas]}
                break
        cache[s] = res
        return res

    def busca(com_hifen):
        nonlocal hif
        hif = com_hifen
        cache.clear()
        a, b, best = lo, hi, None
        # busca binária no tamanho (caber é quase monotônico); confere vizinhos no fim
        while a <= b:
            mid = (a + b) // 2
            r = tenta(mid)
            if r:
                best = r
                a = mid + 1
            else:
                b = mid - 1
        if best:
            for s in range(best['tamanho_px'] + 1, best['tamanho_px'] + 4):
                r = tenta(s)
                if r:
                    best = r
        return best

    hif = False
    melhor = busca(False)
    if hifenizar:
        com = busca(True)
        # hífen só quando a palavra não cabe de outro jeito ou o texto fica bem maior com ele
        if com and (melhor is None or com['tamanho_px'] > 1.25 * melhor['tamanho_px']):
            melhor = com
    return melhor


def regiao_do_balao(pg, args):
    """Região onde o texto pode ficar: interior do balão menos uma margem, ou a área dada."""
    import numpy as np
    margem_pct = float(args.get('margem') if args.get('margem') is not None else 12) / 100.0
    if args.get('area'):
        x, y, w, h = [int(round(v)) for v in args['area']]
        reg = np.zeros((pg.H, pg.W), bool)
        reg[max(0, y):y + h, max(0, x):x + w] = True
        return reg, None
    box = args.get('caixa')
    if not box:
        raise RuntimeError('Passe "caixa" (o texto original dentro do balão) ou "area" [x, y, w, h].')
    b = pg.balao(box)
    if b is None:
        raise RuntimeError('A caixa não está dentro de um balão. Para texto sobre a arte, passe "area".')
    x0, y0, x1, y1 = b['bbox']
    m = max(3, int(round(margem_pct * min(x1 - x0, y1 - y0) / 2)))
    reg = I.ndi.binary_erosion(b['interior'], I.disco(m))
    return reg, b


def encaixar_texto(ch, args):
    import limpeza as L
    doc = L.documento(ch, args.get('document'))
    pg = L.pagina(doc['path'])
    dpi = float(doc.get('resolution') or 72)
    texto = (args.get('texto') or '').strip()
    if not texto:
        raise RuntimeError('Passe "texto": a tradução deste balão.')
    if args.get('caixa_alta', True):
        texto = texto.upper()
    texto = re.sub(r'\.{3,}|…', '...', texto)
    estilo = args.get('estilo') or 'normal'
    arq, indice, fam, est, aviso_fonte = escolher_fonte(args.get('fonte'), estilo)
    reg, b = regiao_do_balao(pg, args)
    # teto do tamanho: perto do tamanho das letras originais (não estoura balão grande com texto curto)
    tam_max = args.get('tamanho_max_pt')
    tam_max = float(tam_max) * dpi / 72 if tam_max else None
    if tam_max is None and args.get('caixa'):
        tm, _ = pg.mascara_texto(args['caixa'], b['fundo'] if b else None)
        a = pg.altura_letra(tm) if tm is not None and tm.any() else None
        if a:
            tam_max = 1.25 * a / 0.72
    tam_min = float(args.get('tamanho_min_pt') or 6) * dpi / 72
    lay = encaixar(reg, texto, arq, indice, tam_max=tam_max, tam_min=max(4, int(tam_min)),
                   entrelinha=float(args.get('entrelinha') or 1.08), hifenizar=args.get('hifenizar', True))
    if not lay:
        raise RuntimeError('O texto não coube no balão nem no tamanho mínimo. Encurte a tradução, '
                           'diminua "margem" ou "tamanho_min_pt".')
    pt = lay['tamanho_px'] * 72.0 / dpi
    lead = lay['entrelinha_px'] * 72.0 / dpi
    out = {'documento': doc['name'], 'fonte': fam, 'estilo': est, 'tamanho_pt': round(pt, 1),
           'entrelinha_pt': round(lead, 1), 'linhas': lay['linhas'],
           'posicao': [round(lay['cx'], 1), round(lay['baseline0'], 1)]}
    if aviso_fonte:
        out['aviso_fonte'] = aviso_fonte
    if args.get('criar', True):
        params = {'x': round(lay['cx'], 1), 'y': round(lay['baseline0'], 1), 'text': '\n'.join(lay['linhas']),
                  'align': 'center', 'font': fam, 'fontStyle': est, 'size': round(pt, 2),
                  'leading': round(lead, 2), 'color': args.get('cor') or '#000000'}
        if args.get('nome'):
            params['name'] = args['nome']
        r = L.ex(ch, 'type.create', params)
        out['camada'] = r.get('layer') if isinstance(r, dict) else r
        c = args.get('contorno')
        if c:
            L.ex(ch, 'layer.layerStyle.stroke', {'size': int(c.get('largura_px') or c.get('largura') or 3),
                                                 'position': 'outside', 'color': c.get('cor') or '#ffffff',
                                                 'opacity': 100})
            out['contorno'] = c
        if isinstance(r, dict) and r.get('boundsLTRB'):
            l, t, rr, bb = r['boundsLTRB']
            if (l, t, rr, bb) != (0, 0, 0, 0):
                prev_w = max(lay['larguras'])
                prev_h = lay['base'] - lay['topo']
                out['caixa_criada'] = [l, t, rr - l, bb - t]
                if (rr - l) > prev_w * 1.06 + 4 or (bb - t) > prev_h * 1.12 + 4:
                    out['aviso'] = ('o PhotoCraft desenhou o texto maior que o previsto: confira na captura '
                                    'e, se passar da borda, rode de novo com tamanho_max_pt menor')
    return out
