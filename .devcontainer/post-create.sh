#!/usr/bin/env bash
set -e

echo 'Aurion Codespaces bootstrap'

if [ -f package.json ]; then
  npm install || true
fi

if [ -d frontend ] && [ -f frontend/package.json ]; then
  cd frontend
  npm install || true
  cd ..
fi

if [ -f playwright.config.ts ] || [ -d tests/e2e ]; then
  npx playwright install --with-deps || true
fi

echo 'Aurion mobile stack ready.'
