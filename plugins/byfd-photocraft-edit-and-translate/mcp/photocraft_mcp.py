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
        self.s = socket.create_connection(('127.0.0.1', PORT), timeout=90)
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
    raise RuntimeError(f'ferramenta desconhecida: {name}')


def handle(msg):
    m, mid = msg.get('method'), msg.get('id')
    if m == 'initialize':
        return {'protocolVersion': msg.get('params', {}).get('protocolVersion', PROTOCOL),
                'capabilities': {'tools': {}},
                'serverInfo': {'name': 'byfd-photocraft', 'version': '0.2.0'}}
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
