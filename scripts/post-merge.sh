#!/bin/bash
set -e
yarn install
yarn workspace @workspace/db push
