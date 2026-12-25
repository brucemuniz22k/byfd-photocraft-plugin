#!/usr/bin/env python3
"""MCP server (stdio) that drives PhotoCraft through its local control channel.

PhotoCraft must be started with:
  --control <port> --control-token-file <token file>
  [--automation-read-root <dir>] [--automation-write-root <dir>]
(see setup/ in this plugin). The server itself uses only the standard library;
the photocraft_confinar_limpeza tool (balloon_guard.py) also needs numpy, scipy and Pillow.

Environment:
  PHOTOCRAFT_PORT        control port (default 7878)
  PHOTOCRAFT_TOKEN_FILE  token file (default: %LOCALAPPDATA%\\PhotoCraftControl\\control.token
                         on Windows, ~/.photocraft-control/control.token elsewhere)
  PHOTOCRAFT_ALLOW_SAVE  "1" to allow save/export methods (default: refused, the user saves)
"""
import base64
import json
import os
import socket
import subprocess
import sys

PORT = int(os.environ.get('PHOTOCRAFT_PORT', '7878'))
if os.name == 'nt':
    _default_tok = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'PhotoCraftControl', 'control.token')
else:
    _default_tok = os.path.join(os.path.expanduser('~'), '.photocraft-control', 'control.token')
TOKEN_FILE = os.environ.get('PHOTOCRAFT_TOKEN_FILE', _default_tok)
ALLOW_SAVE = os.environ.get('PHOTOCRAFT_ALLOW_SAVE', '0') == '1'
SAVE_WORDS = ('save', 'export', 'write')
PROTOCOL = '2025-06-18'


def port_owner():
    """Return the executable path listening on PORT (Windows only), or None if unknown."""
    if os.name != 'nt':
        return None
    ps = ("$c=Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort %d -State Listen -ErrorAction SilentlyContinue | "
          "Select-Object -First 1; if($c){(Get-Process -Id $c.OwningProcess).Path}" % PORT)
    try:
        out = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', ps],
                             capture_output=True, text=True, timeout=20)
        return out.stdout.strip() or ''
    except Exception:
        return None


class Channel:
    def __init__(self):
        self.s = None
        self.f = None
        self.n = 0

    def connect(self):
        if self.f:
            return
        owner = port_owner()
        if owner == '':
            raise RuntimeError(f'Nada escutando em 127.0.0.1:{PORT}. Abra o PhotoCraft pelo atalho com canal de controle.')
        if owner is not None and 'photocraft' not in os.path.basename(owner).lower():
            raise RuntimeError(f'A porta {PORT} pertence a "{owner}", não ao PhotoCraft. Token não enviado.')
        try:
            tok = open(TOKEN_FILE, encoding='ascii').read().strip()
        except OSError:
            raise RuntimeError(f'Arquivo de token não encontrado: {TOKEN_FILE}')
        self.s = socket.create_connection(('127.0.0.1', PORT), timeout=600)
        self.f = self.s.makefile('rwb')
        self.n = 0
        self._raw('auth', {'token': tok})

    def close(self):
        try:
            if self.s:
                self.s.close()
        finally:
            self.s = self.f = None

    def _raw(self, method, params):
        self.n += 1
        self.f.write((json.dumps({'id': self.n, 'method': method, 'params': params or {}}) + '\n').encode())
        self.f.flush()
        line = self.f.readline()
        if not line:
            raise ConnectionError('PhotoCraft fechou a conexão.')
        r = json.loads(line)
        if not r.get('ok'):
            raise RuntimeError(f'{method}: {r.get("error")}')
        return r.get('result')

    def call(self, method, params=None):
        for attempt in (0, 1):
            try:
                self.connect()
                return self._raw(method, params)
            except (ConnectionError, OSError):
                self.close()
                if attempt:
                    raise


CH = Channel()


def guard(method, params):
    if ALLOW_SAVE:
        return
    names = [method.lower()]
    if isinstance(params, dict):
        for k in ('command', 'item', 'menu'):
            if isinstance(params.get(k), str):
                names.append(params[k].lower())
    if any(w in n for n in names for w in SAVE_WORDS):
        raise RuntimeError('Salvar/exportar está bloqueado: quem salva é o usuário. '
                           '(Para liberar, defina PHOTOCRAFT_ALLOW_SAVE=1.)')


