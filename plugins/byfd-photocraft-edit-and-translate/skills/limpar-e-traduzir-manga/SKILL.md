---
name: limpar-e-traduzir-manga
description: Limpar e traduzir mangá/HQ no PhotoCraft (ou outro editor de imagem). Use quando o usuário pedir para limpar balões, apagar texto, redesenhar a arte embaixo do texto, traduzir, diagramar ou "typesetar" páginas de mangá, manhwa ou quadrinhos, abrir um capítulo (.cbz/.zip/.pdf), manter glossário da obra ou revisar traduções numa tabela. Cobre limpeza de balão liso e em degradê, texto sobre a arte, redesenho, encaixe de fonte/estilo/cor/contorno e regras de tradução para PT-BR.
---

# Limpar e traduzir mangá/HQ

Fluxo em três etapas: **limpeza → redesenho → diagramação (texto)**. Faça uma página de cada vez e confira o resultado com uma captura de tela antes de seguir.

## Regras de ouro

- **Nunca salve** o arquivo (nada de Ctrl+S / Salvar como) a não ser que o usuário peça. Quem salva é o usuário.
- **Não abra o editor do zero** se ele já estiver aberto; use o que está aberto.
- **Nunca trabalhe na camada original.** Duplique a camada da imagem e limpe na cópia, ou crie camadas novas acima. (As ferramentas do plugin criam e usam a camada "Limpeza" sozinhas.)
- **Não mexa em onomatopeias (SFX)** a menos que o usuário peça; só diálogo, narração e pensamentos.
- **Cores reais, nunca deduzidas.** Muitos balões não são 100% brancos e o texto nem sempre é preto. Meça com `photocraft_amostrar_cores` (ou o conta-gotas, Alt + clique, sem o plugin).
- **A limpeza nunca pode sair do balão.** Nenhum branco pode cobrir a borda do balão, as pontas, ou a arte em volta.

## Modos de trabalho

- **Completo** (padrão): limpar, redesenhar e diagramar o texto traduzido.
- **Só limpar**: quando o usuário pedir só a limpeza ("só limpa", "deixa limpo que eu letreio"), faça a etapa 1 e o redesenho, e pare. Não crie texto.
- **Só traduzir**: quando ele pedir só a tradução (sem mexer na imagem), entregue a tabela de revisão (veja "Revisão em tabela").

## Fluxo com as ferramentas do plugin (PhotoCraft)

Se as ferramentas `photocraft_*` estiverem disponíveis, este é o caminho. Elas trabalham pelo canal de controle, sem o mouse do usuário.

### 0. Preparar (uma vez por sessão)
1. `photocraft_status`: o PhotoCraft precisa estar aberto pelo atalho com canal de controle. Se não estiver, peça ao usuário para abrir pelo atalho criado em `setup/` (não abra você mesmo).
2. `photocraft_verificar`: confere Python (numpy, scipy, Pillow), os comandos desta versão do PhotoCraft e a fonte. A **Lula Borges** é só sugestão, não requisito: se não estiver instalada, o plugin usa outra (de HQ ou do sistema) e diz qual; siga normalmente, e no máximo mencione ao usuário que pode instalá-la ou escolher outra. Se faltar Python/comandos, diga o que instalar e siga com o que dá.
3. **Qualidade (opcional)**: antes de abrir o capítulo, rode `photocraft_analisar_qualidade` nas páginas (arquivos ou pasta). Se tudo vier "boa", siga sem comentar. Se houver páginas "pode melhorar" ou "ruim", **sugira** ao usuário na conversa, com os motivos, melhorar com o MangaJaNai, e espere a resposta. Se ele aceitar, `photocraft_melhorar_paginas` (no máximo ~20 por chamada) e abra a pasta `_melhorada` no lugar das originais; as caixas de texto passam a ser medidas nelas (o dobro do tamanho). Se ele recusar, siga com as originais e não pergunte de novo nesta obra.
4. Capítulo em arquivo: `photocraft_abrir_capitulo` com o .cbz, .zip, .pdf ou a pasta. Ele extrai as páginas em ordem e abre de 10 em 10. (.cbr/.rar: peça para extrair com o 7-Zip.)

