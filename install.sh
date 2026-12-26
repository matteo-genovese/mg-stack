#!/usr/bin/env bash
# mg-stack installer: links this repo into ~/.agents and into each agent harness.
# Usage: ./install.sh [--third-party] [--security-tools]
#   --third-party     also fetch the pinned third-party skills listed in README.md
#   --security-tools  install/check local security tools for mg-gate and mg-security
# Idempotent. Anything it would replace is moved to ~/.agents/mg-stack-backups/<timestamp>/.
set -euo pipefail

REPO="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
AGENTS_DIR="${HOME}/.agents"
SKILLS_DIR="${AGENTS_DIR}/skills"
STAMP="$(date +%Y%m%d-%H%M%S)-$$"
CACHE="${HOME}/.cache/mg-stack"
# seo holds the shared scripts; seo-sitemap loads its templates from seo-plan/assets.
SEO_CORE="seo seo-page seo-technical seo-audit seo-schema seo-sitemap seo-plan"

log() { printf '%s\n' "mg-stack: $*"; }

# Where a replaced path is kept. Backups live outside every skills folder,
# so no harness loads them as duplicate skills.
backup_of() { printf '%s' "${AGENTS_DIR}/mg-stack-backups/${STAMP}${1#"${HOME}"}"; }

# Move a file, directory or symlink to the backup area. Nothing is ever deleted.
back_up() {
    local path="$1" backup
    [[ -e "${path}" || -L "${path}" ]] || return 0
    backup="$(backup_of "${path}")"
    mkdir -p "$(dirname -- "${backup}")"
    mv -- "${path}" "${backup}"
    log "moved existing ${path} to ${backup}"
}

# Point $2 at $1, backing up whatever was at $2 first.
link() {
    local target="$1" path="$2"
    mkdir -p "$(dirname -- "${path}")"
    if [[ -L "${path}" && "$(readlink -- "${path}")" == "${target}" ]]; then
        return 0
    fi
    back_up "${path}"
    ln -s -- "${target}" "${path}"
    log "linked ${path} -> ${target}"
}

# Rewrite a JSON config through jq: back it up first and keep its permissions.
rewrite_json() {
    local cfg="$1"; shift
    local backup; backup="$(backup_of "${cfg}")"
    mkdir -p "$(dirname -- "${backup}")"
    cp -p -- "${cfg}" "${backup}"
    local tmp; tmp="$(mktemp "${cfg}.XXXXXX")"
    jq "$@" "${cfg}" > "${tmp}" || { rm -f -- "${tmp}"; log "could not update ${cfg}"; return 1; }
    chmod --reference="${cfg}" "${tmp}"
    mv -- "${tmp}" "${cfg}"
    log "updated ${cfg} (previous copy in ${backup})"
}

# Expose one skill directory to every harness that reads skills.
expose_skill() {
    local src="$1" name
    name="$(basename -- "${src}")"
    [[ "${src}" == "${SKILLS_DIR}/${name}" ]] || link "${src}" "${SKILLS_DIR}/${name}"
    link "${SKILLS_DIR}/${name}" "${HOME}/.claude/skills/${name}"
    link "${SKILLS_DIR}/${name}" "${HOME}/.codex/skills/${name}"
}

install_core() {
    mkdir -p "${SKILLS_DIR}" "${AGENTS_DIR}/bin"
    link "${REPO}/AGENTS.md" "${AGENTS_DIR}/AGENTS.md"
    for harness_file in "${HOME}/.claude/CLAUDE.md" "${HOME}/.codex/AGENTS.md" \
        "${HOME}/.config/opencode/AGENTS.md" "${HOME}/.gemini/GEMINI.md"; do
        link "${AGENTS_DIR}/AGENTS.md" "${harness_file}"
    done
    link "${REPO}/pi/AGENTS.md" "${HOME}/.pi/agent/AGENTS.md"
    link "${REPO}/templates" "${AGENTS_DIR}/templates"
    for tool in mg-gate mg_rules.py mg_gitleaks.py mg-ops; do
        link "${REPO}/bin/${tool}" "${AGENTS_DIR}/bin/${tool}"
    done
    for skill in "${REPO}"/skills/*/; do
        expose_skill "${skill%/}"
    done
    local template
    for template in local free-models; do
        if [[ ! -e "${AGENTS_DIR}/${template}.md" && ! -L "${AGENTS_DIR}/${template}.md" ]]; then
            cp -n -- "${REPO}/${template}.example.md" "${AGENTS_DIR}/${template}.md"
            log "created ${AGENTS_DIR}/${template}.md from the template: fill it in"
        fi
    done
}

# Antigravity discovers global skills in ~/.gemini/config/skills (it ignores a skills.json there).
# A real folder with the user's own skills is kept: ours are linked into it one by one.
configure_antigravity() {
    local dir="${HOME}/.gemini/config/skills" skill
    if [[ -d "${dir}" && ! -L "${dir}" ]]; then
        for skill in "${SKILLS_DIR}"/*/; do
            link "${skill%/}" "${dir}/$(basename -- "${skill%/}")"
        done
    else
        link "${SKILLS_DIR}" "${dir}"
    fi
}

