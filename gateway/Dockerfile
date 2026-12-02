FROM nginx:1.28-alpine
RUN apk add --no-cache openssl
COPY default.conf.template /etc/nginx/templates/default.conf.template
COPY --chmod=755 10-certificado.sh /docker-entrypoint.d/10-certificado.sh
