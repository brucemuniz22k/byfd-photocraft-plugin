"""Teste de ponta a ponta sem o PhotoCraft: python testes/gerar_pagina.py pagina.png && python testes/e2e.py pagina.png
(usa Arial no Windows/macOS ou DejaVu Sans no Linux; --falha simula o Remover falhando)."""
import sys, json, os
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'plugins', 'byfd-photocraft-edit-and-translate', 'mcp'))
sys.path.insert(0, AQUI)
import numpy as np
from PIL import Image
import fake_pc, limpeza as L, texto as T
pag = next((a for a in sys.argv[1:] if not a.startswith('--')), 'pagina.png')
g=json.load(open(pag+'.json'))
def _fonte_teste():
    for f in ('Arial', 'DejaVu Sans', 'Liberation Sans'):
        try:
            T.achar_fonte(f, 'negrito'); T.achar_fonte(f, 'negrito_italico')
            return f
        except RuntimeError:
            pass
    sys.exit('Instale Arial ou DejaVu Sans (com negrito e negrito itálico) para rodar o teste.')
FONTE = _fonte_teste()
arq,idx,fam,est=T.achar_fonte(FONTE,'negrito')
arq2,_,fam2,est2=T.achar_fonte(FONTE,'negrito_italico')
pc=fake_pc.FakePC(os.path.abspath(pag), fontes={(fam,est):arq,(fam2,est2):arq2}, remove_falha='--falha' in sys.argv)
caixas={k:v['caixa'] for k,v in g.items()}
print('verificar', json.dumps(L.verificar(pc,{'fonte':FONTE}),ensure_ascii=False)[:400])
cores=L.amostrar_cores(pc,{'caixas':list(caixas.values())})
for r in cores['resultado']: print(' cores', r)
d=L.limpar_baloes(pc,{'caixas':list(caixas.values()),'dry':True,'preview':'prev_limpar.png'})
print('dry', [ (x['balao'], x['fundo'].get('cor') or (x['fundo']['de'],x['fundo']['para'])) for x in d['limpos']], 'fora', d['fora_de_balao'])
r=L.limpar_baloes(pc,{'caixas':list(caixas.values())})
print('limpo', [x.get('poligonos') for x in r['limpos']], [l['name'] for l in pc.layers])
r=L.remover_texto_arte(pc,{'caixas':r['fora_de_balao'],'preview':'prev_arte.png'})
print('arte', r['areas'])
ajust={tuple(a['caixa']):a.get('caixa_ajustada',a['caixa']) for a in r['areas']}
trad={'liso':'OLÁ, MEU AMIGO! QUANTO TEMPO!','degrade':'O QUE ESTÁ ACONTECENDO AQUI?','estreito':'ALÉM DISSO, TEM MAIS','aberto':'HUM...'}
cor_por={tuple(x['caixa']):x for x in cores['resultado']}
for k,t in trad.items():
    c=cor_por[tuple(caixas[k])]
    r=T.encaixar_texto(pc,{'caixa':caixas[k],'texto':t,'fonte':FONTE,'estilo':'negrito','cor':c['texto'],'contorno':c['contorno']})
    print('texto',k,r)
c=cor_por[tuple(caixas['arte'])]
r=T.encaixar_texto(pc,{'area':caixas['arte'],'texto':'BUM CRASH','fonte':FONTE,'estilo':'negrito_italico','cor':c['texto'],'contorno':c['contorno'],'margem':0})
print('texto arte',r)
out=pc.composto(); out.save('resultado.png')
# conferências: fora dos balões e das áreas de arte, a camada Limpeza é igual ao original
orig=np.asarray(Image.open(pag).convert('RGB')).astype(np.float32)
limp=next(l for l in pc.layers if l['name']=='Limpeza')['img']
import imagem as I
pg=I.Pagina(pag); perm=np.zeros(orig.shape[:2],bool)
for k,b in caixas.items():
    bb=pg.balao(b)
    if bb: perm|=bb['interior']
    else:
        x,y,w,h=ajust.get(tuple(b),b); perm[y-12:y+h+12,x-12:x+w+12]=True
mud=(np.abs(limp-orig).sum(-1)>1)
fora=int((mud&~perm).sum())
print('pixels mudados fora das áreas permitidas:', fora, 'dentro:', int((mud&perm).sum()))
assert fora == 0, 'a limpeza saiu das áreas permitidas'
print('OK')
