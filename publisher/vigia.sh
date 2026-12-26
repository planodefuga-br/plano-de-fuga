#!/usr/bin/env bash
# O agendador do GitHub atrasa horas. Então, uma vez acordado, o robô publica o que está na hora
# e fica esperando o próximo post. A cada 5h ele passa o turno pra uma execução nova. Sem post nas próximas 36h, encerra.
set -u
git config user.name "plano-de-fuga-bot"
git config user.email "bot@users.noreply.github.com"
FIM=$(( $(date +%s) + 5*3600 ))
salvar() {
  for f in publisher/state.json publisher/teste.json; do [ -f "$f" ] && git add "$f"; done
  git diff --cached --quiet && return 0
  git commit -qm "estado de publicação"
  for i in 1 2 3 4 5; do git pull --rebase -q && git push -q && return 0; sleep 5; done
  return 1
}
while true; do
  python publisher/publish.py; rc=$?
  # Sem estado gravado, continuar poderia repetir post: encerra com erro.
  salvar || exit 1
  [ "$rc" -ne 0 ] && exit "$rc"
  [ "${DRY_RUN:-0}" = "1" ] && exit 0
  while true; do
    git pull --rebase -q || true
    ESPERA=$(python publisher/proximo.py)
    [ "$ESPERA" -lt 0 ] && { echo "nenhum post na fila"; exit 0; }
    if [ "$(date +%s)" -ge "$FIM" ]; then
      # Fim do turno. Ainda tem post nas próximas 36h: liga o próximo turno, sem depender do agendador nem de ninguém.
      if [ "$ESPERA" -lt 129600 ]; then
        curl -fsS -X POST -H "Authorization: Bearer $GH_TOKEN" -H "Accept: application/vnd.github+json" \
          "https://api.github.com/repos/$GITHUB_REPOSITORY/actions/workflows/publicar.yml/dispatches" -d '{"ref":"main"}' && echo "próximo turno ligado"
      fi
      exit 0
    fi
    [ "$ESPERA" -ge 129600 ] && { echo "próximo post só daqui a mais de 36h; encerro"; exit 0; }
    [ "$ESPERA" -eq 0 ] && break
    echo "próximo post em $((ESPERA/60)) min"
    sleep $(( ESPERA < 600 ? ESPERA + 5 : 600 ))
  done
done