def find_image(obj):
    if isinstance(obj, dict):
        for k in ('png', 'data', 'base64', 'image'):
            v = obj.get(k)
            if isinstance(v, str) and len(v) > 100:
                return v
        for v in obj.values():
            r = find_image(v)
            if r:
                return r
    return None


TOOLS = [
    {'name': 'photocraft_status',
     'description': 'Verifica se o PhotoCraft está aberto com o canal de controle e autentica. Retorna o estado da interface (ui.inspect).',
     'inputSchema': {'type': 'object', 'properties': {}}},
    {'name': 'photocraft_commands',
     'description': 'Lista os comandos do motor (engine.commands) que esta versão do PhotoCraft aceita.',
     'inputSchema': {'type': 'object', 'properties': {}}},
    {'name': 'photocraft_call',
     'description': ('Chama um método do canal de controle do PhotoCraft. Ex.: ui.inspect, ui.set {tool, brushSize, zoom}, '
                     'ui.pointer {events:[{kind:down|move|up,x,y,pressure}]} (coords do documento), ui.key, ui.type, '
                     'engine.execute {command, params}, app.open {path}, layer.list, layer.select. Salvar/exportar é bloqueado.'),
     'inputSchema': {'type': 'object', 'properties': {
         'method': {'type': 'string'}, 'params': {'type': 'object'}}, 'required': ['method']}},
    {'name': 'photocraft_screenshot',
     'description': 'Captura a janela do PhotoCraft (ui.screenshot) e devolve a imagem; opcionalmente grava em save_to.',
     'inputSchema': {'type': 'object', 'properties': {'save_to': {'type': 'string'}}}},
    {'name': 'photocraft_confinar_limpeza',
     'description': ('OBRIGATÓRIO depois de limpar balões e posicionar o texto: põe uma máscara na camada de limpeza '
                     'que esconde todo branco que vazou para fora dos balões (borda, pontas e arte em volta voltam '
                     'ao original). Acha os balões pelas camadas de texto. Rode primeiro com dry=true e preview '
                     '(vermelho = vai voltar ao original, azul = interior do balão); se aparecer texto original '
                     'em vermelho (texto que atravessava a borda), passe essas áreas em protect. '
                     'Precisa de numpy, scipy e Pillow no Python do plugin.'),
     'inputSchema': {'type': 'object', 'properties': {
         'document': {'type': 'integer', 'description': 'índice do documento (aba); padrão: o ativo'},
         'layer': {'type': 'string', 'description': 'camada de limpeza (padrão "Limpeza")'},
         'band': {'type': 'integer', 'description': 'largura da faixa em volta do balão, px (padrão 30)'},
         'protect': {'type': 'array', 'items': {'type': 'array', 'items': {'type': 'integer'}},
                     'description': 'retângulos [x,y,w,h] que não devem voltar ao original'},
         'dry': {'type': 'boolean', 'description': 'só calcula (não pinta a máscara)'},
         'preview': {'type': 'string', 'description': 'caminho .png para gravar a prévia'}}}},
]

CAIXAS = {'type': 'array', 'items': {'type': 'array', 'items': {'type': 'number'}, 'minItems': 4, 'maxItems': 4},
          'description': 'uma caixa [x, y, largura, altura] (pixels do documento) em volta de cada bloco de texto ORIGINAL'}
