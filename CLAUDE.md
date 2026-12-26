# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Purpose

Personal dotfiles repository, macOS-first (Homebrew/cask-based) but also run on Linux/WSL2. Config files are symlinked into place using `make softlink`. The `claude/` directory in this repo maps directly to `~/.claude/`.

## Setup Commands

```bash
make softlink        # Symlink all configs to their expected locations
make brew-packages   # Install Homebrew formulae from brewfile/Brewfile
make cask-apps       # Install Homebrew cask apps from brewfile/Caskfile
make npm             # Install latest LTS Node via fnm
```

Bootstrap from scratch (in order):
```bash
make install-brew
make install-ohmyzsh
make install-p10k
make packages
make softlink
```

## Architecture

```
dotfiles/
├── claude/          # ~/.claude/ — Claude Code config (see below)
├── gemini/          # Gemini CLI config with antigravity skills
├── nvim/            # ~/.config/nvim/ — LazyVim-based Neovim config
├── vim/             # Legacy ~/.vimrc
├── ghostty/         # Ghostty terminal config
├── tmux/            # tmux config
├── zsh/             # Zsh config and aliases
├── oh-my-posh/      # oh-my-posh prompt theme
├── git/             # Git config and commit template
├── brewfile/        # Homebrew package lists (Brewfile, Caskfile)
└── Makefile         # All setup targets
```

## Claude Config Structure (`claude/`)

The `claude/` directory mirrors `~/.claude/` and contains:

| Path | Purpose |
|------|---------|
| `CLAUDE.md` | Global instructions loaded for every session |
| `CLAUDE.workflow-orchestration.md` | Workflow/task management patterns |
| `CLAUDE.kingkongshot.md` | "Linus Torvalds" persona for code reviews |
| `CLAUDE.andrej-karpathy.md` | Karpathy anti-mistake behavioral guidelines |
| `CLAUDE.enhance-andrej-karpathy.md` | Karpathy 12-rule task template |
| `rules/*.md` | Topic-specific rules (see Rules Files below) |
| `agents/*.md` | Custom subagent definitions (code-reviewer, backend-architect, database-architect, etc.) |
| `commands/*.md` | Custom slash commands (e.g. `/code-review`, `/code-refactor`, `/code-simplify`) |
| `skills/` | Skills kept in this repo; the addyosmani ones come from the `benny-cheng@skills` plugin |
| `mcp-configs/` | MCP server definitions |
| `plugins/` | Plugin marketplace config and installed plugins |
| `settings.json` | Claude Code settings (enabled plugins, statusline, hooks) |

## Rules Files

Files under `claude/rules/` are injected into context automatically — unconditionally, or scoped to matching files via `paths:` frontmatter. That makes them the place for constraints that must hold no matter which skill happens to load, and a bad place for anything a skill already covers.

- `<lang>/*.md` — `golang`, `python`, `rust`, `typescript`, `web`; each carries `paths:` frontmatter so it loads only for matching files

These come from ECC (everything-claude-code). Its `common/` layer was removed because it loaded in every session and mostly repeated `claude/CLAUDE.md`; put rules for every session there instead.

Rules overlap the installed skills in places (e.g. `<lang>/testing.md` vs the `testing-strategy` skill). The tradeoff is deliberate: rules load unconditionally, skills load only when the model picks them. Prefer rules for constraints that must hold regardless, and keep new ones to imperative statements rather than code examples.

## Adding Skills and Commands

- **New skill**: Add directory under `claude/skills/<name>/` with a `SKILL.md`
- **New command**: Add `claude/commands/<name>.md`
- **New agent**: Add `claude/agents/<name>.md`
- **Plugin management**: Edit `claude/settings.json` `enabledPlugins` section

## Plugins

Plugins are enabled in `claude/settings.json` (`enabledPlugins`); marketplace sources live under `claude/plugins/marketplaces/`. This set changes often — read the source of truth rather than a static list:

```bash
ls claude/plugins/marketplaces/                 # configured marketplace sources
jq -r '.enabledPlugins | keys[]' claude/settings.json   # currently enabled plugins
```

## Gotchas

- **`make softlink` isn't exhaustive.** It links the `zsh/`, `vim/`, `tmux/`, `git/`, and `nvim/` configs, but several present files aren't covered (`zsh/.zshenv`, `ghostty/config`, `oh-my-posh/`, `claude/` → `~/.claude/`, `gemini/`) — symlink those manually if you need them. Also, if `~/.config/nvim` already exists as a real directory, the nvim link nests inside it instead of replacing it.
- **`.symlink` suffix is inconsistent.** `git/` and `tmux/` configs use a `*.symlink` suffix; `zsh/` and `vim/` don't. The layout is mid-migration — don't assume one naming scheme.
- **`claude/` is live `~/.claude/`.** Only the curated subset in the table above is tracked; everything else there (`sessions/`, `cache/`, `projects/`, logs, `.credentials.json`) is runtime state — don't `git add` it.
- **Skills from addyosmani/agent-skills live in [benny-cheng/skills](https://github.com/benny-cheng/skills).** Edit them there and push; this repo only installs the plugin, and refers to them by full name (`benny-cheng:<skill>`). `api-and-interface-design` is the exception: this repo keeps its own, longer version. pstack comes straight from upstream as `pstack@cursor-plugins`; it is written for Cursor, and `claude/rules/pstack-models.md` maps its roles to Claude models. `documentation` and `architecture-decision-records` also live there now (as `benny-cheng:documentation` and `benny-cheng:architecture-decision-records`), so the ai-bdd ship step can use them on machines without this repo; edit them in that repo, not here. The plugin also carries upstream `git-workflow-and-versioning` for `ship`'s versioning step; it is manual-only (`disable-model-invocation: true`), so it doesn't compete with the local `git-workflow`. Don't import `documentation-and-adrs`: `documentation` and `architecture-decision-records` stay model-invocable and scope themselves around `commit-message`/`pull-request`, and its broader description would compete for triggering.
