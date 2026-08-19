FROM nginx:1.25-alpine

RUN apk add --no-cache gettext

COPY nginx.conf /etc/nginx/conf.d/default.conf.template
COPY entrypoint.sh /docker-entrypoint.d/40-envsubst-custom.sh

RUN chmod +x /docker-entrypoint.d/40-envsubst-custom.sh

ENTRYPOINT ["/docker-entrypoint.d/40-envsubst-custom.sh"]
CMD ["nginx", "-g", "daemon off;"]