# Claude Code runs mg-gate after every Edit/Write.
configure_claude_hook() {
    local cfg="${HOME}/.claude/settings.json" cmd='$HOME/.agents/bin/mg-gate --hook'
    mkdir -p "$(dirname -- "${cfg}")"
    [[ -s "${cfg}" ]] || echo '{}' > "${cfg}"
    if ! jq -e --arg c "${cmd}" '[.hooks.PostToolUse[]?.hooks[]?.command] | index($c)' "${cfg}" >/dev/null; then
        rewrite_json "${cfg}" --arg c "${cmd}" '.hooks.PostToolUse = ((.hooks.PostToolUse // []) +
            [{matcher: "Edit|Write|MultiEdit", hooks: [{type: "command", command: $c, timeout: 15}]}])'
    fi
}

# Fetch one pinned commit of a GitHub repo into the cache; prints its path only on success.
fetch_pinned() {
    local repo="$1" rev="$2" dir="${CACHE}/${1//\//__}"
    if [[ ! -d "${dir}/.git" ]]; then
        git init -q "${dir}" || return 1
        git -C "${dir}" remote add origin "https://github.com/${repo}" || return 1
    fi
    git -C "${dir}" fetch -q --depth 1 origin "${rev}" || return 1
    git -C "${dir}" checkout -q --detach FETCH_HEAD || return 1
    printf '%s' "${dir}"
}

# Install one skill directory into ~/.agents/skills: skip identical copies,
# back up a different existing copy, then expose it to every harness.
place_skill() {
    local src="$1" mode="$2" name dest
    name="$(basename -- "${src}")"
    dest="${SKILLS_DIR}/${name}"
    if [[ -d "${dest}" && ! -L "${dest}" ]] && diff -rq -- "${src}" "${dest}" >/dev/null 2>&1; then
        [[ "${mode}" == move ]] && rm -rf -- "${src}"
    else
        back_up "${dest}"
        if [[ "${mode}" == move ]]; then mv -- "${src}" "${dest}"; else cp -R -- "${src}" "${dest}"; fi
        log "installed skill ${name}"
    fi
    expose_skill "${dest}"
}

# Copy pinned skills into ~/.agents/skills (third-party code is copied, never linked to the cache).
copy_skills() {
    local dir="$1"; shift
    for sub in "$@"; do
        place_skill "${dir}/${sub}" copy
    done
}

