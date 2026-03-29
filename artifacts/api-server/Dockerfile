FROM node:24-alpine

WORKDIR /app

RUN corepack enable

COPY package.json tsconfig.base.json tsconfig.json .yarnrc.yml ./
COPY artifacts ./artifacts
COPY lib ./lib
COPY scripts ./scripts

RUN yarn install
RUN yarn workspace @workspace/api-server build

ENV PORT=3001
EXPOSE 3001

CMD ["yarn", "workspace", "@workspace/api-server", "start"]
