# BYFD Photocraft - Edit and Translate

**Português** | [English](README.en.md)

Plugin do Claude para **limpar, redesenhar e traduzir mangá/HQ** no PhotoCraft, com o Claude controlando o programa pelo canal de controle local — sem usar o seu mouse.

## Antes e depois

| Antes | Depois |
|---|---|
| ![Página original, em inglês](exemplos/antes.png) | ![Mesma página limpa e traduzida para PT-BR pelo plugin](exemplos/depois.png) |

Limpeza numa camada "Limpeza", máscara que confina o branco aos balões e texto em camadas editáveis (fonte sugerida: Lula Borges; qualquer outra serve).

## O que vem dentro

- **Skill `limpar-e-traduzir-manga`**:
  - limpeza de balão liso e em degradê, e de texto sobre a arte;
  - redesenho da arte embaixo do texto;
  - fonte, estilo, cor e contorno do texto;
  - regras de tradução para PT-BR, com glossário e memória da obra;
  - modo "só limpar" e revisão em tabela.
- **Skill `bruce-way`**: o jeito BYFD de traduzir bara/yaoi em PT-BR (vocabulário safado, voz de cada personagem, gemidos e ♥, onomatopeias aportuguesadas, ortografia limpa).
- **Skill `name-adaptation`** (opcional): sugere opções para adaptar os nomes dos personagens à língua da tradução (manter, ajustar a grafia, traduzir o sentido ou trocar por um nome local). Nada muda sem você escolher.
- **Skill `font-finder`**: examina a letra dos balões e da capa e sugere a fonte: a Lula Borges como base para o texto, fontes gratuitas parecidas (baixadas só com o seu OK) ou, na capa, a fonte instalada mais parecida com o título original.
- **Servidor MCP `byfd-photocraft`**, com estas ferramentas:
  - `photocraft_verificar`: confere o Python, os comandos da sua versão do PhotoCraft e se a fonte está instalada;
  - `photocraft_analisar_qualidade`: analisa as páginas antes de limpar (resolução, compressão e blocos de JPEG, cinza ou colorida) e, se estiverem ruins, o Claude **sugere** melhorar;
  - `photocraft_melhorar_paginas`: melhora as páginas com o **MangaJaNai** (2x, opcional, só se você aceitar). Grava cópias numa pasta nova; o original nunca é sobrescrito;
  - `photocraft_fontes`: lista as fontes instaladas por categoria e gera uma folha de amostras para comparar com a letra original;
  - `photocraft_abrir_capitulo`: abre um capítulo a partir de **.cbz, .zip, .pdf** ou de uma pasta, com as páginas em ordem;
  - `photocraft_glossario` e `photocraft_glossario_salvar`: **glossário** (`glossario.tsv`) e **memória** (`memoria.md`) da obra, para os nomes e o jeito de falar dos personagens ficarem iguais em todos os capítulos. Só os termos que aparecem na página são usados;
  - `photocraft_amostrar_cores`: mede na página original a cor do fundo do balão (liso ou degradê), a cor do texto, o **contorno** e o tamanho das letras;
  - `photocraft_limpar_baloes`: **limpa os balões de uma vez**, preenchendo o interior de cada um com a cor ou o **degradê** medido, pelo contorno exato do balão. O branco não passa da borda;
  - `photocraft_remover_texto_arte`: apaga texto que está **sobre a arte** com a ferramenta Remover do PhotoCraft (ou o Preenchimento Sensível ao Conteúdo), só em volta das letras e do contorno delas;
  - `photocraft_encaixar_texto`: cria o texto traduzido já **encaixado no formato do balão**: o maior tamanho que cabe, linhas mais largas no meio do balão oval, hífen só quando precisa, centralizado, com cor e contorno;
  - `photocraft_revisao`: **revisão em tabela** (.tsv, abre no Excel): exporta as traduções, troca um termo em tudo e aplica as correções nas camadas de texto;
  - `photocraft_confinar_limpeza`: põe uma máscara na camada "Limpeza" para esconder qualquer branco que tenha passado da borda dos balões (para limpeza feita com retângulos);
  - `photocraft_status`, `photocraft_commands`, `photocraft_call` e `photocraft_screenshot`: acesso direto ao canal de controle e capturas de tela.

  Ele **nunca salva nem exporta** o seu arquivo: quem salva é você. Para liberar, defina `PHOTOCRAFT_ALLOW_SAVE=1`.

## Requisitos

- Windows e PhotoCraft (Aero) 0.7 ou mais novo.
- Python 3.8 ou mais novo.
  - O servidor em si só usa a biblioteca padrão.
  - A ferramenta `photocraft_confinar_limpeza` precisa também de **numpy, scipy e Pillow**:
    ```powershell
    python -m pip install numpy scipy pillow
    ```
