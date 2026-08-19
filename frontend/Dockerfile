# Build stage
FROM node:20-alpine AS frontend-builder

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .
RUN npm run build

# Production stage (serving static files with Nginx)
FROM nginx:1.25-alpine AS production

COPY --from=frontend-builder /app/dist/spa /usr/share/nginx/html
EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
