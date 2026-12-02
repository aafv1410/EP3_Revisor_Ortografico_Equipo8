#!/bin/sh
set -eu
umask 077
mkdir -p /etc/nginx/certs /confianza
if [ ! -s /etc/nginx/certs/servidor.crt ]; then
  openssl req -x509 -nodes -newkey rsa:2048 -days 365 -subj "/CN=localhost" \
    -addext "subjectAltName=DNS:localhost,DNS:gateway,IP:127.0.0.1" \
    -keyout /etc/nginx/certs/servidor.key -out /etc/nginx/certs/servidor.crt
fi
cp /etc/nginx/certs/servidor.crt /confianza/servidor.crt
chmod 644 /confianza/servidor.crt
