"""Ferramentas que analisam a página original e mexem na camada de limpeza do PhotoCraft:

- amostrar_cores: cor do fundo do balão (liso ou degradê), cor do texto e do contorno, tamanho das letras.
- limpar_baloes: preenche o interior de cada balão com a cor (ou o degradê) do fundo, numa camada
  "Limpeza". Usa o Laço Poligonal com o contorno exato do interior, então nada passa da borda.
- remover_texto_arte: apaga texto sobre a arte com a ferramenta Remover (ou Preenchimento
  Sensível ao Conteúdo) do PhotoCraft, só em volta das letras.
- verificar: confere se esta versão do PhotoCraft tem os comandos que o plugin usa.
"""
import os

import imagem as I

_CACHE = {}


def ex(ch, cmd, params=None):
    return ch.call('engine.execute', {'command': cmd, 'params': params or {}})


def documento(ch, document=None):
    if document is not None:
        ex(ch, 'document.activate', {'document': document})
    return ex(ch, 'document.inspect', {} if document is None else {'document': document})


def pagina(path):
    """Página original (com cache por caminho e data de modificação)."""
    try:
        chave = (path, os.path.getmtime(path))
    except OSError:
        raise RuntimeError(f'Não achei o arquivo da página no disco: {path!r}. A análise lê a página '
                           'original; abra a página a partir de um arquivo de imagem.')
    if chave not in _CACHE:
        _CACHE.clear()
        _CACHE[chave] = I.Pagina(path)
    return _CACHE[chave]


def todas_camadas(layers):
    for l in layers:
        yield l
        yield from todas_camadas(l.get('children') or [])


def camada_limpeza(ch, doc, nome='Limpeza'):
    """Devolve o id da camada de limpeza, criando-a (cópia da camada da página) se não existir."""
    camadas = list(todas_camadas(doc['layers']))
    alvo = next((l for l in camadas if l['name'] == nome), None)
    if alvo:
        ex(ch, 'layer.select', {'layer': alvo['id']})
        return alvo['id'], False
    pix = [l for l in doc['layers'] if l['kind'] == 'Pixel']
    if not pix:
        raise RuntimeError('Não achei a camada de pixels da página para copiar. Crie a camada '
                           f'"{nome}" (cópia da página) e rode de novo.')
    base = pix[-1]  # a lista vem de cima para baixo: a de baixo é a página
    ex(ch, 'layer.duplicate', {'layer': base['id'], 'name': nome})
    doc2 = ex(ch, 'document.inspect', {})
    alvo = next((l for l in todas_camadas(doc2['layers']) if l['name'] == nome), None)
    if not alvo:
        raise RuntimeError(f'Não consegui criar a camada "{nome}".')
    ex(ch, 'layer.select', {'layer': alvo['id']})
    return alvo['id'], True


def _caixas(args):
    cx = args.get('caixas') or []
    out = []
    for c in cx:
        if not isinstance(c, (list, tuple)) or len(c) != 4:
            raise RuntimeError(f'Caixa inválida {c!r}: use [x, y, largura, altura] em pixels do documento.')
        out.append([int(round(float(v))) for v in c])
    if not out:
        raise RuntimeError('Passe "caixas": uma lista de [x, y, largura, altura], uma por bloco de texto original.')
    return out


# ---------------------------------------------------------------- amostrar cores
def amostrar_cores(ch, args):
    doc = documento(ch, args.get('document'))
    pg = pagina(doc['path'])
    res = []
    for box in _caixas(args):
        b = pg.balao(box)
        texto, ref = pg.mascara_texto(box, None if b is None else b['fundo'])
        cor, contorno = pg.cores_texto(texto, ref)
        alt = pg.altura_letra(texto) if texto is not None else None
        r = {'caixa': box, 'dentro_de_balao': b is not None}
        if b is not None:
            r['fundo'] = pg.cor_fundo(b['fundo'], b['interior'])
            # dentro do balão, "contorno" da cor do fundo é só o fundo em volta das letras
            if contorno and ref is not None and I.dist_cor(
                    I.np.array([int(contorno['cor'][i:i + 2], 16) for i in (1, 3, 5)], float), ref) < 30:
                contorno = None
            r['balao'] = list(b['bbox'])
            if b['aberto']:
                r['balao_aberto'] = True
        else:
            r['fundo_em_volta'] = I.hexcor(ref) if ref is not None else None
        r['texto'] = cor
        r['contorno'] = contorno
        if alt:
            r['altura_letras_px'] = round(alt, 1)
            r['tamanho_fonte_estimado_pt'] = round(alt / 0.72 * 72.0 / float(doc.get('resolution') or 72), 1)
        res.append(r)
    return {'documento': doc['name'], 'resultado': res,
            'como_usar': 'fundo.cor (ou fundo.de/para) para limpar; texto e contorno para o texto traduzido.'}


