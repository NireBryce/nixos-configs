#!/usr/bin/env python3
"""PreToolUse hook (Bash matcher). Turns three of AGENTS.md's hard rules
about how work leaves a session into checks, where before only prose and the
session-start summary stood behind them:

1. Branch and commit work goes in its own worktree. `git commit`, `merge`,
   `rebase`, `cherry-pick`, `revert`, `am`, and creating a branch with
   `checkout -b` or `switch -c`, run against this repo's main checkout, ask.
   Another session may be using that checkout (skill `use-a-worktree`). The
   user can say to work there, which is what answering the ask does.
2. `main` moves only by pull request from `experimental`. A `git push` whose
   destination is `main`, by refspec or by being on `main` with a bare push,
   is denied. A deny rather than an ask: an ask does nothing under
   `--permission-mode auto`, and a deny reaches the model in every mode.
3. Issues and pull requests are filed only in `NireBryce/nixos-configs`. A
   `gh issue|pr|release|label|repo` command that creates or changes
   something, and a mutating `gh api` call, ask when the repo it targets
   (`-R`/`--repo`, the endpoint path, or the origin remote of the directory
   it runs in) is any other. The standing exceptions in AGENTS.md (feature
   requests on a same-owner repo, a filing the user asked for by name) are
   what answering the ask covers.
   `gh pr create --base main` asks for the same reason as rule 2.

shell_calls.py, beside this file, reads the command as the shell does, so each
command of a call over several lines is checked, and a word inside a quoted
commit message or a heredoc body is not a command. Like the other guards it is
no boundary: a command assembled through a variable or a script is not seen. A
lowercase variable that the command sets to a plain path at its start counts as
that path (helen's shell_vars.py).
When the shell could not read the command either, each line that can be read
alone is checked. An error in the guard is reported, and does not stop the call.

Fixture tests: flake/scripts/tests/test_guards.py.
"""
import functools
import json
import os
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True      # no __pycache__ beside the hooks
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import shell_calls
import shell_vars

OUR_REPO = 'nirebryce/nixos-configs'
BRANCH_MOVING = {'commit', 'merge', 'rebase', 'cherry-pick', 'revert', 'am'}
GH_MUTATING_VERBS = {
    'create', 'comment', 'edit', 'close', 'reopen', 'delete', 'merge',
    'review', 'ready', 'transfer', 'lock', 'unlock', 'pin', 'unpin',
    'rename', 'fork', 'archive', 'unarchive', 'upload', 'clone-label',
}
GH_NOUNS = {'issue', 'pr', 'release', 'label', 'repo'}
GIT_GLOBAL_WITH_VALUE = {'-c', '--git-dir', '--work-tree', '--namespace', '--exec-path'}
GH_API_WITH_VALUE = {
    '-X', '--method', '-H', '--header', '-f', '--raw-field', '-F', '--field',
    '--input', '-q', '--jq', '-t', '--template', '--cache', '--hostname',
    '-p', '--preview',
}


def resolve(directory, word):
    """The directory a plain `cd` word names, else None (unknown)."""
    if not word or word == '-' or '$' in word or '`' in word:
        return None
    path = pathlib.Path(os.path.expanduser(word))
    return str(path if path.is_absolute() else pathlib.Path(directory) / path)


