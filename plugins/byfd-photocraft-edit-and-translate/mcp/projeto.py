"""Arquivos da obra: glossário, memória, revisão em tabela e abertura de capítulo.

Fica tudo numa pasta da obra (ex.: C:\\...\\MinhaObra), em arquivos que você pode abrir e editar:
  glossario.tsv  original<TAB>tradução<TAB>nota     (nomes, golpes, apelidos, bordões)
  memoria.md     jeito de falar de cada personagem, decisões de tradução e resumo dos capítulos
  revisao.tsv    (ou outro nome) uma linha por balão, para revisar antes de aplicar

Só usa a biblioteca padrão (o PDF usa pypdfium2 ou PyMuPDF se estiverem instalados).
"""
import csv
import datetime
import os
import re
import zipfile

GLOSSARIO = 'glossario.tsv'
MEMORIA = 'memoria.md'
IMAGENS = ('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tif', '.tiff', '.psd', '.gif')
COLS_REV = ['pagina', 'balao', 'camada', 'x', 'y', 'w', 'h', 'original', 'traducao', 'estilo', 'nota']


def _pasta(args):
    p = args.get('pasta')
    if not p:
        raise RuntimeError('Passe "pasta": a pasta da obra (onde ficam glossario.tsv e memoria.md).')
    p = os.path.abspath(os.path.expanduser(p))
    if not os.path.isdir(p):
        raise RuntimeError(f'Pasta não encontrada: {p}')
    return p


def _ler_tsv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return list(csv.reader(fh, delimiter='\t'))


def _escrever_tsv(path, linhas):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh, delimiter='\t', lineterminator='\n')
        for l in linhas:
            w.writerow(l)
    os.replace(tmp, path)


# ---------------------------------------------------------------- glossário
def ler_glossario(pasta):
    termos, conflitos, vistos = [], [], {}
    for i, l in enumerate(_ler_tsv(os.path.join(pasta, GLOSSARIO))):
        if not l or not l[0].strip() or l[0].startswith('#'):
            continue
        if i == 0 and l[0].strip().lower() == 'original':
            continue
        o = l[0].strip()
        t = l[1].strip() if len(l) > 1 else ''
        n = l[2].strip() if len(l) > 2 else ''
        k = o.casefold()
        if k in vistos and vistos[k] != t:
            conflitos.append({'original': o, 'traducoes': [vistos[k], t]})
            continue
        vistos[k] = t
        termos.append({'original': o, 'traducao': t, 'nota': n})
    return termos, conflitos


def _aparece(termo, texto):
    t = termo.casefold()
    if not t:
        return False
    if re.fullmatch(r'\w+', t):
        return re.search(r'(?<!\w)' + re.escape(t) + r'(?!\w)', texto) is not None
    return t in texto


def glossario(args):
    pasta = _pasta(args)
    termos, conflitos = ler_glossario(pasta)
    total = len(termos)
    texto = args.get('texto')
    if texto:
        tx = texto.casefold()
        termos = [t for t in termos if _aparece(t['original'], tx) or _aparece(t['traducao'], tx)]
    mem_path = os.path.join(pasta, MEMORIA)
    memoria = ''
    if os.path.exists(mem_path):
        with open(mem_path, encoding='utf-8-sig') as fh:
            memoria = fh.read()
    lim = int(args.get('limite_memoria') or 20000)
    out = {'pasta': pasta, 'termos': termos, 'total_no_glossario': total,
           'memoria': memoria[-lim:] if len(memoria) > lim else memoria}
    if len(memoria) > lim:
        out['memoria_cortada'] = f'mostrando só os últimos {lim} caracteres de {len(memoria)}'
    if conflitos:
        out['conflitos'] = conflitos
        out['aviso'] = 'O glossário tem o mesmo termo com traduções diferentes. Resolva antes de traduzir.'
    if not termos and not memoria:
        out['dica'] = 'Obra nova: ainda não há glossário nem memória. Salve os termos com photocraft_glossario_salvar.'
    return out