# ---------------------------------------------------------------- limpar balões
def _selecionar(ch, laços):
    primeiro = True
    for pts, buraco in laços:
        modo = 'subtract' if buraco else ('replace' if primeiro else 'add')
        ex(ch, 'select.lasso', {'points': pts, 'polygonal': True, 'antiAlias': False, 'mode': modo})
        primeiro = False


def limpar_baloes(ch, args):
    doc = documento(ch, args.get('document'))
    pg = pagina(doc['path'])
    dry = bool(args.get('dry'))
    expandir = int(args.get('expandir') or 0)
    feitos, fora, ja = [], [], {}
    for box in _caixas(args):
        b = pg.balao(box)
        if b is None:
            fora.append(box)
            continue
        interior = b['interior']
        if expandir:
            interior = I.ndi.binary_dilation(interior, I.disco(expandir))
        if b['id'] in ja:
            # mesmo balão (ex.: balão duplo com uma caixa em cada lóbulo): soma o interior calculado
            # para esta caixa, senão o texto dela pode ficar fora da área limpa
            ja[b['id']]['caixas'].append(box)
            ja[b['id']]['_interior'] |= interior
            yy, xx = I.np.nonzero(ja[b['id']]['_interior'])
            ja[b['id']]['balao'] = [int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1]
            continue
        fundo = pg.cor_fundo(b['fundo'], interior)
        item = {'caixas': [box], 'balao': list(b['bbox']), 'fundo': fundo, 'aberto': b['aberto'],
                '_interior': interior}
        if not fundo['liso'] and fundo.get('complexo'):
            item['aviso'] = 'degradê irregular: confira o resultado e retoque com pincel macio'
        if b.get('cobre_letras', 1.0) < 0.97:
            item['aviso'] = ('a área limpa não cobre todas as letras da caixa: pode sobrar texto; confira '
                             'e retoque (ou rode com expandir=1)')
        if b['aberto']:
            item['aviso'] = 'balão sem borda: limpei só em volta do texto; confira'
        ja[b['id']] = item
        feitos.append(item)
    camada = None
    if not dry and feitos:
        camada, criada = camada_limpeza(ch, doc, args.get('camada') or 'Limpeza')
        for item in feitos:
            laços = I.contornos(item['_interior'])
            _selecionar(ch, laços)
            f = item['fundo']
            if f['liso']:
                ex(ch, 'edit.fill', {'color': f['cor']})
            else:
                ex(ch, 'paint.gradient', {'from': f['p0'], 'to': f['p1'], 'style': 'linear',
                                          'colors': [f['de'], f['para']], 'transparency': [[0, 100], [1, 100]],
                                          'layer': camada})
            item['poligonos'] = len(laços)
        ex(ch, 'select.deselect')
    prev = args.get('preview')
    if prev:
        _previa(pg, feitos, fora, prev)
    for item in feitos:
        item.pop('_interior', None)
    out = {'documento': doc['name'], 'limpos': feitos, 'fora_de_balao': fora,
           'camada': args.get('camada') or 'Limpeza', 'simulacao': dry}
    if fora:
        out['proximo_passo'] = ('Caixas fora de balão (texto sobre a arte): use photocraft_remover_texto_arte '
                                'nessas caixas.')
    if prev:
        out['preview'] = prev
    return out


def _previa(pg, feitos, fora, path):
    import numpy as np
    from PIL import Image, ImageDraw
    g = pg.rgb.copy()
    for item in feitos:
        m = item['_interior']
        g[m] = g[m] * 0.45 + np.array([0, 170, 255]) * 0.55
    im = Image.fromarray(g.clip(0, 255).astype('uint8'))
    d = ImageDraw.Draw(im)
    for x, y, w, h in fora:
        d.rectangle([x, y, x + w, y + h], outline=(255, 0, 0), width=3)
    im.save(path)


