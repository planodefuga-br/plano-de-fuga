# Como pôr um Reel na fila do Plano de Fuga

Guia pra qualquer conversa do Claude que produza vídeo pro perfil.

## Como funciona

1. A fila é o `docs/manifest.json`. Cada post tem horário, legenda e o arquivo do vídeo.
2. Um robô no GitHub Actions lê a fila e publica no horário, sem computador ligado.
3. Você só precisa pôr o vídeo na fila e dar push na `main`. O `publisher/agendar.py` faz isso.

Você não precisa de token do Instagram, de login nem de navegador. Nunca peça o token e nunca publique por fora da fila.

## Passo a passo

1. Clona `planodefuga-br/plano-de-fuga` (ou dá `git pull`, se já tem).
2. Exporta o vídeo em MP4 1080x1920, de 3 a 180 segundos.
3. Escreve a legenda num arquivo de texto.
4. Confere sem enviar:

   `python3 publisher/agendar.py video.mp4 --id y-tema-curto --legenda legenda.txt --falado --testar`

5. Mostra o vídeo e a legenda ao dono da página. Com o ok dele, roda de novo sem `--testar`.

O script escolhe o próximo horário livre, comprime, apaga os metadados (GPS), grava na fila e envia. Pra um horário exato: `--quando "2026-12-29 19:30"` (Brasília).

- Vídeo com fala: `--falado`. A voz fica em 100. Música é opcional e entra baixa.
- Vídeo sem fala: precisa de `--audio ID "Título" "Artista"`.

Se o script recusar, ele diz o motivo. Conserta e roda de novo.

## Regras da fila

- Não mexa nos posts que já estão no `manifest.json`, nem em `state.json`, `publish.py`, `vigia.sh` ou nos workflows. Outra conversa cuida deles.
- Os ids desses vídeos começam com `y-`.
- O repositório é público: nada de nome, contato, endereço, link de outra conta ou arquivo bruto aqui dentro. Isso vale também pra mensagem de commit.

## Conteúdo

- Não citar nem mostrar o nome do dono, outras contas dele, faculdade, empresa ou casa. A legenda também não aponta pro vídeo de origem.
- Um assunto por Reel. A primeira frase já traz o motivo pra ficar, sem "oi, gente" nem introdução.
- Cada trecho tem que fazer sentido pra quem não viu o vídeo longo.
- Texto na tela: fonte neutra (Liberation Sans, Arial ou Helvetica), branca, centralizada, com sombra leve. Escrita correta, com maiúscula e pontuação. Pouco texto.
- Velocidade normal, sem câmera lenta e com poucos cortes.
- Nunca usar travessão.
- Número e dado só com fonte conferida, citada na legenda.
- Legenda de 1 a 4 frases, em português falado, que puxe conversa com uma pergunta específica. Depois, 3 a 5 hashtags, com `#planodefuga`.

## Músicas

| ID | Título | Artista |
|---|---|---|
| 218186538911105 | The Ecstasy of Gold | Ennio Morricone |
| 3886749604877519 | saber de ti | Hey Kid |
| 1402414611942108 | The Good, the Bad and the Ugly | Luca Artioli |
| 2073839156128914 | Atlantis (Sped Up) | Seafret |
| 419419575498186 | Clint Eastwood | Gorillaz |
| 333300583978221 | Interior Student Cafe | Maurice Jarre |
| 1504185981592554 | The End Of The World | SIENNA SPIRO |
| 675991622951253 | Back In Black | AC/DC |
| 408954803191644 | Forever Young | Alphaville |
| 1425589546287095 | Futile Devices (Slowed Instrumental) | Valenca, Tonyrz |
| 779220141805623 | All I Want for Christmas Is You | Mariah Carey |
| 380082935887878 | Doe Eyes | Lennie Niehaus, Clint Eastwood |
