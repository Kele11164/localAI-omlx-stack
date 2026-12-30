#!/bin/bash
# Push the committed workspace snapshot to a private GitHub repo.
# First run needs GitHub authentication; gh stores it in the macOS keychain afterwards.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
GH="$ROOT/.tools/gh_2.108.0_macOS_arm64/bin/gh"
REPO_NAME="${1:-localAI-omlx-stack}"
cd "$ROOT"
if ! "$GH" auth status >/dev/null 2>&1; then
  echo "GitHub 尚未登录。请在终端完成一次登录（浏览器打开 https://github.com/login/device 输入显示的验证码）："
  "$GH" auth login --hostname github.com --git-protocol https --web --skip-ssh-key
fi
if ! git remote get-url origin >/dev/null 2>&1; then
  "$GH" repo create "$REPO_NAME" --private --source="$ROOT" --remote=origin --push
else
  git push -u origin main
fi
echo "Pushed to: $("$GH" repo view "$REPO_NAME" --json url -q .url)"
