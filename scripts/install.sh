#!/usr/bin/env bash
# Install Figure once and use it from both Claude Code and Codex.
#
# Clones (or updates) the repository into one place and links each skill
# into every agent's skills folder. Run it again to update.
#
#   ./scripts/install.sh              install or update
#   ./scripts/install.sh --uninstall  remove the links (the clone stays)
#
# Environment:
#   FIGURE_DIR      where the repository lives   (default ~/.local/share/figure)
#   FIGURE_TARGETS  skills folders to link into  (default "~/.claude/skills ~/.agents/skills")
set -euo pipefail

REPO_URL="https://github.com/kpiljoong/figure.git"
FIGURE_DIR="${FIGURE_DIR:-$HOME/.local/share/figure}"
TARGETS="${FIGURE_TARGETS:-$HOME/.claude/skills $HOME/.agents/skills}"

usage() {
  cat <<'USAGE'
Install Figure once and use it from both Claude Code and Codex.

  install.sh              install or update
  install.sh --uninstall  remove the links (the clone stays)

Environment:
  FIGURE_DIR      where the repository lives   (default ~/.local/share/figure)
  FIGURE_TARGETS  skills folders to link into  (default "~/.claude/skills ~/.agents/skills")
USAGE
}

uninstall() {
  for target in $TARGETS; do
    [ -d "$target" ] || continue
    for link in "$target"/*; do
      if [ -L "$link" ] && [[ "$(readlink "$link")" == "$FIGURE_DIR/skills/"* ]]; then
        rm "$link"
        echo "removed  $link"
      fi
    done
  done
  echo "Links removed. The clone in $FIGURE_DIR was kept; delete it yourself if you like."
}

install() {
  if [ -d "$FIGURE_DIR/.git" ]; then
    echo "updating $FIGURE_DIR"
    git -C "$FIGURE_DIR" fetch --quiet origin
    # Python caches are not edits: drop any that an older version had committed.
    git -C "$FIGURE_DIR" status --porcelain --untracked-files=no | sed 's/^...//' \
      | { grep -E '(__pycache__/|\.pyc$)' || true; } | while read -r f; do git -C "$FIGURE_DIR" checkout -- "$f" 2>/dev/null || true; done
    if ! git -C "$FIGURE_DIR" merge --ff-only --quiet "origin/main" 2>/dev/null; then
      # The history on GitHub was rewritten. Follow it, unless there are local edits.
      if [ -n "$(git -C "$FIGURE_DIR" status --porcelain --untracked-files=no | { grep -vE '(__pycache__/|\.pyc$)' || true; })" ]; then
        echo "error: $FIGURE_DIR has local changes and cannot be updated." >&2
        echo "       Keep them elsewhere, then run: git -C \"$FIGURE_DIR\" reset --hard origin/main" >&2
        exit 1
      fi
      backup="backup-$(date +%Y%m%d-%H%M%S)"
      git -C "$FIGURE_DIR" branch --quiet "$backup"
      echo "history changed upstream; resetting to origin/main (previous state kept as branch $backup)"
      git -C "$FIGURE_DIR" reset --quiet --hard "origin/main"
    fi
  else
    echo "cloning into $FIGURE_DIR"
    mkdir -p "$(dirname "$FIGURE_DIR")"
    git clone --quiet "$REPO_URL" "$FIGURE_DIR"
  fi

  skipped=0
  for target in $TARGETS; do
    mkdir -p "$target"
    # Remove links to skills that no longer exist (renamed or removed upstream).
    for link in "$target"/*; do
      if [ -L "$link" ] && [ ! -e "$link" ] && [[ "$(readlink "$link")" == "$FIGURE_DIR/skills/"* ]]; then
        rm "$link"
        echo "removed  $link (no longer in Figure)"
      fi
    done
    for skill in "$FIGURE_DIR"/skills/*/; do
      skill="${skill%/}"
      name="$(basename "$skill")"
      link="$target/$name"
      if [ -L "$link" ]; then
        ln -sfn "$skill" "$link"
        echo "linked   $link"
      elif [ -e "$link" ]; then
        echo "skipped  $link (a real folder with this name exists; move it and run again)"
        skipped=1
      else
        ln -s "$skill" "$link"
        echo "linked   $link"
      fi
    done
  done

  echo
  echo "Figure is installed for: $TARGETS"
  echo "Update later by running this script again."
  echo "If you also installed the Claude Code plugin, remove it to avoid duplicate skills."
  return "$skipped"
}

case "${1:-}" in
  --uninstall) uninstall ;;
  ""|--install) install ;;
  -h|--help) usage ;;
  *) echo "unknown option: $1 (try --help)" >&2; exit 2 ;;
esac