# ---------------------------------------------------------------- texto sobre a arte
def _ajustar_caixa(pg, box):
    """Aumenta a caixa para pegar letras cortadas na borda dela ou logo ao lado, na mesma linha
    (pedaços do tamanho de uma letra; linhas longas da arte não contam)."""
    x, y, w, h = box
    pad = int(max(12, 1.5 * min(w, h)))
    gx0, gy0 = max(0, x - pad), max(0, y - pad)
    gx1, gy1 = min(pg.W, x + w + pad), min(pg.H, y + h + pad)
    m, _ = pg.mascara_texto([gx0, gy0, gx1 - gx0, gy1 - gy0])
    if m is None:
        return box
    lab, n = I.ndi.label(m)
    if not n:
        return box
    pedacos = []
    for s in I.ndi.find_objects(lab):
        if s is None:
            continue
        sy, sx = s
        if sy.start <= gy0 or sx.start <= gx0 or sy.stop >= gy1 or sx.stop >= gx1:
            continue  # corta a borda da área de busca: arte que continua
        if sy.stop - sy.start > 1.6 * h or sx.stop - sx.start > 0.8 * w + h:
            continue  # grande demais para ser letra
        pedacos.append((sx.start, sy.start, sx.stop, sy.stop))
    x0, y0, x1, y1 = x, y, x + w, y + h
    # altura de UMA letra (não da caixa): pedaços que já estão dentro da caixa
    hs = sorted(py1 - py0 for px0, py0, px1, py1 in pedacos
                if px0 >= x0 and px1 <= x1 and py0 >= y0 and py1 <= y1 and py1 - py0 >= 4)
    alt = float(hs[int(0.7 * (len(hs) - 1))]) if hs else float(min(h, 40))
    # a caixa só cresce o bastante para pegar letras cortadas: no máximo ~2 letras para cada lado
    # (sem isso, pedaço que encosta em pedaço vai puxando letras de balões vizinhos)
    cresce = int(2 * alt) + 2
    lim = (x - cresce, y - cresce, x + w + cresce, y + h + cresce)
    mudou = True
    while mudou:
        mudou = False
        for px0, py0, px1, py1 in pedacos:
            if px0 >= x0 and px1 <= x1 and py0 >= y0 and py1 <= y1:
                continue
            if px0 < lim[0] or py0 < lim[1] or px1 > lim[2] or py1 > lim[3]:
                continue
            ph = py1 - py0
            toca = not (px1 <= x0 or px0 >= x1 or py1 <= y0 or py0 >= y1)
            # ao lado, na mesma linha de texto
            mesma_linha = min(py1, y1) - max(py0, y0) >= 0.6 * ph and min(abs(px0 - x1), abs(x0 - px1)) <= 0.6 * alt
            if toca or (mesma_linha and ph >= 0.3 * min(alt, 40)):
                x0, y0, x1, y1 = min(x0, px0), min(y0, py0), max(x1, px1), max(y1, py1)
                mudou = True
    folga = 4  # letras não encostam na borda da caixa (o que encosta é arte que continua para fora)
    x0, y0 = max(0, x0 - folga), max(0, y0 - folga)
    x1, y1 = min(pg.W, x1 + folga), min(pg.H, y1 + folga)
    return [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]


