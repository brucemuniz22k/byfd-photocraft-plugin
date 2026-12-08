---
name: limpar-e-traduzir-manga
description: Limpar e traduzir mangá/HQ no PhotoCraft (ou outro editor de imagem). Use quando o usuário pedir para limpar balões, apagar texto, redesenhar a arte embaixo do texto, traduzir, diagramar ou "typesetar" páginas de mangá, manhwa ou quadrinhos. Cobre limpeza de balão liso e em degradê, redesenho de arte, escolha de fonte/estilo/cor, contorno e regras de tradução para PT-BR.
---

# Limpar e traduzir mangá/HQ

Fluxo em três etapas: **limpeza → redesenho → diagramação (texto)**. Faça uma página de cada vez e confira o resultado com uma captura de tela antes de seguir.

## Regras de ouro

- **Nunca salve** o arquivo (nada de Ctrl+S / Salvar como) a não ser que o usuário peça. Quem salva é o usuário.
- **Não abra o editor do zero** se ele já estiver aberto; use o que está aberto.
- **Nunca trabalhe na camada original.** Duplique a camada da imagem e limpe na cópia, ou crie camadas novas acima.
- **Não mexa em onomatopeias (SFX)** a menos que o usuário peça; só diálogo, narração e pensamentos.
- Antes de pintar em cada página, **confira a cor real do balão com o conta-gotas** (Alt + clique com o pincel). Muitos balões não são 100% brancos.
- **A limpeza nunca pode sair do balão.** Nenhum branco pode cobrir a borda do balão, as pontas, ou a arte em volta. Retângulo de preenchimento é sempre maior que o balão nas laterais e cantos (balões são ovais, estreitos ou têm pontas), então **depois de limpar, todo balão limpo com retângulo precisa ser confinado** (veja "Confinar a limpeza ao balão" abaixo). Não entregue a página sem isso.

### Confinar a limpeza ao balão (obrigatório no PhotoCraft via MCP)
Limpar com `select.rect` + `edit.fill` deixa "quadrados brancos" passando da borda do balão. Para corrigir, sempre depois de posicionar os textos da página:
1. Rode `photocraft_confinar_limpeza` com `dry: true` e `preview: "<scratchpad>/previa.png"`. Na prévia, azul é o interior dos balões e vermelho é onde a limpeza vai ser escondida (ali volta a página original).
2. Olhe a prévia. Se alguma letra do texto original aparecer em **vermelho** (texto que atravessava a borda, ou texto sobre a arte encostado no balão), passe um retângulo `[x, y, w, h]` cobrindo essas letras em `protect`. Assim a limpeza ali continua.
3. Rode de novo sem `dry` para pintar a máscara na camada "Limpeza".
4. Confira com captura de tela, com zoom 100%, as bordas e pontas dos balões e os arredores. Procure restos de letras do original perto da borda e borda cortada.
- Para refazer, apague a máscara (`layer.layerMask.delete` na camada Limpeza) e rode de novo.
- O texto que você limpou **sobre a arte** (fora de balão) é reconhecido sozinho e não é mexido.
- Se o texto original encostava na borda e a limpeza teve que cortar a borda, redesenhe a borda com pincel duro em vez de deixar o branco aberto.

## 1. Limpeza

### Balão liso (cor única)
1. Varinha mágica (W) dentro do balão, tolerância ~5–10. Shift + clique para somar vários balões.
2. Balão aberto ou que "vaza" para a arte: selecione com o laço (L) em vez da varinha.
3. Expanda a seleção 1–2 px e preencha com a cor amostrada do balão. O texto some e a borda continua suave (sem serrilhado).
   - Pelo MCP (só há seleção retangular): use retângulos por linha de texto, justos às letras, e depois **confine a limpeza ao balão** (seção acima). Nunca um retângulo único cobrindo o balão inteiro.
4. Sobras (pontuação como "!" e "?" costuma sobrar) → pincel duro, 100%, cor amostrada.

### Balão em degradê ou colorido (cuidado!)
O degradê **precisa ser respeitado**. Não pinte com cor chapada, nem linha a linha (cria faixas).
- Opção A: selecione o balão, amostre a cor do topo e da base, e preencha com um **gradiente** entre elas.
- Opção B: **pincel macio** (dureza baixa, opacidade baixa), amostrando a cor logo ao lado de cada trecho e fundindo as transições. Não levante o pincel no meio da área, ou cria manchas.
- Opção C: **correção de manchas / pincel de recuperação (J)** é bom em área colorida/degradê, mas em excesso cria aberrações e pode "puxar" letras de outro lugar. Use pouco e corrija depois com pincel (B) e carimbo (S).
- Sempre amplie e compare com uma área sem texto: o degradê tem que continuar contínuo.