install_third_party() {
    mkdir -p "${CACHE}"
    local d
    d="$(fetch_pinned t3dotgg/tstack 1a1d7b076a633d31a33b2f3b984b7f9a9351246d)" || exit 1
    copy_skills "${d}" $(cd "${d}" && ls -d skills/*/ | sed 's:/$::')
    d="$(fetch_pinned mattpocock/skills 9169c92c5e536f285f006f878095963b4afc675e)" || exit 1
    copy_skills "${d}" skills/productivity/grilling skills/productivity/grill-me \
        skills/engineering/grill-with-docs skills/engineering/domain-modeling
    d="$(fetch_pinned cursor/plugins ecaecf2a4bcdf75d2e0ebfcd3a20dcdbcb2320a8)" || exit 1
    copy_skills "${d}" pstack/skills/correct pstack/skills/blast-radius
    d="$(fetch_pinned DannyMac180/skills 4f66c0a2bc72346b892dad464bfa994413d683e3)" || exit 1
    copy_skills "${d}" be-delusional
    # claude-seo ships its own installer (Python runtime + Chromium) and writes ~29 skills to
    # ~/.claude/skills. Keep only the core that landing pages need (`seo` holds the shared
    # scripts) in ~/.agents/skills; park the rest of what this release ships in the backups.
    d="$(fetch_pinned AgriciDaniel/claude-seo v2.7.1)" || exit 1
    local shipped name path
    # An earlier install left non-core skills (and their harness links) active, and the upstream
    # installer would write through those links: park them first.
    for shipped in "${d}"/skills/*/ "${d}"/extensions/*/skills/*/; do
        name="$(basename -- "${shipped}")"
        case " ${SEO_CORE} " in *" ${name} "*) continue ;; esac
        for path in "${SKILLS_DIR}/${name}" "${HOME}/.claude/skills/${name}" "${HOME}/.codex/skills/${name}"; do
            back_up "${path}"
        done
    done
    CLAUDE_SEO_TAG=v2.7.1 bash "${d}/install.sh"
    for shipped in "${d}"/skills/*/ "${d}"/extensions/*/skills/*/; do
        name="$(basename -- "${shipped}")"
        local skill="${HOME}/.claude/skills/${name}"
        [[ -d "${skill}" && ! -L "${skill}" ]] || continue
        case " ${SEO_CORE} " in
            *" ${name} "*) place_skill "${skill}" move ;;
            *) back_up "${skill}" ;;
        esac
    done
}

# Install or check the optional security tools used by mg-gate (gitleaks) and mg-security.
install_security_tools() {
    local missing_cli=() pkg
    for pkg in gitleaks trivy nmap nuclei; do
        command -v "${pkg}" >/dev/null 2>&1 || missing_cli+=("${pkg}")
    done

    if (( ${#missing_cli[@]} > 0 )); then
        if command -v pacman >/dev/null 2>&1; then
            local arch_pkgs=() need_nuclei=0
            for pkg in "${missing_cli[@]}"; do
                if [[ "${pkg}" == "nuclei" ]]; then
                    need_nuclei=1
                else
                    arch_pkgs+=("${pkg}")
                fi
            done
            if (( ${#arch_pkgs[@]} > 0 )); then
                log "installing via pacman: ${arch_pkgs[*]}"
                sudo pacman -S --needed --noconfirm "${arch_pkgs[@]}"
            fi
            if (( need_nuclei )); then
                if command -v go >/dev/null 2>&1; then
                    log "installing nuclei via go install"
                    go install -v github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest
                else
                    log "nuclei not in pacman extra; install via AUR or: go install github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest"
                fi
            fi
        elif command -v brew >/dev/null 2>&1; then
            log "installing via brew: ${missing_cli[*]}"
            brew install "${missing_cli[@]}"
        elif command -v apt-get >/dev/null 2>&1; then
            for pkg in "${missing_cli[@]}"; do
                if [[ "${pkg}" == "nmap" ]]; then
                    log "installing nmap via apt-get"
                    sudo apt-get update && sudo apt-get install -y nmap
                else
                    log "${pkg} missing: install from its official release/repo (apt ships outdated or no packages)"
                fi
            done
        else
            log "missing security CLI tool(s): ${missing_cli[*]} (install via your package manager)"
        fi
    fi

    if ! command -v semgrep >/dev/null 2>&1 && [[ ! -x "${HOME}/.local/bin/semgrep" ]]; then
        if command -v uv >/dev/null 2>&1; then
            log "installing semgrep via uv tool"
            uv tool install semgrep
        elif command -v brew >/dev/null 2>&1; then
            log "installing semgrep via brew"
            brew install semgrep
        elif command -v pipx >/dev/null 2>&1; then
            log "installing semgrep via pipx"
            pipx install semgrep
        else
            log "semgrep missing: install with 'uv tool install semgrep' or 'pipx install semgrep'"
        fi
    fi

    if ! command -v docker >/dev/null 2>&1; then
        log "docker not found: OWASP ZAP runs via container (ghcr.io/zaproxy/zaproxy:stable)"
    fi

    local still_missing=()
    for pkg in gitleaks trivy nmap nuclei semgrep; do
        if ! command -v "${pkg}" >/dev/null 2>&1 && [[ ! -x "${HOME}/.local/bin/${pkg}" ]]; then
            still_missing+=("${pkg}")
        fi
    done
    if (( ${#still_missing[@]} > 0 )); then
        log "security tools still missing: ${still_missing[*]}"
    else
        log "security tools ready: gitleaks, semgrep, trivy, nmap, nuclei (OWASP ZAP via docker)"
    fi
}

main() {
    local with_third_party=0 with_security_tools=0 arg
    for arg in "$@"; do
        case "${arg}" in
            --third-party) with_third_party=1 ;;
            --security-tools) with_security_tools=1 ;;
            -h|--help)
                printf '%s\n' "Usage: $0 [--third-party] [--security-tools]"
                exit 0
                ;;
            *)
                log "unknown option: ${arg} (usage: $0 [--third-party] [--security-tools])"
                exit 2
                ;;
        esac
    done

    local missing=() tool
    for tool in git jq python3; do
        command -v "${tool}" >/dev/null 2>&1 || missing+=("${tool}")
    done
    if (( ${#missing[@]} > 0 )); then
        log "missing required tool(s): ${missing[*]}"
        exit 1
    fi
    install_core
    configure_claude_hook
    (( with_third_party )) && install_third_party
    (( with_security_tools )) && install_security_tools
    configure_antigravity
    log "done. Private details go in ${AGENTS_DIR}/local.md (never in this repo)."
}

main "$@"