def _so_letras(pg, texto, cor, contorno, caixa):
    """Das manchas que destoam do fundo, fica só o que é letra: da cor do texto, do tamanho de uma
    letra e (se o texto tem contorno) cercado pela cor do contorno. Tira linhas e retícula da arte."""
    np = I.np
    nucleo = texto & (I.dist_cor(pg.rgb, I.np.array([int(cor[i:i + 2], 16) for i in (1, 3, 5)])) < 70)
    lab, n = I.ndi.label(nucleo)
    if not n:
        return nucleo
    objs = I.ndi.find_objects(lab)
    # altura das letras: só pedaços que não encostam na borda da caixa (linhas da arte encostam)
    bx0, by0, bx1, by1 = I.caixa_ok(caixa, pg.W, pg.H)
    hs = sorted(s[0].stop - s[0].start for s in objs if s is not None and s[0].start > by0 and s[0].stop < by1
                and s[1].start > bx0 and s[1].stop < bx1 and s[0].stop - s[0].start >= 4)
    alt = float(hs[int(0.7 * (len(hs) - 1))]) if hs else (pg.altura_letra(nucleo) or 10)
    manter = np.zeros(n + 1, bool)
    cc = None
    if contorno:
        cc = np.array([int(contorno['cor'][i:i + 2], 16) for i in (1, 3, 5)], float)
    for i, s in enumerate(objs, 1):
        if s is None:
            continue
        hh, ww = s[0].stop - s[0].start, s[1].stop - s[1].start
        if s[0].start <= by0 or s[0].stop >= by1 or s[1].start <= bx0 or s[1].stop >= bx1:
            continue  # encosta na borda da caixa: é arte que continua para fora
        if hh > 1.8 * alt or hh < 0.15 * alt or ww > 12 * alt:
            continue
        if cc is not None:
            ys = slice(max(0, s[0].start - 4), s[0].stop + 4)
            xs = slice(max(0, s[1].start - 4), s[1].stop + 4)
            comp = lab[ys, xs] == i
            anel = I.ndi.binary_dilation(comp, I.disco(3)) & ~I.ndi.binary_dilation(comp, I.disco(1))
            if anel.any() and (I.dist_cor(pg.rgb[ys, xs][anel], cc) < 50).mean() < 0.6:
                continue
        manter[i] = True
    return manter[lab]


def remover_texto_arte(ch, args):
    doc = documento(ch, args.get('document'))
    pg = pagina(doc['path'])
    metodo = args.get('metodo') or 'remover'
    margem = int(args.get('margem') if args.get('margem') is not None else 3)
    dry = bool(args.get('dry'))
    alvos = []
    for box in _caixas(args):
        box2 = _ajustar_caixa(pg, box)
        texto, ref = pg.mascara_texto(box2)
        if texto is None or not texto.any():
            alvos.append({'caixa': box, 'aviso': 'nenhuma letra encontrada na caixa'})
            continue
        # contorno em volta das letras: a área apagada precisa cobrir o contorno inteiro
        cor, contorno = pg.cores_texto(texto, ref)
        letras = _so_letras(pg, texto, cor, contorno, box2)
        if not letras.any():
            alvos.append({'caixa': box, 'aviso': 'não consegui separar as letras da arte; apague à mão'})
            continue
        mg = max(margem, contorno['largura_px'] + 2) if contorno else margem
        m = I.ndi.binary_dilation(letras, I.disco(max(1, mg)))
        m = I.ndi.binary_fill_holes(I.ndi.binary_closing(m, I.disco(2)))
        # a margem só pode pegar letra, cor do contorno (ou do fundo, sem contorno) e o
        # antisserrilhado entre eles: borda de balão e traço da arte perto das letras ficam de fora
        np_ = I.np
        cor_c = contorno['cor'] if contorno else (I.hexcor(ref) if ref is not None else None)
        if cor_c is not None:
            cc = np_.array([int(cor_c[i:i + 2], 16) for i in (1, 3, 5)], float)
            ct = np_.array([int(cor[i:i + 2], 16) for i in (1, 3, 5)], float)
            ys, xs = np_.nonzero(m)
            y0_, y1_, x0_, x1_ = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            rgb = pg.rgb[y0_:y1_, x0_:x1_]
            # pixel "entre" letra e contorno: perto do segmento que liga as duas cores
            d = ct - cc
            t = np_.clip(((rgb - cc) @ d) / max(float(d @ d), 1.0), 0, 1)
            entre = I.dist_cor(rgb, cc + t[..., None] * d) < 40
            perto_letra = I.ndi.binary_dilation(letras[y0_:y1_, x0_:x1_], I.disco(2))
            ok = entre | perto_letra
            # só a parte ligada às letras (fundo/contorno contínuo), sem ilhas soltas
            sub = m[y0_:y1_, x0_:x1_] & ok
            lab_, n_ = I.ndi.label(sub)
            if n_:
                liga = np_.unique(lab_[letras[y0_:y1_, x0_:x1_] & sub])
                sub = np_.isin(lab_, liga[liga > 0])
            m = np_.zeros_like(m)
            m[y0_:y1_, x0_:x1_] = sub
        a = {'caixa': box, '_m': m, 'pixels': int(m.sum())}
        if box2 != box:
            a['caixa_ajustada'] = box2
        if contorno:
            a['contorno'] = contorno
        alvos.append(a)
    if not dry and any('_m' in a for a in alvos):
        camada, _ = camada_limpeza(ch, doc, args.get('camada') or 'Limpeza')
        for a in alvos:
            if '_m' not in a:
                continue
            laços = [l for l in I.contornos(a['_m'], simplificar=0.8) if not l[1]]
            if metodo == 'remover':
                try:
                    # paint.remove recebe um traço por chamada (points), não uma lista de traços
                    for pts, _ in laços:
                        p = [[x, y, 1.0] for x, y in pts] + [[pts[0][0], pts[0][1], 1.0]]
                        ex(ch, 'paint.remove', {'points': p, 'size': 3, 'hardness': 100,
                                                'closeLoops': True, 'layer': camada})
                    a['metodo'] = 'remover'
                    continue
                except Exception as e:  # cai para o preenchimento sensível ao conteúdo
                    a['aviso_remover'] = str(e)[:200]
            _selecionar(ch, laços)
            ex(ch, 'edit.contentAwareFill', {'layer': camada, 'output': 'current'})
            ex(ch, 'select.deselect')
            a['metodo'] = 'contentAwareFill'
    if args.get('preview'):
        import numpy as np
        from PIL import Image
        g = pg.rgb.copy()
        for a in alvos:
            if '_m' in a:
                g[a['_m']] = g[a['_m']] * 0.4 + np.array([255, 60, 0]) * 0.6
        Image.fromarray(g.clip(0, 255).astype('uint8')).save(args['preview'])
    for a in alvos:
        a.pop('_m', None)
    return {'documento': doc['name'], 'areas': alvos, 'simulacao': dry,
            'dica': 'Confira com captura de tela em 100%. Linhas da arte cortadas pelo texto ainda podem '
                    'precisar de redesenho à mão (pincel/carimbo).'}