def glossario_salvar(args):
    pasta = _pasta(args)
    path = os.path.join(pasta, GLOSSARIO)
    linhas = _ler_tsv(path)
    if not linhas:
        linhas = [['original', 'traducao', 'nota']]
    idx = {}
    for i, l in enumerate(linhas):
        if l and l[0] and not (i == 0 and l[0].lower() == 'original'):
            idx[l[0].strip().casefold()] = i
    novos, trocados, conflitos = [], [], []
    for t in args.get('termos') or []:
        o = (t.get('original') or '').strip()
        tr = (t.get('traducao') or '').strip()
        nota = (t.get('nota') or '').strip()
        if not o or '\t' in o + tr + nota or '\n' in o + tr + nota:
            raise RuntimeError(f'Termo inválido: {t!r} (sem tabulação nem quebra de linha).')
        k = o.casefold()
        if k in idx:
            l = linhas[idx[k]] + ['', '', '']
            if l[1].strip() == tr:
                if nota and nota != l[2].strip():
                    linhas[idx[k]] = [l[0], l[1], nota]
                continue
            if not args.get('substituir'):
                conflitos.append({'original': o, 'no_glossario': l[1].strip(), 'novo': tr})
                continue
            linhas[idx[k]] = [l[0], tr, nota or l[2]]
            trocados.append(o)
        else:
            linhas.append([o, tr, nota])
            idx[k] = len(linhas) - 1
            novos.append(o)
    if novos or trocados or args.get('termos'):
        _escrever_tsv(path, linhas)
    mem = []
    mem_path = os.path.join(pasta, MEMORIA)
    hoje = datetime.date.today().isoformat()
    if args.get('memoria'):
        mem.append(f'\n## Notas ({hoje})\n{args["memoria"].strip()}\n')
    r = args.get('resumo')
    if r and r.get('texto'):
        mem.append(f'\n## Capítulo {r.get("capitulo", "?")} ({hoje})\n{r["texto"].strip()}\n')
    if mem:
        novo_arq = not os.path.exists(mem_path)
        with open(mem_path, 'a', encoding='utf-8') as fh:
            if novo_arq:
                fh.write('# Memória da obra\n\nJeito de falar dos personagens, decisões de tradução e resumo '
                         'dos capítulos. O Claude lê isto antes de traduzir.\n')
            fh.write(''.join(mem))
    out = {'glossario': path, 'novos': novos, 'trocados': trocados}
    if mem:
        out['memoria'] = mem_path
    if conflitos:
        out['conflitos'] = conflitos
        out['aviso'] = ('Estes termos já existem com outra tradução e NÃO foram trocados. '
                        'Pergunte ao usuário; para trocar, chame de novo com "substituir": true.')
    return out


# ---------------------------------------------------------------- revisão
def _ler_rev(path):
    linhas = _ler_tsv(path)
    if not linhas:
        return []
    cab = [c.strip().lower() for c in linhas[0]]
    out = []
    for l in linhas[1:]:
        if not any(c.strip() for c in l):
            continue
        out.append({c: (l[i] if i < len(l) else '') for i, c in enumerate(cab)})
    return out


def _gravar_rev(path, rows):
    cab = list(COLS_REV)
    for r in rows:
        for k in r:
            if k not in cab:
                cab.append(k)
    linhas = [cab] + [[_limpo(r.get(c, '')) for c in cab] for r in rows]
    _escrever_tsv(path, linhas)


def _limpo(v):
    v = '' if v is None else str(v)
    return v.replace('\t', ' ').replace('\r\n', ' / ').replace('\n', ' / ')


