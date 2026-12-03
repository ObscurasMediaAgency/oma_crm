# Production-Image: Angular-Build + Nginx (Build-Kontext: Repo-Root, siehe docker-compose.prod.yml)
FROM node:22-alpine AS build
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npx ng build --configuration production

FROM nginx:stable-alpine
ENV NGINX_ENVSUBST_FILTER=^AWS_STORAGE_BUCKET_NAME$
RUN rm /etc/nginx/conf.d/default.conf
COPY nginx/prod.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist/frontend/browser /usr/share/nginx/html
