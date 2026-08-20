# Build stage
FROM node:20-alpine AS frontend-builder

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .
RUN npm run build

# Salva uma cópia isolada do build para sincronizar com volumes montados em tempo de execução
RUN cp -r /app/dist/spa /app/dist-built

CMD ["sh", "-c", "rm -rf /app/dist/spa/* && cp -r /app/dist-built/* /app/dist/spa/ && echo 'Frontend build sincronizado no volume com sucesso.'"]

# Production stage (serving static files with Nginx)
FROM nginx:1.25-alpine AS production

COPY --from=frontend-builder /app/dist-built /usr/share/nginx/html
EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]