### 1. Contexto antes de traduzir
1. Descubra a **pasta da obra** (pergunte uma vez se não souber; normalmente a pasta acima da pasta do capítulo).
2. `photocraft_glossario` com a pasta e com o texto original do capítulo em `texto`: traz só os termos que aparecem e a **memória** (jeito de falar de cada personagem, decisões já tomadas, resumo dos capítulos anteriores). Use os termos **exatamente** como estão. Se vier "conflitos", pergunte ao usuário qual vale.
3. **Nomes (opcional)**: em obra nova, ou quando aparecer personagem que não está no glossário, ofereça a skill `name-adaptation` (opções para adaptar os nomes à língua da tradução). Só sugere; sem resposta, os nomes ficam como no original.
4. **Fonte**: em obra nova ou capa, use a skill `font-finder` para escolher a fonte com o usuário (Lula Borges como base, ou a mais parecida com o original).
5. **Leia o capítulo inteiro antes de traduzir a primeira página** (capturas de cada aba). Piadas, trocadilhos e quem fala com quem dependem do contexto.

### 2. Limpeza (por página)
1. Olhe a página (captura) e anote uma caixa `[x, y, largura, altura]` em pixels do documento em volta de cada bloco de texto original (não pegue onomatopeias). Use `document.inspect` (via `photocraft_call` → `engine.execute`) para saber o tamanho da página.
2. `photocraft_limpar_baloes` com `dry: true` e `preview`: azul = o que será limpo; caixa vermelha = texto fora de balão. Confira se o azul cobre só o interior dos balões.
3. Rode de novo sem `dry`. Ele preenche o interior de cada balão com a cor medida (ou com o **degradê** medido, nas duas cores e na direção certas), na camada "Limpeza", com o contorno exato do balão: nada passa da borda.
   - Avisos: "degradê irregular" → confira e retoque com pincel macio; "balão sem borda" → limpou só em volta do texto.
4. Caixas em `fora_de_balao` (texto sobre a arte): `photocraft_remover_texto_arte`. Ele separa as letras (e o contorno delas) da arte e apaga com a ferramenta **Remover** do PhotoCraft (se falhar, usa o **Preenchimento Sensível ao Conteúdo**). Use `preview` antes para conferir a área.
5. Captura de tela em 100% nas bordas dos balões e onde havia texto sobre a arte.

### 3. Redesenho (texto sobre arte)
O Remover reconstrói a maior parte, mas **linhas da arte cortadas pelo texto** (cabelo, contornos, hachuras) podem precisar de redesenho à mão. Veja a seção "Redesenho" abaixo.

### 4. Texto
1. `photocraft_amostrar_cores` com as mesmas caixas: cor do texto, contorno (cor e largura) e tamanho das letras originais.
2. Para cada balão, `photocraft_encaixar_texto` com a caixa do texto original, a tradução, o estilo, a cor e o contorno medidos. Ele acha o **maior tamanho em que o texto preenche o formato do balão** (linhas do meio mais largas em balão oval), quebra palavra longa com hífen só quando precisa, centraliza e põe em caixa alta. O tamanho não passa de ~1,25× o das letras originais.
   - Texto fora de balão: passe `area` em vez de `caixa` e `margem: 0`, e sempre um `contorno`.
   - Não coube: encurte a tradução (sem mudar o sentido) antes de diminuir `margem` ou `tamanho_min_pt`.
   - Use `criar: false` para só ver as linhas antes de criar.
3. Captura de tela em 100% para conferir. Se o PhotoCraft avisar que desenhou maior que o previsto, refaça com `tamanho_max_pt` menor.

### 5. Fim da página / do capítulo
- Rode `photocraft_confinar_limpeza` se a página foi limpa com retângulos (`select.rect` + `edit.fill`) em vez de `photocraft_limpar_baloes`. Com `photocraft_limpar_baloes` ele é opcional (segurança extra).
- No fim do capítulo: `photocraft_glossario_salvar` com os nomes, golpes, apelidos e bordões novos e um `resumo` curto do capítulo (inclua como cada personagem fala). Se voltar "conflitos", pergunte ao usuário antes de usar `substituir: true`.

