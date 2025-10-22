FROM node:lts-alpine AS build-stage
WORKDIR /app

COPY package*.json ./
RUN npm install

# Copying .env too, I know it's not the best approach, but to keep things simple for this demo
COPY . .
RUN npm run build

FROM nginx:stable-alpine AS production-stage
COPY --from=build-stage /app/dist /usr/share/nginx/html

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
