---
name: font-finder
description: "Font Finder: examina a letra dos balões e das capas de um mangá/HQ e sugere a fonte. Para o texto, oferece a Lula Borges como base ou fontes gratuitas parecidas que o Claude localizar. Para a capa, analisa as fontes instaladas e o estilo da capa original e monta o título com a mais parecida, ou sugere fontes novas. Use no começo de uma obra nova, antes de diagramar uma capa, ou quando o usuário perguntar \"que fonte é essa?\" ou pedir uma fonte parecida."
---

# Font Finder

Descobre **qual letra combina com a obra** e deixa o usuário escolher. Tudo é **sugestão**: nada é baixado nem instalado sem ele aceitar.

Ferramenta principal: `photocraft_fontes`. Ela lista as fontes instaladas por categoria (`hq`, `titulo`, `manuscrita`, `serifa`, `sem_serifa`, `outra`), diz se a Lula Borges está instalada e, com `amostra`, gera uma folha com a mesma frase escrita em cada fonte para comparar.

## 1. Examinar a letra original

1. Olhe a página ou a capa (captura) e recorte o texto original com zoom.
2. Descreva a letra em poucas palavras, porque é isso que guia a escolha:
   - **Forma:** mão livre de HQ, de título (grossa/condensada), cursiva/manuscrita, serifa, sem serifa.
   - **Peso e largura:** fina, normal, grossa; condensada ou larga.
   - **Detalhes:** caixa alta só, inclinada, cantos arredondados, pincel, textura, 3D.
   - **Efeitos:** contorno (cor e largura), sombra, degradê, brilho. Isso é feito com estilo de camada, não precisa estar na fonte.
3. Com o texto já em português, gere a folha de amostras com as candidatas e compare com o original lado a lado:
   `photocraft_fontes` com `categoria` (ex.: `titulo`), `texto` (o título real em português) e `amostra` (um .png no scratchpad).

## 2. Texto dos balões

- Ofereça a **Lula Borges** como base: foi feita para balão de quadrinho, tem acentos, ç, ñ e as versões normal, itálico, negrito e negrito itálico.
  - Se `photocraft_fontes` disser que ela **não está instalada**, mostre onde baixar (link nos créditos abaixo) e deixe o usuário instalar.
- Se a letra original for muito diferente (muito larga, muito redonda, de pincel...), mostre também **2 ou 3 opções parecidas**:
  1. primeiro as que **já estão instaladas** (folha de amostras);
  2. depois, se ele quiser, **fontes gratuitas** que você localizar (ver "Baixar fontes novas").
- Confira se a fonte tem **acentos do português** (Á É Í Ó Ú Â Ê Ô Ã Õ Ç) antes de recomendar: ponha essas letras na frase da amostra.
- A escolha vale para a obra inteira: anote na memória da obra (`photocraft_glossario_salvar`, campo `memoria`), ex.: "Balões: Lula Borges; gritos em negrito itálico".

## 3. Capa

1. Liste as candidatas instaladas das categorias que batem com o título original (`titulo`, `hq`, `manuscrita`...).
2. Gere a amostra com o **título em português** e escolha a mais parecida. Diga ao usuário qual escolheu e por quê (ex.: "Komika Title: mesma letra grossa e condensada do original").
3. Monte o título com o mesmo **estilo** do original: cor, contorno, sombra, inclinação e posição, medidos na capa (`photocraft_amostrar_cores` serve para as cores).
4. Se nenhuma instalada chegar perto, **sugira fontes novas** gratuitas e, enquanto ele não decide, monte com a mais próxima instalada para ele ver.
5. Subtítulo e créditos podem usar uma segunda fonte que combine (ex.: título de HQ + cursiva no subtítulo), no máximo duas famílias na capa.

## 4. Baixar fontes novas (só com o OK do usuário)

1. **Procure** fontes parecidas em fontes confiáveis: Google Fonts (licença OFL, livre até para uso comercial), Blambot (fontes de quadrinhos; muitas grátis para uso independente, conferir a licença de cada uma), o blog do Lula Borges e repositórios de fontes com licença declarada.
2. **Mostre as opções** com: nome, site, licença (e se permite uso comercial) e por que parece com a original. Recomende uma.
3. **Peça permissão antes de baixar**, dizendo o nome do arquivo, o site e o tamanho.
4. Baixe numa pasta própria (ex.: `Downloads\Fontes\<nome>`), confira que é mesmo um .ttf/.otf/.zip de fonte, e **deixe o usuário instalar** (duplo clique → Instalar). Depois rode `photocraft_fontes` de novo para confirmar que ela apareceu.
5. Nunca use fonte só para uso pessoal num trabalho que vai ser publicado sem avisar o usuário da licença.

## 5. Créditos de fonte

Fonte com licença CC BY (como a Lula Borges) pede o **nome da fonte na publicação**. Lembre o usuário de pôr nos créditos do capítulo, ex.: "Fonte utilizada nos balões: Lula Borges, por Lula Borges (CC BY)".

### Lula Borges

Fonte de balão de quadrinho criada por **Lula Borges** a partir da própria letra, liberada de graça em licença Creative Commons **CC BY**: pode usar à vontade, citando o nome da fonte.
- Página: https://lulaborges.blogspot.com/2009/07/fonte-lula-borges-versao-25.html
- Versão 3.0 (2026) no Zenodo: https://doi.org/10.5281/zenodo.18315501