- Opcional, para abrir capítulos em PDF: `python -m pip install pypdfium2`.
- Opcional: a fonte **Lula Borges**, instalada à parte (veja os créditos abaixo). Não é obrigatória: sem ela o plugin usa outra fonte de HQ ou do sistema, ou a que você pedir.
- Opcional, para melhorar páginas em baixa qualidade: o [MangaJaNai](https://github.com/the-database/MangaJaNaiConverterGui) com os modelos instalados e uma placa de vídeo. O plugin acha o `mangajanai_upscale.exe` sozinho; se não achar, defina `MANGAJANAI_EXE` com o caminho dele.

### Qual Python o plugin usa

Ele procura nesta ordem:
1. a variável de ambiente `PHOTOCRAFT_PYTHON`;
2. o caminho gravado em `%LOCALAPPDATA%\PhotoCraftControl\python.txt`, que o instalador cria quando você passa `-PythonPath`;
3. `py -3`;
4. `python`.

Use um Python que tenha numpy, scipy e Pillow instalados.

## Instalação

1. No Claude, abra **Plugins → Adicionar** e adicione este marketplace com o endereço deste repositório no GitHub.
2. Instale o plugin **byfd-photocraft-edit-and-translate**.
3. Baixe este repositório (**Code → Download ZIP**) e extraia em qualquer pasta.
4. Crie o atalho que abre o PhotoCraft com o canal de controle. No PowerShell, dentro da pasta extraída:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\plugins\byfd-photocraft-edit-and-translate\setup\instalar-atalho-windows.ps1 -ExePath "C:\caminho\do\PhotoCraft.exe" -PythonPath "C:\caminho\do\python.exe"
   ```
   Opções do instalador:
   - `-PythonPath`: o Python com numpy, scipy e Pillow (recomendado);
   - `-ReadRoot`: a pasta de onde o Claude pode abrir imagens (padrão: `Downloads`);
   - `-Port`: a porta do canal (padrão `7878`).
5. Abra o PhotoCraft sempre por esse atalho, **PhotoCraft (Claude)**. Se quiser, fixe-o na barra de tarefas.
6. Reinicie o app do Claude para ele carregar o plugin.

## Como usar

Abra o PhotoCraft pelo atalho e peça ao Claude, por exemplo:

> Abre o capítulo C:\...\MinhaObra\cap-05.cbz, limpa e traduz para PT-BR. A pasta da obra é C:\...\MinhaObra.

> Só limpa as páginas abertas, que eu mesmo letreio.

> Me passa as traduções numa tabela pra eu revisar antes.

O Claude lê o glossário e a memória da obra e o capítulo inteiro antes de traduzir. Limpa cada página numa camada "Limpeza" (a camada original fica intacta), apaga o texto sobre a arte e cria o texto traduzido em camadas de texto editáveis, já encaixadas nos balões. No fim do capítulo, salva os termos novos no glossário e um resumo na memória. Quem salva o arquivo é você.

Na primeira vez, peça: "verifica se o plugin está pronto". Ele confere o Python, a versão do PhotoCraft e a fonte.

## Encontrou um erro ou tem uma ideia?

Este projeto é aberto a contribuições. Para participar:
- **Erro**: abra uma [issue de erro](../../issues/new?template=erro.md). Diga o que você pediu ao Claude, o que aconteceu e o que esperava, e anexe uma captura de tela. Informe também as versões do PhotoCraft e do plugin. Não envie arquivos de token nem dados pessoais.
- **Ideia ou melhoria**: abra uma [issue de ideia](../../issues/new?template=ideia.md). Pode ser uma ferramenta nova, um ajuste na skill ou uma regra de tradução.
- **Código**: pull requests são bem-vindos. Descreva o que mudou e como você testou.

## Créditos

- **Fonte Lula Borges**, criada por **Lula Borges** a partir da própria letra para balões de quadrinhos e liberada de graça ao público na licença Creative Commons **CC BY**. É a fonte que o plugin sugere para o texto. Obrigado, Lula, por compartilhar ela com todo mundo que faz quadrinhos! 💛
  - Página e download: https://lulaborges.blogspot.com/2009/07/fonte-lula-borges-versao-25.html
  - Versão 3.0 no Zenodo: https://doi.org/10.5281/zenodo.18315501
  - A licença pede o nome da fonte na publicação, ex.: "Fonte utilizada nos balões: Lula Borges".
- **MangaJaNai**, de the-database, usado (se instalado) para melhorar páginas: https://github.com/the-database/MangaJaNaiConverterGui

## Segurança

- O canal escuta só em `127.0.0.1`.
- O token fica em `%LOCALAPPDATA%\PhotoCraftControl`, numa pasta que só o seu usuário acessa.
- Antes de enviar o token, o servidor confere que quem escuta na porta é mesmo o PhotoCraft.