DOC = {'type': 'integer', 'description': 'índice do documento (aba); padrão: o ativo'}
TOOLS += [
    {'name': 'photocraft_verificar',
     'description': ('Confere se está tudo pronto: Python com numpy/scipy/Pillow, comandos que o plugin usa nesta versão '
                     'do PhotoCraft (Remover, Sensível ao Conteúdo, laço, degradê, texto, contorno) e se a fonte está '
                     'instalada. Rode uma vez no começo da sessão.'),
     'inputSchema': {'type': 'object', 'properties': {'fonte': {'type': 'string', 'description': 'opcional; sugestão "Lula Borges" (se não estiver instalada, mostra a alternativa usada)'}}}},
    {'name': 'photocraft_glossario',
     'description': ('Lê o glossário (glossario.tsv) e a memória (memoria.md) da obra ANTES de traduzir. Com "texto" (o texto '
                     'original da página ou do capítulo), devolve só os termos que aparecem nele. Use os termos sempre '
                     'iguais e siga a memória (jeito de falar de cada personagem). Se houver "conflitos", resolva antes.'),
     'inputSchema': {'type': 'object', 'properties': {
         'pasta': {'type': 'string', 'description': 'pasta da obra'},
         'texto': {'type': 'string', 'description': 'texto original para filtrar os termos que importam'},
         'limite_memoria': {'type': 'integer', 'description': 'máx. de caracteres da memória (padrão 20000)'}},
         'required': ['pasta']}},
    {'name': 'photocraft_glossario_salvar',
     'description': ('Salva termos novos no glossário da obra e acrescenta notas/resumo na memória. Use ao fim de cada '
                     'capítulo: nomes, golpes, apelidos e bordões novos; e um resumo curto do capítulo e de como cada '
                     'personagem fala. Termo que já existe com outra tradução NÃO é trocado (volta em "conflitos") a '
                     'menos que "substituir": true, que só deve ser usado com o OK do usuário.'),
     'inputSchema': {'type': 'object', 'properties': {
         'pasta': {'type': 'string'},
         'termos': {'type': 'array', 'items': {'type': 'object', 'properties': {
             'original': {'type': 'string'}, 'traducao': {'type': 'string'}, 'nota': {'type': 'string'}},
             'required': ['original', 'traducao']}},
         'substituir': {'type': 'boolean'},
         'memoria': {'type': 'string', 'description': 'notas para acrescentar (ex.: "Kenji fala gírias, chama o irmão de MANO")'},
         'resumo': {'type': 'object', 'properties': {'capitulo': {'type': 'string'}, 'texto': {'type': 'string'}}}},
         'required': ['pasta']}},
    {'name': 'photocraft_amostrar_cores',
     'description': ('Mede, na página ORIGINAL, para cada caixa de texto: a cor do fundo do balão (liso, ou degradê com as '
                     'duas cores e a direção), a cor das letras, o contorno (cor e largura) se houver, e o tamanho das '
                     'letras. Substitui o conta-gotas: use a cor do texto e o contorno no texto traduzido.'),
     'inputSchema': {'type': 'object', 'properties': {'document': DOC, 'caixas': CAIXAS}, 'required': ['caixas']}},
    {'name': 'photocraft_limpar_baloes',
     'description': ('Limpa os balões de uma vez: acha o interior de cada balão a partir da caixa do texto e preenche com a '
                     'cor do fundo (ou com o degradê medido) na camada "Limpeza" (criada como cópia da página se não '
                     'existir). Usa o contorno exato do interior: o branco não passa da borda. Caixas que não estão em '
                     'balão voltam em "fora_de_balao" (use photocraft_remover_texto_arte nelas). Rode antes com '
                     'dry=true e preview para conferir (azul = área que será limpa, vermelho = fora de balão).'),
     'inputSchema': {'type': 'object', 'properties': {
         'document': DOC, 'caixas': CAIXAS,
         'camada': {'type': 'string', 'description': 'padrão "Limpeza"'},
         'expandir': {'type': 'integer', 'description': 'cresce a área limpa N px (padrão 0; use 1 se sobrar contorno de letra)'},
         'dry': {'type': 'boolean'}, 'preview': {'type': 'string', 'description': 'caminho .png da prévia'}},
         'required': ['caixas']}},
    {'name': 'photocraft_remover_texto_arte',
     'description': ('Apaga texto que está sobre a arte (fora de balão) com a ferramenta Remover do PhotoCraft, só em volta '
                     'das letras, na camada "Limpeza". Se o Remover falhar, usa o Preenchimento Sensível ao Conteúdo. '
                     'Linhas da arte cortadas pelo texto podem precisar de redesenho à mão depois.'),
     'inputSchema': {'type': 'object', 'properties': {
         'document': DOC, 'caixas': CAIXAS,
         'metodo': {'type': 'string', 'enum': ['remover', 'contentAware']},
         'margem': {'type': 'integer', 'description': 'px em volta das letras (padrão 3)'},
         'camada': {'type': 'string'}, 'dry': {'type': 'boolean'}, 'preview': {'type': 'string'}},
         'required': ['caixas']}},
    {'name': 'photocraft_encaixar_texto',
     'description': ('Cria o texto traduzido de UM balão já encaixado: mede com a própria fonte e acha o maior tamanho em que '
                     'o texto preenche o formato do balão (linhas do meio mais largas em balão oval), quebra palavras '
                     'longas com hífen, centraliza e põe em caixa alta. Teto do tamanho: ~1,25× o tamanho das letras '
                     'originais. Aplica cor e contorno. Passe "caixa" (o texto original dentro do balão) ou "area" para '
                     'texto fora de balão. Estilos: normal (fala), italico (fora do balão, pensamento, gemido baixo), '
                     'negrito_italico (grito).'),
     'inputSchema': {'type': 'object', 'properties': {
         'document': DOC,
         'caixa': {'type': 'array', 'items': {'type': 'number'}, 'description': '[x, y, w, h] do texto original no balão'},
         'area': {'type': 'array', 'items': {'type': 'number'}, 'description': '[x, y, w, h] livre (texto fora de balão)'},
         'texto': {'type': 'string'},
         'fonte': {'type': 'string', 'description': 'família (opcional). Sem ela, usa a sugestão Lula Borges se instalada, senão uma fonte de HQ ou do sistema e avisa em aviso_fonte'},
         'estilo': {'type': 'string', 'enum': ['normal', 'italico', 'negrito', 'negrito_italico']},
         'cor': {'type': 'string', 'description': '#rrggbb (use a cor medida do texto original)'},
         'contorno': {'type': 'object', 'properties': {'cor': {'type': 'string'}, 'largura_px': {'type': 'integer'}}},
         'margem': {'type': 'number', 'description': '% de folga até a borda do balão (padrão 12)'},
         'tamanho_max_pt': {'type': 'number'}, 'tamanho_min_pt': {'type': 'number'},
         'entrelinha': {'type': 'number', 'description': 'múltiplo do tamanho (padrão 1.08)'},
         'caixa_alta': {'type': 'boolean'}, 'hifenizar': {'type': 'boolean'},
         'criar': {'type': 'boolean', 'description': 'false = só calcula e devolve as linhas'},
         'nome': {'type': 'string'}},
         'required': ['texto']}},
    {'name': 'photocraft_revisao',
     'description': ('Revisão em tabela (.tsv, abre no Excel): "exportar" grava as linhas que você passar (pagina, balao, '
                     'original, traducao, estilo, nota) para o usuário revisar ANTES de aplicar; "exportar_documento" '
                     'grava os textos já criados no documento (com o id da camada); "ler" devolve as linhas (com as '
                     'correções do usuário); "substituir" troca um trecho em todas as traduções (ex.: nome de '
                     'personagem); "aplicar" troca nas camadas de texto do documento o que mudou na tabela.'),
     'inputSchema': {'type': 'object', 'properties': {
         'acao': {'type': 'string', 'enum': ['exportar', 'exportar_documento', 'ler', 'substituir', 'aplicar']},
         'arquivo': {'type': 'string'}, 'document': DOC,
         'linhas': {'type': 'array', 'items': {'type': 'object'}},
         'acrescentar': {'type': 'boolean'}, 'pagina': {'type': 'string'},
         'de': {'type': 'string'}, 'para': {'type': 'string'}, 'coluna': {'type': 'string'}},
         'required': ['acao', 'arquivo']}},
    {'name': 'photocraft_abrir_capitulo',
     'description': ('Abre um capítulo no PhotoCraft a partir de .cbz, .zip, .pdf ou de uma pasta: extrai as páginas em ordem '
                     'para a pasta "<nome>_paginas" ao lado do arquivo e abre cada uma numa aba (de "limite" em '
                     '"limite", padrão 10). A pasta precisa estar dentro da pasta liberada para o Claude (padrão Downloads).'),
     'inputSchema': {'type': 'object', 'properties': {
         'arquivo': {'type': 'string'}, 'abrir': {'type': 'boolean'},
         'inicio': {'type': 'integer'}, 'limite': {'type': 'integer'}, 'dpi': {'type': 'integer'}},
         'required': ['arquivo']}},
    {'name': 'photocraft_analisar_qualidade',
     'description': ('Analisa a qualidade das páginas (arquivos ou pasta) ANTES de limpar: resolução, compressão e blocos de '
                     'JPEG, cinza ou colorida. Devolve um veredito por página (boa / pode melhorar / ruim) e uma sugestão. '
                     'Se houver páginas ruins, SUGIRA ao usuário melhorar com o MangaJaNai e espere a resposta; nunca '
                     'rode a melhora sem ele aceitar. Se tudo estiver bom, siga sem comentar.'),
     'inputSchema': {'type': 'object', 'properties': {
         'arquivos': {'type': 'array', 'items': {'type': 'string'}, 'description': 'imagens das páginas'},
         'pasta': {'type': 'string', 'description': 'pasta com as páginas (em vez de arquivos)'},
         'limite': {'type': 'integer', 'description': 'máx. de páginas analisadas (padrão 200)'}}}},
    {'name': 'photocraft_melhorar_paginas',
     'description': ('Melhora as páginas com o MangaJaNai (2x, sem mexer nos níveis) e grava PNGs numa pasta nova '
                     '("<pasta>_melhorada"); os originais nunca são sobrescritos. Escolhe o modelo sozinho: MangaJaNai '
                     'para página cinza (pela altura) e IllustrationJaNai para colorida. SÓ rode depois que o usuário '
                     'aceitar a sugestão de photocraft_analisar_qualidade. Usa a GPU e pode demorar: mande no máximo '
                     '~20 páginas por chamada.'),
     'inputSchema': {'type': 'object', 'properties': {
         'arquivos': {'type': 'array', 'items': {'type': 'string'}},
         'pasta': {'type': 'string'},
         'saida': {'type': 'string', 'description': 'pasta de saída (padrão: <pasta>_melhorada)'},
         'escala': {'type': 'number', 'description': 'padrão 2'},
         'modelo': {'type': 'string', 'description': 'caminho de um .onnx específico (opcional)'},
         'exe': {'type': 'string', 'description': 'caminho do mangajanai_upscale.exe (opcional; padrão: procura sozinho ou MANGAJANAI_EXE)'},
         'timeout_s': {'type': 'integer'}}}},
    {'name': 'photocraft_fontes',
     'description': ('Lista as fontes instaladas, agrupadas por categoria (hq, titulo, manuscrita, serifa, sem_serifa, '
                     'outra), e diz se a Lula Borges está instalada. Com "amostra" (caminho .png), gera uma folha com '
                     'a "texto" escrita em cada fonte (de "familias" ou das listadas) para comparar com a letra da capa '
                     'ou do balão e escolher a mais parecida. Use na skill font-finder.'),
     'inputSchema': {'type': 'object', 'properties': {
         'categoria': {'type': 'string', 'enum': ['hq', 'titulo', 'manuscrita', 'serifa', 'sem_serifa', 'outra']},
         'busca': {'type': 'string', 'description': 'trecho do nome da família'},
         'amostra': {'type': 'string', 'description': 'caminho .png da folha de amostras (opcional)'},
         'familias': {'type': 'array', 'items': {'type': 'string'}, 'description': 'famílias para a amostra'},
         'texto': {'type': 'string', 'description': 'frase da amostra (ex.: o título da capa)'},
         'fundo': {'type': 'string'}, 'cor': {'type': 'string'},
         'max': {'type': 'integer', 'description': 'máx. de fontes na amostra sem "familias" (padrão 24)'}}}},
]


