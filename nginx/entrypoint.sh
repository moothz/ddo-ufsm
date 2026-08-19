#!/bin/sh
set -e

export HOST="${HOST:-localhost}"
export PORT="${PORT:-80}"

# Substitui as variáveis HOST e PORT no template nginx
envsubst '${HOST} ${PORT}' < /etc/nginx/conf.d/default.conf.template > /etc/nginx/conf.d/default.conf

exec "$@"