def revisao(ch, args):
    acao = args.get('acao')
    path = args.get('arquivo')
    if not path:
        raise RuntimeError('Passe "arquivo": o caminho do .tsv de revisão (ex.: C:\\...\\cap01\\revisao.tsv).')
    path = os.path.abspath(os.path.expanduser(path))
    if acao == 'exportar':
        rows = args.get('linhas') or []
        if not rows:
            raise RuntimeError('Passe "linhas": [{pagina, balao, original, traducao, estilo?, nota?}, ...]')
        antigas = _ler_rev(path) if args.get('acrescentar') else []
        _gravar_rev(path, antigas + rows)
        return {'arquivo': path, 'linhas': len(antigas) + len(rows),
                'dica': 'O usuário pode abrir no Excel/Planilhas, corrigir a coluna "traducao" e salvar como TSV.'}
    if acao == 'exportar_documento':
        import limpeza as L
        doc = L.documento(ch, args.get('document'))
        rows = []
        for l in L.todas_camadas(doc['layers']):
            if l.get('kind') != 'Type':
                continue
            t = (l.get('text') or {}).get('text', '')
            b = l.get('bounds') or [0, 0, 0, 0]
            rows.append({'pagina': doc['name'], 'balao': len(rows) + 1, 'camada': l['id'], 'x': b[0], 'y': b[1],
                         'w': b[2], 'h': b[3], 'original': '', 'traducao': t.replace('\n', ' / ')})
        antigas = [r for r in _ler_rev(path) if r.get('pagina') != doc['name']]
        _gravar_rev(path, antigas + rows)
        return {'arquivo': path, 'pagina': doc['name'], 'linhas': len(rows),
                'dica': '" / " marca as quebras de linha do texto.'}
    if acao == 'ler':
        rows = _ler_rev(path)
        pag = args.get('pagina')
        if pag:
            rows = [r for r in rows if r.get('pagina') == pag]
        return {'arquivo': path, 'linhas': rows}
    if acao == 'substituir':
        de, para = args.get('de'), args.get('para', '')
        if not de:
            raise RuntimeError('Passe "de" (e "para").')
        rows = _ler_rev(path)
        n = 0
        col = args.get('coluna') or 'traducao'
        for r in rows:
            v = r.get(col, '')
            if de in v:
                n += v.count(de)
                r[col] = v.replace(de, para)
        if n:
            _gravar_rev(path, rows)
        return {'arquivo': path, 'trocas': n}
    if acao == 'aplicar':
        import limpeza as L
        doc = L.documento(ch, args.get('document'))
        atuais = {l['id']: (l.get('text') or {}).get('text', '')
                  for l in L.todas_camadas(doc['layers']) if l.get('kind') == 'Type'}
        mudou, iguais, sem_camada = [], 0, []
        for r in _ler_rev(path):
            if r.get('pagina') != doc['name']:
                continue
            try:
                cid = int(r.get('camada') or '')
            except ValueError:
                sem_camada.append(r.get('balao'))
                continue
            if cid not in atuais:
                sem_camada.append(r.get('balao'))
                continue
            novo = (r.get('traducao') or '').replace(' / ', '\n')
            if novo == atuais[cid]:
                iguais += 1
                continue
            L.ex(ch, 'type.edit', {'layer': cid, 'text': novo})
            mudou.append({'camada': cid, 'antes': atuais[cid], 'depois': novo})
        out = {'pagina': doc['name'], 'alterados': mudou, 'sem_mudanca': iguais}
        if sem_camada:
            out['sem_camada'] = sem_camada
            out['dica'] = ('Linhas sem camada de texto (ainda não criada): crie o texto delas com '
                           'photocraft_encaixar_texto.')
        if mudou:
            out['dica_encaixe'] = 'Texto trocado pode não caber mais: confira na captura de tela.'
        return out
    raise RuntimeError('acao deve ser exportar, exportar_documento, ler, substituir ou aplicar.')


# ---------------------------------------------------------------- capítulo
def _chave_natural(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s)]