def _com_previa(res, path):
    out = [{'type': 'text', 'text': json.dumps(res, ensure_ascii=False)[:60000]}]
    if path and os.path.exists(path):
        with open(path, 'rb') as fh:
            out.append({'type': 'image', 'data': base64.b64encode(fh.read()).decode(), 'mimeType': 'image/png'})
    return {'content': out}


def run_novas(name, args):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if name == 'photocraft_verificar':
        import limpeza
        return text(limpeza.verificar(CH, args))
    if name == 'photocraft_glossario':
        import projeto
        return text(projeto.glossario(args))
    if name == 'photocraft_glossario_salvar':
        import projeto
        return text(projeto.glossario_salvar(args))
    if name == 'photocraft_amostrar_cores':
        import limpeza
        return text(limpeza.amostrar_cores(CH, args))
    if name == 'photocraft_limpar_baloes':
        import limpeza
        return _com_previa(limpeza.limpar_baloes(CH, args), args.get('preview'))
    if name == 'photocraft_remover_texto_arte':
        import limpeza
        return _com_previa(limpeza.remover_texto_arte(CH, args), args.get('preview'))
    if name == 'photocraft_encaixar_texto':
        import texto
        return text(texto.encaixar_texto(CH, args))
    if name == 'photocraft_revisao':
        import projeto
        return text(projeto.revisao(CH, args))
    if name == 'photocraft_analisar_qualidade':
        import qualidade
        return text(qualidade.analisar_qualidade(args))
    if name == 'photocraft_melhorar_paginas':
        import qualidade
        return text(qualidade.melhorar_paginas(args))
    if name == 'photocraft_fontes':
        import fontes
        res = fontes.listar(args)
        return _com_previa(res, args.get('amostra'))
    if name == 'photocraft_abrir_capitulo':
        import projeto
        return text(projeto.abrir_capitulo(CH, args))
    return None


