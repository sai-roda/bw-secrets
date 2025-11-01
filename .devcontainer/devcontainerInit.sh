#!/bin/bash

sudo apt-get update && sudo apt-get install gnupg2 -y

cd /workspaces/bw-secrets

python3 -m venv .env
