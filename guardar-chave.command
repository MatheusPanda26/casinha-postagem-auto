#!/bin/zsh
# Guarda no Keychain do Mac a chave que esta copiada. Nao mostra nem envia a chave.
SERVICO="${SERVICO:-postador-casinha-instagram}"
CONTA="casinhanoesquema"
T="$(pbpaste | tr -d '[:space:]')"
if [[ ${#T} -lt 60 || ! "$T" =~ '^[A-Za-z0-9_.|-]+$' ]]; then
  echo "O que esta copiado nao parece ser a chave. Copie de novo e abra este arquivo outra vez."
  exit 1
fi
print -r -- "add-generic-password -U -a $CONTA -s $SERVICO -w $T" | security -i >/dev/null 2>&1
if [[ "$(security find-generic-password -a $CONTA -s $SERVICO -w 2>/dev/null)" == "$T" ]]; then
  printf '' | pbcopy
  echo "PRONTO: chave guardada (${#T} caracteres). A area de transferencia foi limpa."
else
  echo "NAO GUARDOU. Nao feche a pagina da Meta e avise o Claude."
  exit 1
fi
