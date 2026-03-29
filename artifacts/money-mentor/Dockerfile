FROM node:24-alpine

WORKDIR /app
RUN corepack enable

COPY package.json tsconfig.base.json tsconfig.json .yarnrc.yml ./
COPY artifacts ./artifacts
COPY lib ./lib
COPY scripts ./scripts

RUN yarn install

ARG PORT=5173
ARG BASE_PATH=/
ARG VITE_API_BASE_URL=http://localhost:3001

ENV PORT=${PORT}
ENV BASE_PATH=${BASE_PATH}
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

RUN yarn workspace @workspace/money-mentor build

EXPOSE 5173
CMD ["yarn", "workspace", "@workspace/money-mentor", "serve"]