def git_env():
    env = {name: value for name, value in os.environ.items()
           if name not in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE')}
    return env


def git_output(directory, *args):
    try:
        result = subprocess.run(
            ['git', '-c', 'core.fsmonitor=false', '--no-optional-locks',
             '-C', directory, *args],
            capture_output=True, text=True, timeout=10, env=git_env(),
            check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


@functools.lru_cache(maxsize=None)
def common_dir(directory):
    raw = git_output(directory, 'rev-parse', '--path-format=absolute',
                     '--git-common-dir')
    return os.path.realpath(raw) if raw else None


@functools.lru_cache(maxsize=None)
def is_main_checkout(directory):
    git_dir = git_output(directory, 'rev-parse', '--path-format=absolute',
                         '--absolute-git-dir')
    common = common_dir(directory)
    return bool(git_dir and common and
                os.path.realpath(git_dir) == common)


def project_common_dir(payload_cwd):
    project = os.environ.get('CLAUDE_PROJECT_DIR')
    if project:
        found = common_dir(project)
        if found:
            return found
    here = str(pathlib.Path(__file__).resolve().parents[2])
    return common_dir(here) or common_dir(payload_cwd)


def parse_git(words):
    """(-C directories in order, subcommand, args) for words[0] == git."""
    index = 1
    directories = []
    while index < len(words):
        word = words[index]
        if word == '-C' and index + 1 < len(words):
            directories.append(words[index + 1])
            index += 2
        elif word in GIT_GLOBAL_WITH_VALUE:
            index += 2
        elif word.startswith('-'):
            index += 1
        else:
            return directories, word, words[index + 1:]
    return directories, None, []


def creates_branch(subcommand, args):
    if subcommand == 'checkout':
        return any(arg in ('-b', '-B', '--orphan') or arg.startswith('--orphan=')
                   for arg in args)
    if subcommand == 'switch':
        return any(arg in ('-c', '-C', '--create', '--force-create', '--orphan')
                   or arg.startswith(('--create=', '--force-create=', '--orphan='))
                   for arg in args)
    return False


def push_destinations(args):
    """Destination ref names of a `git push`, and whether any refspec was
    given. Options are skipped; the first positional word is the remote.
    `--all`, `--branches` and `--mirror` push every branch, `main` too."""
    if any(arg in ('--all', '--branches', '--mirror') for arg in args):
        return ['main'], True
    positional = []
    skip = False
    for arg in args:
        if skip:
            skip = False
            continue
        if arg in ('--repo', '-o', '--push-option', '--receive-pack', '--exec'):
            skip = True
        elif arg.startswith('-'):
            continue
        else:
            positional.append(arg)
    refspecs = positional[1:]
    destinations = []
    for refspec in refspecs:
        destination = refspec.lstrip('+').rsplit(':', 1)[-1]
        destination = destination.removeprefix('refs/heads/')
        destinations.append(destination)
    return destinations, bool(refspecs)


@functools.lru_cache(maxsize=None)
def current_branch(directory):
    return git_output(directory, 'branch', '--show-current')


def branch_after(directory, subcommand, args):
    """The branch that a `git switch` or `git checkout` goes to, else None. A
    word that names no branch can be a path, which leaves the branch as it is."""
    if subcommand not in ('switch', 'checkout') or '--' in args:
        return None
    words = [arg for arg in args if not arg.startswith('-')]
    if creates_branch(subcommand, args):
        return words[0] if words else None
    if len(words) == 1 and (words[0] == 'main' or git_output(
            directory, 'rev-parse', '--verify', '--quiet',
            f'refs/heads/{words[0]}')):
        return words[0]
    return None


@functools.lru_cache(maxsize=None)
def origin_repo(directory):
    url = git_output(directory, 'remote', 'get-url', 'origin')
    if not url:
        return None
    match = re.search(r'github\.com[:/]+([^/]+)/([^/]+?)(?:\.git)?/?$', url)
    return f'{match.group(1)}/{match.group(2)}'.lower() if match else None


def repo_name(text):
    """`owner/repo` of a `[host/]owner/repo` or a URL below it, else None."""
    match = re.match(r'(?:https?://)?(?:[\w-]+(?:\.[\w-]+)+/)?([\w.-]+)/([\w.-]+)', text)
    if not match:
        return None
    return f"{match.group(1)}/{match.group(2).removesuffix('.git')}".lower()


def gh_target(directory, args, assignments):
    """The repo a gh command targets: -R/--repo, the URL of an issue or a pull
    request, the name after `gh repo <verb>`, GH_REPO, else the origin."""
    for index, arg in enumerate(args):
        if arg in ('-R', '--repo') and index + 1 < len(args):
            return repo_name(args[index + 1])
        if arg.startswith('--repo='):
            return repo_name(arg.split('=', 1)[1])
        if arg.startswith('-R') and len(arg) > 2 and not arg.startswith('--'):
            return repo_name(arg[2:].removeprefix('='))
    positional = gh_positional(args)
    named = positional[2] if len(positional) > 2 else ''
    if named.startswith('https://') or (positional[:1] == ['repo'] and '/' in named):
        return repo_name(named)
    environment = assignments.get('GH_REPO') or os.environ.get('GH_REPO')
    if environment:
        return repo_name(environment)
    return origin_repo(directory)


def gh_positional(args):
    """gh's words that are neither options nor an option's value (-R x)."""
    positional = []
    skip = False
    for arg in args:
        if skip:
            skip = False
        elif arg in ('-R', '--repo'):
            skip = True
        elif not arg.startswith('-'):
            positional.append(arg)
    return positional


def gh_api_target(args):
    """For `gh api`: (is_mutating, repo named by the endpoint or None)."""
    method = None
    has_body = False
    endpoint = None
    index = 0
    while index < len(args):
        arg = args[index]
        if arg in ('-X', '--method') and index + 1 < len(args):
            method = args[index + 1].upper()
            index += 2
            continue
        if arg.startswith('--method='):
            method = arg.split('=', 1)[1].upper()
        elif re.match(r'-X.', arg):         # -XDELETE, -X=DELETE
            method = arg[2:].lstrip('=').upper()
        elif re.match(r'-[fF].', arg):      # -ftitle=x
            has_body = True
        elif arg in ('-f', '--raw-field', '-F', '--field', '--input'):
            has_body = True
            index += 2
            continue
        elif arg.startswith(('--raw-field=', '--field=', '--input=')):
            has_body = True
        elif arg in GH_API_WITH_VALUE:
            index += 2
            continue
        elif not arg.startswith('-') and endpoint is None:
            endpoint = arg
        index += 1
    mutating = (method in ('POST', 'PUT', 'PATCH', 'DELETE')
                or (method is None and has_body))
    repo = None
    if endpoint:
        match = re.match(r'(?:https?://[^/]+/(?:api/v3/)?)?/?repos/([^/]+)/([^/?]+)', endpoint)
        # gh fills in `{owner}/{repo}` and `:owner/:repo` itself, from the origin.
        if match and match.group(1) not in ('{owner}', ':owner'):
            repo = f'{match.group(1)}/{match.group(2)}'.lower()
    return mutating, repo


def ask(reason):
    return 'ask', reason


def deny(reason):
    return 'deny', reason


def check_call(words, directory, project_common, assignments, switched, verdicts):
    """Append (decision, reason) for each rule this one command trips.
    `switched` holds the branch that an earlier command went to, by folder."""
    if words[0] == 'git':
        directories, subcommand, args = parse_git(words)
        for value in directories:
            directory = resolve(directory, value) or directory
        moves_branch = subcommand in BRANCH_MOVING or creates_branch(subcommand, args)
        if moves_branch and is_main_checkout(directory) \
                and common_dir(directory) == project_common:
            verdicts.append(ask(
                f"'git {subcommand}' runs in the shared main checkout "
                f"({directory}), which another session may be using. "
                "AGENTS.md: do work that will branch, commit or check "
                "out in its own worktree (skill use-a-worktree: `just "
                "agent worktree new <branch> --root "
                "<repo>/.claude/worktrees`, then EnterWorktree). If the "
                "user told you to work in the shared checkout, approve "
                "this."))
        if subcommand == 'push':
            destinations, has_refspec = push_destinations(args)
            on_main = switched.get(directory, current_branch(directory)) == 'main'
            targets_main = 'main' in destinations or (
                (not has_refspec or 'HEAD' in destinations) and on_main)
            if targets_main:
                verdicts.append(deny(
                    "This push would move 'main'. AGENTS.md: main is the "
                    "promoted known-good branch and moves only by pull "
                    "request from 'experimental' after hardware "
                    "verification. Push to 'experimental' (skill ship) or "
                    "ask the user to run this one by hand."))
        branch = branch_after(directory, subcommand, args)
        if branch:
            switched[directory] = branch
        return
    if words[0] == 'gh' and len(words) > 1:
        args = words[1:]
        repo = gh_target(directory, args, assignments)
        positional = gh_positional(args)
        noun = positional[0] if positional else ''
        verb = positional[1] if len(positional) > 1 else ''
        foreign = None
        if noun == 'api':
            mutating, endpoint_repo = gh_api_target(args[args.index('api') + 1:])
            target = endpoint_repo or repo
            if mutating and target is not None and target != OUR_REPO:
                foreign = target
        elif noun in GH_NOUNS and verb in GH_MUTATING_VERBS \
                and repo is not None and repo != OUR_REPO:
            foreign = repo
        if foreign:
            verdicts.append(ask(
                f"This gh command changes {foreign}. AGENTS.md: file issues "
                "and PRs only in NireBryce/nixos-configs, unless the user "
                "asked in their own message for this specific filing, or "
                "skill suggest-features is filing a feature request on a "
                "non-fork repo with the same owner."))
        if noun == 'pr' and verb == 'create':
            for index, arg in enumerate(args):
                value = None
                if arg in ('-B', '--base') and index + 1 < len(args):
                    value = args[index + 1]
                elif arg.startswith('--base='):
                    value = arg.split('=', 1)[1]
                if value == 'main':
                    verdicts.append(ask(
                        "This PR targets 'main'. AGENTS.md: main is "
                        "promotion-only, from 'experimental' after hardware "
                        "verification. Target 'experimental' unless the user "
                        "asked for the promotion."))


def decide(payload):
    command = (payload.get('tool_input') or {}).get('command') or ''
    if not command.strip():
        return None
    command = shell_vars.resolve(command)
    directory = payload.get('cwd') or os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd()
    project_common = None
    verdicts = []
    switched = {}
    for call in shell_calls.calls_or_lines(command, directory)[0]:
        words = call.words
        if call.wrappers and call.program not in ('git', 'gh'):
            # An option of the program in front can hide where the command begins.
            start = next((index for index, word in enumerate(words)
                          if word in ('git', 'gh')), len(words))
            words = words[start:]
        if not words or os.path.basename(words[0]) not in ('git', 'gh'):
            continue
        words = [os.path.basename(words[0]), *words[1:]]
        # After a `cd` that cannot be followed, the last folder that was known.
        folder = call.folder or call.last_folder or directory
        if project_common is None:
            project_common = project_common_dir(directory)
        check_call(words, folder, project_common, call.assignments, switched, verdicts)
    if not verdicts:
        return None
    denies = [reason for decision, reason in verdicts if decision == 'deny']
    decision = 'deny' if denies else 'ask'
    reasons = denies or [reason for _, reason in verdicts]
    return decision, '\n'.join(dict.fromkeys(reasons))


def main():
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    try:
        result = decide(payload)
    except Exception as error:  # noqa: BLE001 -- a guard that errors must not block
        print(json.dumps({'systemMessage': (
            f'workflow-guard stopped with an error ({type(error).__name__}: {error}), so '
            'this command was NOT checked against the worktree, push and filing rules.')}))
        return 0
    if result is None:
        return 0
    decision, reason = result
    banner = 'WORKFLOW RULE DENIED' if decision == 'deny' else 'WORKFLOW RULE'
    print(json.dumps({
        'systemMessage': f'{banner}: {reason}',
        'hookSpecificOutput': {
            'hookEventName': 'PreToolUse',
            'permissionDecision': decision,
            'permissionDecisionReason': reason,
            'additionalContext': reason,
        },
    }))
    return 0


if __name__ == '__main__':
    sys.exit(main())