### Texto fora do balão (em cima da arte)
Laço em volta do texto e preencher, ou pincel. Depois vá para o redesenho.

## 2. Redesenho (texto sobre arte)

Tapar não basta: o resultado tem que parecer que o texto nunca existiu.
1. Repinte o fundo com o pincel duro, amostrando a cor ao redor.
2. **Redesenhe as linhas** que o texto cortava: continue fios de cabelo, contornos e hachuras com o pincel (preto/branco ou a cor do traço), seguindo a direção do desenho.
3. Retícula/textura: carimbo (S) — Alt + clique numa área com o mesmo padrão, depois pinte por cima. Combine com o pincel.
4. Se a limpeza apagou o **contorno de um balão**, redesenhe a borda e retoque a arte em volta.
5. Afaste o zoom de vez em quando para julgar o conjunto.

Dicas de pintura: pincel duro para quinas e bordas, redondo macio para transições; sombra nunca é preto puro (use a cor base mais escura, um pouco mais saturada); o lado de onde vem a luz tem traço mais fino.

## 3. Diagramação (texto)

- **Fonte**: prefira uma fonte de mangá/HQ com 3 estilos (ex.: Lula Borges, se o usuário tiver). Compare com as fontes instaladas; se o letreiro original for muito característico, escolha a mais parecida.
  - **Normal**: fala dentro do balão.
  - **Itálico**: texto fora do balão, gemidos baixos, pensamentos.
  - **Negrito itálico**: gritos, berros, gemidos altos.
- **Cor do texto = cor do texto original**, conferida balão a balão (nunca deduza pela personagem).
- Caixa alta, **centralizado**, espaçamento 100%.
- O texto deve **preencher o balão** (fonte maior, linhas espalhadas pela altura), sem encostar nem cruzar a borda. Em balão estreito, quebre com hífen (ex.: "CON-/TINUAR").
- **Contorno** (traço em volta das letras) sempre que o texto ficar fora do balão, em balão colorido ou sobre fundo com textura.
- Reticências sempre "..." (três pontos). Evite colchetes se a fonte não tiver o glifo.

## Tradução (padrão PT-BR)

- **Nunca mude o sentido.** Pequenas adaptações para soar natural são bem-vindas.
- Português falado e natural: "TÁ", "PRA", "A GENTE". Use "CÊ" só para personagens caipiras ou bobos; no resto, "VOCÊ".
- Prefira a frase que um brasileiro diria à tradução literal.
- **Tom**: siga o que o usuário pedir (ex.: mais formal, mais engraçado, mais ousado). Se não disser, mantenha o tom do original.
- Mantenha nomes próprios e termos da obra; encantamentos/palavras inventadas ficam como estão.
- Mostre ao usuário a lista de traduções por balão antes de aplicar, quando forem muitas páginas.

## Controle do PhotoCraft sem mouse (servidor MCP deste plugin)

Se as ferramentas `photocraft_*` estiverem disponíveis, use-as em vez de controlar o mouse do usuário:
1. `photocraft_status` para ver se o PhotoCraft está aberto com o canal de controle ligado. Se não estiver, peça ao usuário para abrir pelo atalho criado em `setup/` (não abra você mesmo).
2. `photocraft_commands` para listar os comandos que a versão instalada aceita (a lista muda entre versões).
3. `photocraft_call` para chamar um método do canal (ex.: `ui.inspect`, `ui.set`, `ui.pointer`, `engine.execute`, `app.open`, `layer.list`).
4. `photocraft_screenshot` para conferir o resultado depois de cada balão ou página.
5. `photocraft_confinar_limpeza` ao fim de cada página, para que a limpeza não saia dos balões (veja "Confinar a limpeza ao balão").

`ui.pointer` usa coordenadas do documento: `{"events":[{"kind":"down","x":..,"y":..,"pressure":1},{"kind":"move",..},{"kind":"up",..}]}`.
Sem o canal de controle, explique ao usuário que você precisaria usar o mouse dele e peça permissão antes.