def text(obj):
    return {'content': [{'type': 'text', 'text': obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)[:60000]}]}


def run_tool(name, args):
    if name == 'photocraft_status':
        return text({'port': PORT, 'ui': CH.call('ui.inspect')})
    if name == 'photocraft_commands':
        return text(CH.call('engine.commands'))
    if name == 'photocraft_call':
        m, p = args['method'], args.get('params') or {}
        guard(m, p)
        return text(CH.call(m, p))
    if name == 'photocraft_screenshot':
        r = CH.call('ui.screenshot', {'focus': False})
        b64 = find_image(r)
        if not b64:
            return text(r)
        out = []
        if args.get('save_to'):
            with open(args['save_to'], 'wb') as fh:
                fh.write(base64.b64decode(b64))
            out.append({'type': 'text', 'text': f'gravado em {args["save_to"]}'})
        out.append({'type': 'image', 'data': b64, 'mimeType': 'image/png'})
        return {'content': out}
    if name == 'photocraft_confinar_limpeza':
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import balloon_guard
        res = balloon_guard.apply(CH, args.get('document'), args.get('layer') or 'Limpeza',
                                  int(args.get('band') or 30), bool(args.get('dry')), args.get('preview'),
                                  protect=args.get('protect') or [])
        out = [{'type': 'text', 'text': json.dumps(res, ensure_ascii=False)}]
        if args.get('preview'):
            with open(args['preview'], 'rb') as fh:
                out.append({'type': 'image', 'data': base64.b64encode(fh.read()).decode(), 'mimeType': 'image/png'})
        return {'content': out}
    r = run_novas(name, args)
    if r is not None:
        return r
    raise RuntimeError(f'ferramenta desconhecida: {name}')


