FROM node:18-alpine AS builder
WORKDIR /app
COPY . .
RUN npm ci
RUN node --max-old-space-size=8192 ./node_modules/.bin/tsc && \
    node --max-old-space-size=8192 ./node_modules/.bin/vite build

FROM node:18-alpine
WORKDIR /app
COPY --from=builder /app/dist ./dist
COPY package.json ./
RUN npm install express compression
COPY server.js ./
ENV PORT=8080
EXPOSE 8080
CMD ["node", "server.js"]