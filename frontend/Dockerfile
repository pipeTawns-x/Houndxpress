# Builds the SPA with Node and serves it with nginx, which also forwards /api to Django.
# `herramientas` stops before the build: Vite, Jest and ESLint for the `pantallas` service.
FROM node:22-alpine AS librerias
WORKDIR /app
COPY package.json package-lock.json ./
# No package runs its own code while it installs.
RUN npm ci --ignore-scripts --no-audit --no-fund

FROM librerias AS herramientas
RUN cp package-lock.json node_modules/.package-lock.installed && chown -R node:node /app
COPY --chmod=755 herramientas.sh /usr/local/bin/herramientas
USER node
EXPOSE 5173
ENTRYPOINT ["herramientas"]
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173", "--strictPort"]

FROM librerias AS build
COPY . .
RUN npm run build

FROM nginx:1.29-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
