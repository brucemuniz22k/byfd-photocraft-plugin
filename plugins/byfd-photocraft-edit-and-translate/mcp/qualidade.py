"""Análise de qualidade das páginas e melhora com o MangaJaNai (opcional).

photocraft_analisar_qualidade: mede resolução, qualidade/blocos de JPEG e se a página é cinza ou
colorida, e diz se vale melhorar (para o Claude SUGERIR ao usuário, nunca rodar sozinho).
photocraft_melhorar_paginas: roda o mangajanai_upscale (CLI do MangaJaNai) e grava cópias novas;
o original nunca é sobrescrito.
"""
import glob
import json
import os
import re
import subprocess

IMG_EXT = ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff')

# libjpeg: tabela de luminância padrão (qualidade 50)
_STD_LUMA = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56,
             14, 17, 22, 29, 51, 87, 80, 62, 18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92,
             49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99]


def _arquivos(entrada):
    itens = entrada if isinstance(entrada, list) else [entrada]
    out = []
    for it in itens:
        if os.path.isdir(it):
            for f in sorted(os.listdir(it)):
                if f.lower().endswith(IMG_EXT):
                    out.append(os.path.join(it, f))
        elif os.path.isfile(it):
            out.append(it)
        else:
            raise FileNotFoundError(it)
    return out


def _qualidade_jpeg(img):
    q = getattr(img, 'quantization', None)
    if not q or 0 not in q:
        return None
    t = list(q[0])
    if len(t) != 64:
        return None
    escala = sum(t) * 100.0 / sum(_STD_LUMA)
    qual = (200 - escala) / 2 if escala <= 100 else 5000 / escala
    return int(max(1, min(100, round(qual))))


def _medir(caminho):
    import numpy as np
    from PIL import Image
    with Image.open(caminho) as im:
        fmt = (im.format or '').upper()
        qj = _qualidade_jpeg(im) if fmt == 'JPEG' else None
        w, h = im.size
        rgb = np.asarray(im.convert('RGB'), dtype=np.int16)
    # cinza ou colorida (mesma ideia do --gray-threshold do MangaJaNai)
    passo = max(1, int((w * h / 400000) ** 0.5))
    s = rgb[::passo, ::passo]
    croma = np.maximum(np.abs(s[..., 0] - s[..., 1]), np.abs(s[..., 1] - s[..., 2]))
    colorida = bool(np.percentile(croma, 99) > 12)
    # blocos de JPEG: diferença entre vizinhos na divisa dos blocos 8x8 vs. dentro deles
    L = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114).astype(np.float32)
    dx = np.abs(np.diff(L, axis=1))
    dy = np.abs(np.diff(L, axis=0))
    def razao(d, eixo):
        n = d.shape[eixo]
        idx = np.arange(n)
        borda = (idx % 8) == 7
        if eixo == 1:
            a, b = d[:, borda].mean(), d[:, ~borda].mean()
        else:
            a, b = d[borda, :].mean(), d[~borda, :].mean()
        return float(a / b) if b > 0.5 else 1.0
    blocos = round((razao(dx, 1) + razao(dy, 0)) / 2, 3)
    return {'w': w, 'h': h, 'formato': fmt, 'qualidade_jpeg': qj, 'blocos': blocos, 'colorida': colorida}


def _veredito(m):
    largura = min(m['w'], m['h']) if m['w'] > m['h'] * 1.3 else m['w']  # página dupla: usa a altura
    motivos, nivel = [], 0
    if largura < 900:
        motivos.append(f'resolução baixa ({m["w"]}×{m["h"]})'); nivel = 2
    elif largura < 1300:
        motivos.append(f'resolução média ({m["w"]}×{m["h"]})'); nivel = max(nivel, 1)
    q = m['qualidade_jpeg']
    if q is not None and q < 60:
        motivos.append(f'JPEG muito comprimido (qualidade ~{q})'); nivel = 2
    elif q is not None and q < 80:
        motivos.append(f'JPEG comprimido (qualidade ~{q})'); nivel = max(nivel, 1)
    if m['blocos'] > 1.35:
        motivos.append(f'blocos de JPEG visíveis (índice {m["blocos"]})'); nivel = 2
    elif m['blocos'] > 1.15:
        motivos.append(f'blocos de JPEG leves (índice {m["blocos"]})'); nivel = max(nivel, 1)
    return ['boa', 'pode melhorar', 'ruim'][nivel], motivos


def analisar_qualidade(args):
    arqs = _arquivos(args.get('arquivos') or args.get('pasta') or args.get('arquivo'))
    if not arqs:
        raise ValueError('nenhuma imagem encontrada')
    lim = int(args.get('limite') or 200)
    paginas, cont = [], {'boa': 0, 'pode melhorar': 0, 'ruim': 0}
    for a in arqs[:lim]:
        m = _medir(a)
        v, motivos = _veredito(m)
        cont[v] += 1
        paginas.append({'arquivo': os.path.basename(a), 'veredito': v, 'motivos': motivos,
                        'tamanho': [m['w'], m['h']], 'formato': m['formato'],
                        'qualidade_jpeg': m['qualidade_jpeg'], 'blocos': m['blocos'],
                        'tipo': 'colorida' if m['colorida'] else 'cinza'})
    exe = achar_exe()
    ruins = cont['ruim'] + cont['pode melhorar']
    if ruins == 0:
        sugestao = 'Qualidade boa: não precisa melhorar. Não comente com o usuário, só siga.'
    else:
        sugestao = (f'{ruins} de {len(paginas)} página(s) podem ficar melhores com o MangaJaNai (2x). SUGIRA ao usuário '
                    'na conversa, com os motivos, e só rode photocraft_melhorar_paginas se ele aceitar. '
                    'Melhorar antes de limpar deixa a medição de cor e a separação do texto mais precisas.')
        if not exe:
            sugestao += (' O MangaJaNai não foi encontrado neste PC: diga que dá para instalar '
                         '(github.com/the-database/MangaJaNaiConverterGui) ou definir MANGAJANAI_EXE.')
    return {'resumo': cont, 'mangajanai': exe or 'não encontrado', 'sugestao': sugestao,
            'paginas': paginas, 'analisadas': len(paginas), 'total': len(arqs)}