### Revisão em tabela
Quando forem muitas páginas, ou quando o usuário quiser revisar antes:
1. `photocraft_revisao` `acao: "exportar"` com uma linha por balão: `pagina`, `balao`, `original`, `traducao`, `estilo`, `nota`. Diga ao usuário que ele pode abrir o .tsv no Excel/Planilhas, corrigir a coluna "traducao" e salvar.
2. Depois, `acao: "ler"` e use as traduções corrigidas.
3. Trocar um termo em tudo (ex.: nome de personagem): `acao: "substituir"` com `de` e `para`.
4. Textos já criados: `acao: "exportar_documento"` grava o texto de cada camada com o id dela; depois de o usuário corrigir, `acao: "aplicar"` troca nas camadas o que mudou. Confira o encaixe depois.

## Limpeza à mão (sem o plugin, ou para retoques)

### Balão liso (cor única)
1. Varinha mágica (W) dentro do balão, tolerância ~5–10. Shift + clique para somar vários balões.
2. Balão aberto ou que "vaza" para a arte: selecione com o laço (L) em vez da varinha.
3. Expanda a seleção 1–2 px e preencha com a cor amostrada do balão. O texto some e a borda continua suave (sem serrilhado).
   - Pelo canal de controle, prefira `photocraft_limpar_baloes`. Se usar `select.rect` + `edit.fill`, use retângulos por linha de texto, justos às letras, e depois **confine a limpeza ao balão** (abaixo). Nunca um retângulo único cobrindo o balão inteiro.
4. Sobras (pontuação como "!" e "?" costuma sobrar) → pincel duro, 100%, cor amostrada.

### Confinar a limpeza ao balão (quando limpar com retângulos)
1. Rode `photocraft_confinar_limpeza` com `dry: true` e `preview: "<scratchpad>/previa.png"`. Na prévia, azul é o interior dos balões e vermelho é onde a limpeza vai ser escondida (ali volta a página original).
2. Olhe a prévia. Se alguma letra do texto original aparecer em **vermelho** (texto que atravessava a borda, ou texto sobre a arte encostado no balão), passe um retângulo `[x, y, w, h]` cobrindo essas letras em `protect`. Assim a limpeza ali continua.
3. Rode de novo sem `dry` para pintar a máscara na camada "Limpeza".
4. Confira com captura de tela, com zoom 100%, as bordas e pontas dos balões e os arredores.
- Para refazer, apague a máscara (`layer.layerMask.delete` na camada Limpeza) e rode de novo.
- Se o texto original encostava na borda e a limpeza teve que cortar a borda, redesenhe a borda com pincel duro em vez de deixar o branco aberto.

### Balão em degradê ou colorido (cuidado!)
O degradê **precisa ser respeitado**. Não pinte com cor chapada, nem linha a linha (cria faixas). `photocraft_limpar_baloes` já mede e aplica o degradê; à mão:
- Opção A: selecione o balão, amostre a cor do topo e da base, e preencha com um **gradiente** entre elas.
- Opção B: **pincel macio** (dureza baixa, opacidade baixa), amostrando a cor logo ao lado de cada trecho e fundindo as transições. Não levante o pincel no meio da área, ou cria manchas.
- Opção C: **correção de manchas / pincel de recuperação (J)** é bom em área colorida/degradê, mas em excesso cria aberrações e pode "puxar" letras de outro lugar. Use pouco e corrija depois com pincel (B) e carimbo (S).
- Sempre amplie e compare com uma área sem texto: o degradê tem que continuar contínuo.

### Texto fora do balão (em cima da arte)
`photocraft_remover_texto_arte`, ou à mão: laço em volta do texto e Remover / Preenchimento Sensível ao Conteúdo, ou pincel. Depois vá para o redesenho.

## Redesenho (texto sobre arte)

