#!/bin/sh
# Publish dist/ to the gh-pages branch of this repo's GitHub remote (origin).
# Only the built site goes up (reduced photos); the original photos never leave the Mac.
#   ./deploy.sh
set -e
cd "$(dirname "$0")"
REMOTE="$(git remote get-url origin)"
python3 build.py
cd dist
touch .nojekyll
rm -rf .git
git init -q
git checkout -q -b gh-pages
git add -A
git commit -q -m "Deploy $(date '+%Y-%m-%d %H:%M')"
git push -q -f "$REMOTE" gh-pages
rm -rf .git
echo "Publicado en la rama gh-pages de $REMOTE"
