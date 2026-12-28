# Como criar um lote de Reels

Meta: 6 posts por dia, com a fila cheia pelos próximos 7 dias. Nada entra na fila sem o ok do dono.

## Passo a passo

1. `python3 fabrica/lote.py status`. Mostra quantos criar, os fundos menos usados, as músicas e os temas que já saíram. Se faltam menos de 6, para aqui e não manda mensagem.
2. Escolhe os temas e confere os dados na web, na fonte original, no dia.
3. Escreve o lote em `fabrica/rascunhos/AAAA-MM-DD.json` (modelo abaixo).
4. `python3 fabrica/lote.py montar fabrica/rascunhos/AAAA-MM-DD.json`
5. Abre as folhas `fabrica/saida/aprovar-*.jpg` e olha cada quadro: texto legível, sem erro, sem nada cortado. Conserta e monta de novo se precisar.
6. Manda as folhas ao dono e pede o ok. Só isso, em poucas linhas.
7. Depois da resposta dele:
   - "ok": `python3 fabrica/lote.py agendar fabrica/rascunhos/AAAA-MM-DD.json`
   - "tira o 3 e o 7": o mesmo comando com `--tirar 3,7`
   - pediu mudança: muda, monta, mostra só os que mudaram e espera o ok deles.

Sem resposta, nada é agendado. Não insiste.

## Modelo

```json
[
 {"id": "a-tema-curto", "fundo": "fundos/porto-rio.jpg",
  "titulo": "Quantos meses de salário mínimo custa um iPhone 18 Pro?",
  "linhas": [["🇪🇸", "Espanha: 1"], ["🇵🇹", "Portugal: 1,3"], ["🇧🇷", "Brasil: 6,4"]],
  "fim": "O celular é o mesmo. O que muda é quanto vale o teu mês.",
  "legenda": "Pergunta que puxa conversa.\n\nComo a conta foi feita.\n\nFonte: nome da fonte.\n\n#morarfora #planodefuga",
  "musica": "título exato do status",
  "dados": [{"url": "https://...", "diz": "o que a fonte diz, com o ano"}]},
 {"id": "a-frase", "fundo": "clipes/geres-haras.mp4", "titulo": "Ninguém se sente pronto pra ir embora.",
  "fim": "Vai com medo, mas vai com plano.", "legenda": "...", "musica": "..."}
]
```

- Sem bandeira na linha: usa `""` no lugar do emoji.
- Com `linhas`, usa `fundos/`. Frase sozinha usa `clipes/`, e o `fim` aparece depois de 1 segundo.

## O que funciona

- **Lista com número (uns 3 de cada 4).** Uma pergunta, 3 a 5 países ou itens com um dado cada e uma frase seca no fim. É o formato preferido do dono.
- **Lista de palavras ou costumes** que surpreendem quem é do Brasil.
- **Frase sincera sobre paisagem (1 de cada 4).** Morar fora, saudade, medo, viajar sozinho.
- Assuntos: salário, preços, visto, cidadania, estudo, trabalho, rotina, distância, clima, comida, língua. Varia o assunto dentro do lote.
- De vez em quando o Brasil ganha a comparação. Isso dá credibilidade.

## Regras do texto

- Escrita correta, com maiúscula e pontuação. Português falado do Brasil: "pra", "tá", "teu".
- Pouco texto. Título de até 12 palavras e fim de até 12.
- Sem travessão, sem ironia boba, sem frase motivacional vazia.
- Nunca inventar experiência do dono, nem usar "eu" pra contar fato da vida dele.
- Legenda: 1 a 4 frases, começando por uma pergunta específica. Post de informação leva a explicação curta e a fonte com nome. 3 a 5 hashtags.

## Regras dos dados

- Cada número tem fonte aberta e lida no dia, registrada em `dados`. Não achou, troca de tema.
- Todos os países medidos do mesmo jeito, no mesmo ano ou com o ano na legenda. Se as fontes usam métodos diferentes, não compara (linha de pobreza é o exemplo clássico).
- Salário mínimo: valor bruto, com o ano dividido por 12 (13º no Brasil, 14 pagamentos em Portugal e na Espanha).
- Lei e visto: só a regra que já vale. Se é previsão, diz que é previsão.
- Fora: partido e político, acusação contra pessoa ou empresa, tragédia recente.

## Privacidade

O repositório é público. Nada de nome, rosto, contato, cidade onde mora, faculdade, empresa ou outra conta do dono, nem aqui, nem no commit, nem no vídeo.

## Fundos novos

Se o dono mandar foto ou vídeo pra usar de fundo: foto vira JPG 1188x2112 em `fundos/`, vídeo vira MP4 1080x1920 sem som, de 5 a 10 segundos, em `clipes/`. Sem metadados (GPS), sem HDR, sem placa de carro, criança, rosto ou endereço.

## Carrossel e prioridade (28/12/2026, pedido do dono)

- Menos Reel de frase boba. Mais carrossel com informação útil, mais corte dos vídeos falados e mais viagem.
- Carrossel: escreva o JSON e rode `python3 fabrica/carrossel.py lote.json PASTA`. O formato está no topo do arquivo. Sai uma folha `aprovar-*.jpg` por carrossel, já com a legenda. Só entra na fila depois do ok.
- Na fila, carrossel é `"type": "carousel"`, com `"media"` em `docs/<id>/01.jpg` em diante (sem `docs/` no caminho). Ids começam com `k` e número.
- Horários: 20h é do corte de vídeo falado (`y-`). 12h e 18h são de carrossel e viagem. Frase curta fica com 9h, 15h e 22h.
- Cortes falados: do assunto menos polêmico pro mais polêmico. Junte trechos de partes diferentes, com ritmo rápido. Nada de fala contínua e longa.
