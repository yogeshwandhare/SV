# ---- Build stage ----
FROM node:20-alpine AS build
WORKDIR /app
ARG VITE_PUBLIC_URL
ENV VITE_PUBLIC_URL=$VITE_PUBLIC_URL
COPY package.json ./
RUN npm install
COPY . .
RUN npm run build

# ---- Serve stage: Caddy gives us automatic HTTPS (even for a bare LAN IP,
# via its internal CA) plus a reverse proxy to the backend, all from one
# free, zero-config binary -- no manual certificate wrangling needed. ----
FROM caddy:2-alpine
COPY --from=build /app/dist /srv
COPY Caddyfile /etc/caddy/Caddyfile
