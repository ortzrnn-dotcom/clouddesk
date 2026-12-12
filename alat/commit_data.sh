#!/bin/bash
# Pemakaian: commit_data.sh "<pesan>" <berkas>...
# Commit berkas data kalau berubah, lalu push dengan rebase (aman bila workflow
# lain baru saja push). Menulis berubah=true/false ke $GITHUB_OUTPUT.
set -euo pipefail

msg="$1"; shift
git config user.name "clouddesk-bot"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

git add -- "$@"
if git diff --cached --quiet; then
    echo "tidak ada perubahan data"
    echo "berubah=false" >> "${GITHUB_OUTPUT:-/dev/null}"
    exit 0
fi

git commit -m "$msg"
for i in 1 2 3; do
    if git pull --rebase --quiet origin main && git push --quiet origin HEAD:main; then
        echo "berubah=true" >> "${GITHUB_OUTPUT:-/dev/null}"
        exit 0
    fi
    echo "push gagal (percobaan $i), ulang 5 dtk"
    sleep 5
done
exit 1
