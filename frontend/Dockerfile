FROM node:22-slim
WORKDIR /web
COPY package*.json ./
RUN npm ci
COPY index.html tsconfig.json vite.config.ts ./
COPY src src
RUN npm run build
CMD ["npm","run","dev","--","--host","0.0.0.0"]
