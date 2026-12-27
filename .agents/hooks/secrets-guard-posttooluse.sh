#!/usr/bin/env bash
# PostToolUse and PostToolUseFailure hook (Bash, Read, Grep, WebFetch and mcp__*
# matchers): a command that exits with an error printed something too. Safety
# net for secrets-hygiene: if a secret-shaped value shows up in a tool's
# output anyway -- despite the
# PreToolUse guard (secrets-guard-pretooluse.sh), or from a command that
# guard doesn't cover -- flag it immediately rather than relying on the model
# noticing on its own before quoting the result. See
# .agents/skills/secrets-hygiene/SKILL.md and the 2026-08-26 incident it
# documents (tailscale_key/atuin_key leaked via a bare `sops -d`).
#
# Deliberately narrow: matches known secret *shapes* (a Tailscale auth key,
# an age secret key, a private key block, a GitHub, Anthropic or AWS key) and
# the names in this repo's secrets.yaml paired with a bare (non-ENC[...]) value. Does NOT
# flag the encrypted secrets.yaml blob itself (ENC[...] is ciphertext, safe
# to show -- CLAUDE.md's Safety section), and does not flag public-key-shaped
# or device-ID-shaped entries (ssh-*, syncthing-*), which aren't secrets.
set -euo pipefail

. "${BASH_SOURCE[0]%/*}/hook-lib.bash"
require_jq secrets-guard-posttooluse "this Bash output was NOT scanned for plaintext secrets -- check it yourself before quoting it."

input=$(cat)
# Extract every string in the input but the call itself as RAW text, not `tostring` on the
# whole object (Bash gives stdout and stderr, Read gives a file's content,
# Grep its matches, an MCP tool a list of text parts; after a failure it is
# in `error`) --
# tostring re-serializes an object to compact JSON, which turns real
# newlines inside .stdout into literal two-character `\n` escapes and glues
# the rest of the JSON structure onto that same "line". That silently broke
# every newline-sensitive check below (found live, 2026-08-26: a plain list
# of secrets.yaml key names with no values at all was flagged, because the
# JSON-escaped remainder of the blob became "content after the key name").
text=$(jq -r 'del(.tool_input) | [.. | strings] | join("\n")' <<<"$input" 2>/dev/null || true)
event=$(jq -r '.hook_event_name // "PostToolUse"' <<<"$input" 2>/dev/null || true)

hit=""
grep -qE 'tskey-[A-Za-z0-9_-]+' <<<"$text" && hit="a Tailscale auth key (tskey-...)"
[ -z "$hit" ] && grep -qE 'AGE-SECRET-KEY-[A-Z0-9]+' <<<"$text" && hit="an age secret key (AGE-SECRET-KEY-...)"
[ -z "$hit" ] && grep -qE -- '-----BEGIN ((OPENSSH|RSA|EC|DSA|ENCRYPTED) )?PRIVATE KEY( BLOCK)?-----' <<<"$text" && hit="a private key block"
[ -z "$hit" ] && grep -qE '(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}' <<<"$text" && hit="a GitHub token"
[ -z "$hit" ] && grep -qE 'sk-ant-[A-Za-z0-9_-]{20,}' <<<"$text" && hit="an Anthropic API key"
[ -z "$hit" ] && grep -qE '(AKIA|ASIA)[A-Z0-9]{16}' <<<"$text" && hit="an AWS access key id"

# <names> <value-pattern>: the first name with a bare value after its colon. What a value
# cannot be is taken out after that: ciphertext, a path, a variable, a placeholder.
# No `grep -P`: the grep of macOS has none.
no_value=':[[:space:]]*["'"'"']?(ENC\[|/[a-z]+/|[$][{(A-Za-z]|<[a-z]|[{])'
named_value() {
    grep -oE "(^|[^[:alnum:]_-])($1)[\"']?:[[:space:]]*[\"']?$2" <<<"$text" \
        | grep -vE "$no_value" \
        | sed -nE "1s/^[^[:alnum:]_-]?([[:alnum:]_-]+).*/\1/p" || true
}
if [ -z "$hit" ]; then
    # These two can hold spaces: atuin's key can be a list of words.
    name=$(named_value 'tailscale_key|atuin_key' '.{15,}')
    # Names only: the values in the committed file are ciphertext. The ssh-<host> entries
    # and `sops` itself are no secret values of one line.
    secrets_file="${BASH_SOURCE[0]%/*}/../../flake/modules/general-config/system/secrets/secrets.yaml"
    names=$(sed -nE 's/^([A-Za-z0-9_-]+): .*ENC\[.*/\1/p' "$secrets_file" 2>/dev/null \
        | grep -vE '^ssh-' | paste -sd '|' - || true)
    # One word up to the end of the line, so prose about a name does not count.
    if [ -z "$name" ] && [ -n "$names" ]; then
        name=$(named_value "$names" "[^[:space:]\"']{8,}[\"']?,?[[:space:]]*\$")
    fi
    [ -z "$name" ] || hit="a bare $name value (not ENC[...])"
fi

if [ -n "$hit" ]; then
    jq -n --arg hit "$hit" --arg event "${event:-PostToolUse}" '{
        decision: "block",
        reason: ("This tool output looks like it contains " + $hit + " in plaintext. STOP before quoting or summarizing it in your reply: refer to it by name only, tell the user it leaked, and recommend rotation rather than continuing the original task as if nothing happened. See .agents/skills/secrets-hygiene/SKILL.md."),
        hookSpecificOutput: {
            hookEventName: $event,
            additionalContext: ("secrets-hygiene guard: possible plaintext secret (" + $hit + ") detected in this tool output. Do not repeat it in your reply; name it only, and flag rotation.")
        }
    }'
fi

exit 0
