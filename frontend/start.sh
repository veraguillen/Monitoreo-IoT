#!/bin/sh
# Reemplazar el puerto en la configuración de nginx
sed -i "s/\$PORT/$PORT/g" /etc/nginx/conf.d/default.conf
# Iniciar nginx
nginx -g 'daemon off;'