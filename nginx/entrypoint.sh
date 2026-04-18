#!/bin/sh
set -e

CERT_PATH="/etc/letsencrypt/live/plchldr.de/fullchain.pem"
KEY_PATH="/etc/letsencrypt/live/plchldr.de/privkey.pem"

if [ -f "$CERT_PATH" ] && [ -f "$KEY_PATH" ]; then
    echo "[entrypoint] SSL-Zertifikate gefunden → HTTPS aktiviert"

    # SSL-Config aktivieren
    cp /etc/nginx/ssl.conf.template /etc/nginx/conf.d/ssl.conf

    # HTTP → HTTPS Redirect (Location-Block in default.conf ersetzen)
    sed -i 's|try_files $uri $uri/ /index.html;|return 301 https://$host$request_uri;|' \
        /etc/nginx/conf.d/default.conf
else
    echo "[entrypoint] Keine SSL-Zertifikate → nur HTTP (Entwicklung)"
fi

# Original nginx entrypoint aufrufen
exec /docker-entrypoint.sh "$@"