def abrir_capitulo(ch, args):
    arq = args.get('arquivo')
    if not arq:
        raise RuntimeError('Passe "arquivo": um .cbz, .zip, .pdf ou uma pasta com as páginas.')
    arq = os.path.abspath(os.path.expanduser(arq))
    if not os.path.exists(arq):
        raise RuntimeError(f'Não encontrado: {arq}')
    ext = os.path.splitext(arq)[1].lower()
    destino = None
    if os.path.isdir(arq):
        paginas = [os.path.join(arq, f) for f in os.listdir(arq) if f.lower().endswith(IMAGENS)]
        paginas.sort(key=lambda p: _chave_natural(os.path.basename(p)))
    elif ext in ('.cbz', '.zip'):
        destino = os.path.splitext(arq)[0] + '_paginas'
        paginas = _extrair_zip(arq, destino)
    elif ext == '.pdf':
        destino = os.path.splitext(arq)[0] + '_paginas'
        paginas = _extrair_pdf(arq, destino, int(args.get('dpi') or 200))
    elif ext in ('.cbr', '.rar', '.7z', '.cb7'):
        raise RuntimeError('Arquivos .cbr/.rar/.7z não são lidos aqui. Extraia com o 7-Zip para uma pasta e '
                           'passe a pasta.')
    else:
        raise RuntimeError(f'Tipo não suportado: {ext}')
    if not paginas:
        raise RuntimeError('Nenhuma página de imagem encontrada.')
    out = {'paginas': paginas, 'total': len(paginas)}
    if destino:
        out['pasta_paginas'] = destino
    if args.get('abrir', True):
        ini = int(args.get('inicio') or 1)
        lim = int(args.get('limite') or 10)
        abertas, erros = [], []
        for p in paginas[ini - 1:ini - 1 + lim]:
            try:
                r = ch.call('app.open', {'path': p})
                abertas.append(r.get('name') if isinstance(r, dict) else p)
            except Exception as e:
                erros.append({'pagina': p, 'erro': str(e)[:300]})
                if 'root' in str(e).lower() or 'raiz' in str(e).lower():
                    break
        out['abertas'] = abertas
        if erros:
            out['erros'] = erros
            out['dica'] = ('Se o erro fala de "read root", a pasta das páginas está fora da pasta liberada '
                           'para o Claude abrir (padrão: Downloads). Mova o capítulo para lá ou reinstale o '
                           'atalho com -ReadRoot apontando para a pasta das obras.')
        if len(paginas) > ini - 1 + lim:
            out['restantes'] = len(paginas) - (ini - 1 + lim)
            out['dica_lote'] = f'Para abrir as próximas, chame de novo com "inicio": {ini + lim}.'
    return out


def _extrair_zip(arq, destino):
    with zipfile.ZipFile(arq) as z:
        nomes = [n for n in z.namelist() if n.lower().endswith(IMAGENS) and not n.startswith('__MACOSX')
                 and not os.path.basename(n).startswith('.')]
        nomes.sort(key=_chave_natural)
        os.makedirs(destino, exist_ok=True)
        dig = max(3, len(str(len(nomes))))
        out = []
        for i, n in enumerate(nomes, 1):
            base = re.sub(r'[^\w.\- ]', '_', os.path.basename(n))
            alvo = os.path.join(destino, f'{i:0{dig}d}_{base}')
            if not os.path.exists(alvo):
                with z.open(n) as src, open(alvo, 'wb') as dst:
                    dst.write(src.read())
            out.append(alvo)
    return out


def _extrair_pdf(arq, destino, dpi):
    os.makedirs(destino, exist_ok=True)
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(arq)
        out = []
        for i in range(len(pdf)):
            alvo = os.path.join(destino, f'{i + 1:03d}.png')
            if not os.path.exists(alvo):
                pdf[i].render(scale=dpi / 72.0).to_pil().save(alvo)
            out.append(alvo)
        return out
    except ImportError:
        pass
    try:
        import fitz
        d = fitz.open(arq)
        out = []
        for i, pg in enumerate(d):
            alvo = os.path.join(destino, f'{i + 1:03d}.png')
            if not os.path.exists(alvo):
                pg.get_pixmap(dpi=dpi).save(alvo)
            out.append(alvo)
        return out
    except ImportError:
        pass
    # sem renderizador: tenta as imagens embutidas (PDF de scan costuma ser uma imagem por página)
    out = _imagens_embutidas(arq, destino)
    if out:
        return out
    raise RuntimeError('Para abrir PDF instale um destes no Python do plugin: python -m pip install pypdfium2')


def _imagens_embutidas(arq, destino):
    dados = open(arq, 'rb').read()
    out = []
    for i, m in enumerate(re.finditer(rb'\xff\xd8\xff.*?\xff\xd9', dados, re.S), 1):
        bloco = m.group(0)
        if len(bloco) < 20000:
            continue
        alvo = os.path.join(destino, f'{len(out) + 1:03d}.jpg')
        if not os.path.exists(alvo):
            with open(alvo, 'wb') as fh:
                fh.write(bloco)
        out.append(alvo)
    return out