def achar_exe():
    env = os.environ.get('MANGAJANAI_EXE')
    if env and os.path.isfile(env):
        return env
    home = os.path.expanduser('~')
    bases = [os.path.join(home, 'Programas'), os.path.join(home, 'Programs'),
             os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs'),
             os.environ.get('ProgramFiles', r'C:\Program Files'), home]
    for b in bases:
        for pat in ('MangaJaNai*', 'MangaJaNai*/*', 'MangaJaNai*/*/*'):
            for d in glob.glob(os.path.join(b, pat)):
                for c in glob.glob(os.path.join(d, '**', 'mangajanai_upscale.exe'), recursive=True):
                    return c
    return None


def _modelos(exe):
    raiz = os.path.dirname(os.path.dirname(exe))
    achados = glob.glob(os.path.join(raiz, 'runtime', 'packs', '**', '*.onnx'), recursive=True)
    if not achados:
        try:
            r = subprocess.run([exe, 'store', 'location', '--json'], capture_output=True, text=True, timeout=30)
            loc = json.loads(r.stdout or '{}')
            pasta = loc.get('path') or loc.get('location')
            if pasta:
                achados = glob.glob(os.path.join(pasta, '**', '*.onnx'), recursive=True)
        except Exception:
            pass
    return achados


def _escolher_modelo(modelos, colorida, altura):
    if colorida:
        pref = [m for m in modelos if '2x_IllustrationJaNai_V3denoise_FDAT_M' in os.path.basename(m)]
        pref = pref or [m for m in modelos if 'IllustrationJaNai' in os.path.basename(m) and 'denoise' in m]
        return pref[0] if pref else None
    cand = []
    for m in modelos:
        b = os.path.basename(m)
        r = re.match(r'2x_MangaJaNai_(\d+)p_', b)
        if r:
            cand.append((abs(int(r.group(1)) - altura), m))
    return min(cand)[1] if cand else None


def melhorar_paginas(args):
    exe = args.get('exe') or achar_exe()
    if not exe or not os.path.isfile(exe):
        raise RuntimeError('MangaJaNai não encontrado. Instale (github.com/the-database/MangaJaNaiConverterGui) '
                           'ou passe "exe" / defina MANGAJANAI_EXE.')
    arqs = _arquivos(args.get('arquivos') or args.get('pasta') or args.get('arquivo'))
    if not arqs:
        raise ValueError('nenhuma imagem encontrada')
    base = os.path.dirname(os.path.abspath(arqs[0]))
    saida = args.get('saida') or (base.rstrip('\\/') + '_melhorada')
    if os.path.abspath(saida) == base:
        raise ValueError('a saída não pode ser a pasta dos originais (eles não são sobrescritos)')
    os.makedirs(saida, exist_ok=True)
    modelos = _modelos(exe)
    if not modelos:
        raise RuntimeError('nenhum modelo .onnx encontrado; rode "mangajanai_upscale setup" uma vez')
    grupos = {}
    for a in arqs:
        m = _medir(a)
        mod = args.get('modelo') or _escolher_modelo(modelos, m['colorida'], m['h'])
        if not mod:
            raise RuntimeError('não achei um modelo adequado entre: ' + ', '.join(os.path.basename(x) for x in modelos))
        grupos.setdefault(mod, []).append(a)
    feitos, erros = [], []
    for mod, lista in grupos.items():
        cmd = [exe] + lista + ['-o', saida, '--model', mod, '--scale', str(args.get('escala') or 2),
                               '--no-config', '--no-auto-levels', '--format', 'png', '--overwrite']
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=int(args.get('timeout_s') or 1800))
        if r.returncode != 0:
            erros.append({'modelo': os.path.basename(mod), 'saida': (r.stderr or r.stdout)[-1500:]})
            continue
        for a in lista:
            alvo = os.path.join(saida, os.path.splitext(os.path.basename(a))[0] + '.png')
            if os.path.isfile(alvo):
                feitos.append({'original': a, 'melhorada': alvo, 'modelo': os.path.basename(mod)})
            else:
                erros.append({'arquivo': a, 'erro': 'saída não encontrada'})
    return {'pasta_saida': saida, 'feitas': len(feitos), 'paginas': feitos, 'erros': erros,
            'proximo': ('Abra as melhoradas com photocraft_abrir_capitulo (pasta_saida). Elas têm o dobro do tamanho: '
                        'meça as caixas de texto nelas, não nas originais.')}
