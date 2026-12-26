#!/usr/bin/env bash
# O agendador do GitHub atrasa horas. Então, uma vez acordado, o robô publica o que está na hora
# e fica esperando o próximo post, se ele for sair nas próximas 5 horas. Sem post por perto, ele encerra.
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
    [ $(( $(date +%s) + ESPERA )) -gt "$FIM" ] && { echo "próximo post só em $((ESPERA/60)) min; encerro"; exit 0; }
    [ "$ESPERA" -eq 0 ] && break
    echo "próximo post em $((ESPERA/60)) min"
    sleep $(( ESPERA < 600 ? ESPERA + 5 : 600 ))
  done
done