# ---------------------------------------------------------------- verificar
NECESSARIOS = {
    'select.lasso': 'limpeza exata dos balões',
    'edit.fill': 'limpeza de balão liso',
    'paint.gradient': 'limpeza de balão em degradê',
    'paint.remove': 'apagar texto sobre a arte (ferramenta Remover)',
    'edit.contentAwareFill': 'apagar texto sobre a arte (Sensível ao Conteúdo)',
    'type.create': 'criar o texto traduzido',
    'type.edit': 'aplicar a revisão',
    'layer.layerStyle.stroke': 'contorno do texto',
    'layer.duplicate': 'criar a camada Limpeza',
    'layer.layerMask.revealAll': 'confinar a limpeza (máscara)',
    'paint.stroke': 'confinar a limpeza (máscara)',
}


def verificar(ch, args):
    out = {}
    try:
        import numpy, scipy, PIL  # noqa: F401
        out['python'] = 'numpy, scipy e Pillow instalados'
    except ImportError as e:
        out['python'] = f'FALTA: {e}. Rode: python -m pip install numpy scipy pillow'
    try:
        cmds = ch.call('engine.commands')
        ids = {c.get('id'): c for c in cmds if isinstance(c, dict)}
        out['comandos'] = {c: ('ok' if c in ids else 'NÃO EXISTE nesta versão') + f' ({uso})'
                           for c, uso in NECESSARIOS.items()}
    except Exception as e:
        out['comandos'] = f'PhotoCraft não respondeu: {e}'
    try:
        import texto as T
        fam = args.get('fonte') or T.FONTE_SUGERIDA
        estilos = T.estilos_da_familia(fam)
        if estilos:
            out['fonte'] = {fam: estilos}
        elif args.get('fonte'):
            out['fonte'] = {fam: 'não encontrada nas pastas de fontes'}
        else:
            # Lula Borges é só sugestão: informa a alternativa que será usada, sem bloquear nada.
            _, _, alt, est, _ = T.escolher_fonte(None, 'normal')
            out['fonte'] = {fam: 'não instalada (opcional, é só a sugestão)',
                            'usada_no_lugar': f'{alt} ({est})',
                            'obs': 'Pode seguir normalmente; para escolher outra, passe "fonte" em photocraft_encaixar_texto.'}
    except Exception as e:
        out['fonte'] = str(e)
    return out
