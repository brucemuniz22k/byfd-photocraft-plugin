---
name: name-adaptation
description: "Name Adaptation: sugere, de forma OPCIONAL, opções para adaptar os nomes dos personagens de um mangá/HQ para a língua da tradução (manter, transliterar, traduzir o sentido ou trocar por um nome local). Use quando começar a traduzir uma obra nova ou aparecer um personagem novo que ainda não está no glossário, ou quando o usuário pedir para adaptar/abrasileirar nomes. Só sugere: nada muda sem o usuário escolher."
---

# Name Adaptation

Ajuda a decidir **como cada nome de personagem fica na tradução**. É sempre **opcional**: o Claude traz as opções, o usuário escolhe, e a escolha vai para o glossário da obra. Sem resposta dele, o nome fica como no original.

Funciona para qualquer língua de destino (PT-BR, espanhol, inglês...). Os exemplos abaixo são em PT-BR.

## Quando oferecer

- **Obra nova**: depois de ler as primeiras páginas, quando os nomes principais já apareceram.
- **Personagem novo** que não está no glossário (`photocraft_glossario`).
- **Quando o usuário pedir** ("abrasileira os nomes", "adapta os nomes", "Name Adaptation").

Não ofereça de novo para quem já está no glossário: ali a decisão já foi tomada. Ofereça **uma vez por lote de nomes**, não a cada balão.

## As quatro opções

Para cada nome, monte as opções que fazem sentido (nem sempre as quatro):

1. **Manter o original**, com a grafia oficial ou a romanização mais usada: "Takeshi".
2. **Ajustar a grafia** para a pronúncia da língua de destino, quando a original confunde o leitor: "Ryuu" → "Ryu", "Shou" → "Shô"/"Sho".
3. **Traduzir o sentido**, quando o nome é apelido, trocadilho ou descreve o personagem: "Gorilla Santa" → "Papai Noel Gorila", "Big Bear" → "Ursão".
4. **Trocar por um nome local** com a mesma vibe (idade, classe, personalidade, som parecido): um salaryman japonês comum → "Igor Alves" (foi o que o Bruce fez em *Tribal*).

## Como decidir o que sugerir

- **Figurante ou personagem comum** (vendedor, colega, vizinho): bom candidato a nome local, porque deixa a história mais próxima do leitor.
- **Nome com significado ou piada**: traduza o sentido para a piada não se perder.
- **Personagem de cultura forte** (tribo, fantasia, outro país, época): mantenha ou só ajuste a grafia, porque o nome faz parte do mundo da história.
- **Obra famosa ou com tradução oficial**: mantenha o nome que os fãs já conhecem e avise que existe a versão oficial.
- **Sobrenome + honorífico** (-san, -kun, -senpai): diga como vai ficar junto (ex.: "Tanaka-san" → "Seu Tanaka" / "Tanaka" / "Sr. Tanaka") e siga o padrão da obra.
- **Nome local**: escolha nomes comuns e críveis para a idade e o jeito do personagem, sem nome de pessoa famosa. Prefira o mesmo começo de som ou o mesmo número de sílabas, para caber no balão.
- **Lugares, marcas e empresas inventadas** entram na mesma lógica: nome com graça vira trocadilho na língua de destino.

## Como mostrar ao usuário

Uma tabela curta, com a recomendação marcada e o porquê em poucas palavras:

| Original | Manter | Ajustar | Sentido | Nome local | Recomendo |
|---|---|---|---|---|---|
| Hiroshi (salaryman) | Hiroshi | — | — | Igor, Rodrigo | **Igor**: figurante comum, fica mais próximo |
| Gorilla Santa | — | — | Papai Noel Gorila | — | **Papai Noel Gorila**: é apelido |
| Kai (guerreiro da tribo) | Kai | — | — | Caio | **Kai**: o nome faz parte da tribo |

Depois pergunte qual vale para cada um, ou se ele quer manter todos como estão. Aceite "deixa todos originais" sem insistir.

## Depois que ele escolher

1. Salve cada nome escolhido no glossário com `photocraft_glossario_salvar`, com uma `nota` dizendo o tipo de escolha (ex.: "nome local, era Hiroshi").
2. Use o nome escolhido **igual em todas as páginas e capítulos**.
3. Se ele mudar de ideia no meio da obra, troque nas traduções com `photocraft_revisao` (`acao: "substituir"`) e atualize o glossário (com `substituir: true`, só com o OK dele).
4. Sobrenome e nome andam juntos: se o nome virou local, o sobrenome também vira (ex.: "Igor Alves").