Tapar não basta: o resultado tem que parecer que o texto nunca existiu.
1. Repinte o fundo com o pincel duro, amostrando a cor ao redor.
2. **Redesenhe as linhas** que o texto cortava: continue fios de cabelo, contornos e hachuras com o pincel (preto/branco ou a cor do traço), seguindo a direção do desenho.
3. Retícula/textura: carimbo (S) — Alt + clique numa área com o mesmo padrão, depois pinte por cima. Combine com o pincel.
4. Se a limpeza apagou o **contorno de um balão**, redesenhe a borda e retoque a arte em volta.
5. Afaste o zoom de vez em quando para julgar o conjunto.

Dicas de pintura: pincel duro para quinas e bordas, redondo macio para transições; sombra nunca é preto puro (use a cor base mais escura, um pouco mais saturada); o lado de onde vem a luz tem traço mais fino.

## Diagramação (texto)

- **Fonte**: prefira uma fonte de mangá/HQ com 3 estilos (ex.: Lula Borges, se o usuário tiver; créditos: fonte CC BY de Lula Borges, cite o nome dela nos créditos da publicação). Para escolher ou achar uma parecida, use a skill `font-finder`. Compare com as fontes instaladas; se o letreiro original for muito característico, escolha a mais parecida.
  - **Normal** (`estilo: "normal"`): fala dentro do balão.
  - **Itálico** (`"italico"`): texto fora do balão, gemidos baixos, pensamentos.
  - **Negrito itálico** (`"negrito_italico"`): gritos, berros, gemidos altos.
- **Cor do texto = cor do texto original**, conferida balão a balão (nunca deduza pela personagem).
- Caixa alta, **centralizado**, espaçamento 100%.
- O texto deve **preencher o balão** (fonte maior, linhas espalhadas pela altura), sem encostar nem cruzar a borda. Em balão estreito, quebre com hífen (ex.: "CON-/TINUAR"). `photocraft_encaixar_texto` faz isso sozinho.
- **Contorno** (traço em volta das letras) sempre que o texto ficar fora do balão, em balão colorido ou sobre fundo com textura. Use a cor e a largura medidas do original.
- Reticências sempre "..." (três pontos). Evite colchetes se a fonte não tiver o glifo.

## Tradução (padrão PT-BR)

- **Nunca mude o sentido.** Pequenas adaptações para soar natural são bem-vindas.
- Português falado e natural: "TÁ", "PRA", "A GENTE". Use "CÊ" só para personagens caipiras ou bobos; no resto, "VOCÊ".
- Prefira a frase que um brasileiro diria à tradução literal.
- **Jeito BYFD**: ao traduzir para o usuário, siga também a skill `bruce-way` (vocabulário, voz dos personagens, gemidos, onomatopeias e ortografia do jeito dele). O glossário e a memória da obra valem por cima dela.
- **Tom**: siga o que o usuário pedir (ex.: mais formal, mais engraçado, mais ousado). Se não disser, mantenha o tom do original.
- Mantenha nomes próprios e termos da obra; encantamentos/palavras inventadas ficam como estão.
- **Consistência**: siga o glossário e a memória da obra (`photocraft_glossario`). Um nome ou golpe traduzido de um jeito fica assim em todos os capítulos.
- **Contexto**: leia o capítulo inteiro antes; use o resumo dos capítulos anteriores da memória.
- Mostre ao usuário a lista de traduções por balão antes de aplicar, quando forem muitas páginas (ou use a revisão em tabela).

## Controle do PhotoCraft sem mouse (servidor MCP deste plugin)

Além das ferramentas acima, há as genéricas:
1. `photocraft_status` para ver se o PhotoCraft está aberto com o canal de controle ligado.
2. `photocraft_commands` para listar os comandos que a versão instalada aceita (a lista muda entre versões).
3. `photocraft_call` para chamar um método do canal (ex.: `ui.inspect`, `ui.set`, `ui.pointer`, `engine.execute`, `app.open`, `layer.list`).
4. `photocraft_screenshot` para conferir o resultado depois de cada balão ou página.

`ui.pointer` usa coordenadas do documento: `{"events":[{"kind":"down","x":..,"y":..,"pressure":1},{"kind":"move",..},{"kind":"up",..}]}`.
Sem o canal de controle, explique ao usuário que você precisaria usar o mouse dele e peça permissão antes.
