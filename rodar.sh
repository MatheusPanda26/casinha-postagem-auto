#!/bin/zsh
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
cd "$HOME/postador-casinha" || exit 1
echo "=== $(date) ===" >> logs/postagem.log
/usr/bin/env python3 proximo.py "$@" >> logs/postagem.log 2>&1