def handle(msg):
    m, mid = msg.get('method'), msg.get('id')
    if m == 'initialize':
        return {'protocolVersion': msg.get('params', {}).get('protocolVersion', PROTOCOL),
                'capabilities': {'tools': {}},
                'serverInfo': {'name': 'byfd-photocraft', 'version': '0.4.0'}}
    if m == 'tools/list':
        return {'tools': TOOLS}
    if m == 'tools/call':
        p = msg.get('params', {})
        try:
            return run_tool(p.get('name'), p.get('arguments') or {})
        except Exception as e:
            return {'content': [{'type': 'text', 'text': f'Erro: {e}'}], 'isError': True}
    if m == 'ping':
        return {}
    if mid is None:
        return None  # notification
    raise KeyError(m)


def main():
    sys.stdin.reconfigure(encoding='utf-8', errors='replace')
    sys.stdout.reconfigure(encoding='utf-8')
    for line in sys.stdin:
        line = line.strip().lstrip('﻿')
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        mid = msg.get('id')
        try:
            res = handle(msg)
            if mid is None:
                continue
            reply = {'jsonrpc': '2.0', 'id': mid, 'result': res}
        except KeyError:
            reply = {'jsonrpc': '2.0', 'id': mid, 'error': {'code': -32601, 'message': 'method not found'}}
        except Exception as e:
            reply = {'jsonrpc': '2.0', 'id': mid, 'error': {'code': -32603, 'message': str(e)}}
        sys.stdout.write(json.dumps(reply, ensure_ascii=False) + '\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
