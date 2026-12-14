FROM node:24-alpine AS builder
RUN npm install --global pnpm@12.23.0
WORKDIR /web
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
ARG PUBLIC_API_URL=http://127.0.0.1:8000/graphql
RUN pnpm build
FROM nginx:alpine
COPY --from=builder /web/build /usr/share/nginx/html
