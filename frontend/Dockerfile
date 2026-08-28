# Frontend Dockerfile - two stages:
#   1. "build" - installs npm packages and runs `vite build`, producing
#      a folder of static HTML/CSS/JS (dist/).
#   2. final stage - just copies that static output into a tiny nginx
#      image to serve it. We don't need Node.js at all once the build
#      is done, so keeping it out of the final image keeps it small.

FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
# Custom nginx config so React Router's client-side routes (e.g.
# /leads/5) work on a real page refresh, not just in-app navigation -
# without this, nginx would 404 on any URL that isn't a real file.
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
