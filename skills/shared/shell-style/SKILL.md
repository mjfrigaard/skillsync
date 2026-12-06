---
name: shell-style
description: >
  Writes and reviews Bash scripts that follow the Google Shell Style Guide:
  when to use shell, file headers, function comments, 2 space indents, 80
  character lines, quoting, [[ ]], $(), arrays, local variables, main, error
  handling, and ShellCheck. Use when writing, reviewing, or fixing any shell
  script, install script, CI step, or Bash function.
metadata:
  status: provisional
---

# shell-style

## Purpose

Make every shell script readable, safe to run, and easy to maintain by following the Google Shell Style Guide. Applies to new `.sh` files, scripts in `inst/scripts/`, server install or maintenance scripts, CI steps longer than a few commands, and Bash functions in tutorials.

## Source

Google, *Shell Style Guide*: https://google.github.io/styleguide/shellguide.html   
ShellCheck: https://www.shellcheck.net/   

## When to use this skill

The user asks for a shell script, a Bash function, an install or setup script, a cron or systemd helper, or a review of existing shell code. One line terminal commands in docs (`git pull`, `sudo systemctl restart rstudio-connect`) do not need the full template, but still quote variables and use `$()`.

---

## Step-by-step workflow

1. Decide whether shell is the right tool. Use it for small utilities and wrappers that mostly call other programs. If the script will pass 100 lines, needs real data manipulation, or has tangled control flow, write it in Python or R instead and say why.
2. Start from the template below: shebang, header comment, `set` options, constants, functions, `main`.
3. Name things: lowercase_with_underscores for functions, variables, and file names (`make_template.sh`); UPPER_CASE `readonly` constants at the top.
4. Write each function with a comment block (unless short and obvious) and `local` variables.
5. Quote every expansion and use arrays for lists and flags.
6. Check return values; send errors to STDERR with a helper.
7. Format: 2 space indents, no tabs, lines of 80 characters or fewer.
8. Run `shellcheck` on the script (or state that it should be run) and fix every warning.
9. Run the checklist at the end of this file.

### Template

```bash
#!/bin/bash
#
# Back up Posit Connect configuration to a dated archive.

set -euo pipefail

readonly CONFIG_DIR='/etc/rstudio-connect'
readonly BACKUP_ROOT='/var/backups/connect'

#######################################
# Print a timestamped message to STDERR.
# Arguments:
#   Message to print.
# Outputs:
#   Writes the message to STDERR.
#######################################
err() {
  echo "[$(date +'%Y-%m-%dT%H:%M:%S%z')]: $*" >&2
}

#######################################
# Create a compressed archive of a directory.
# Globals:
#   BACKUP_ROOT
# Arguments:
#   Directory to archive.
# Outputs:
#   Writes the archive path to STDOUT.
# Returns:
#   0 on success, non-zero if tar fails.
#######################################
backup_dir() {
  local src="$1"
  local name
  local archive
  name="$(basename "${src}")"
  archive="${BACKUP_ROOT}/${name}_$(date +%F).tar.gz"

  if ! tar -czf "${archive}" -C "$(dirname "${src}")" "${name}"; then
    err "Unable to archive ${src}"
    return 1
  fi
  echo "${archive}"
}

main() {
  if [[ ! -d "${CONFIG_DIR}" ]]; then
    err "Missing ${CONFIG_DIR}"
    exit 1
  fi
  mkdir -p "${BACKUP_ROOT}"
  backup_dir "${CONFIG_DIR}"
}

main "$@"
```

`set -euo pipefail` is not required by the guide, but it is a common safe default; keep the explicit checks anyway, since `set -e` misses many failures.

---

## Rules by topic

### Files and environment

- Executables use Bash only: `#!/bin/bash`. Set options with `set`, not on the shebang line, so `bash script.sh` behaves the same.
- Executables use `.sh` or no extension (no extension when installed on `PATH`). Libraries use `.sh` and are not executable.
- Never use SUID or SGID on scripts; use `sudo`.
- All error messages go to STDERR (`>&2`).

### Comments

- Every file starts with a comment describing what it does.
- Function comments list a description, `Globals`, `Arguments`, `Outputs`, and `Returns` (only when it is not the last command's status). Required for library functions and any function that is not short and obvious.
- Comment tricky or important code, not everything.
- TODOs: `# TODO(username): Handle the unlikely edge cases (bug ####)`.

### Formatting

- 2 spaces per indent, never tabs (except inside a `<<-` here document).
- Lines of 80 characters or fewer. Put long strings in a here document; put unavoidable long paths or URLs in a variable.
- Pipelines that do not fit on one line go one segment per line:

```bash
command1 \
  | command2 \
  | command3
```

- `; then` and `; do` sit on the same line as `if`, `for`, or `while`; `else`, `fi`, and `done` sit on their own lines, aligned with the opening keyword.
- `case` alternatives are indented 2 spaces, with no opening parenthesis and no quotes on patterns:

```bash
case "${flag}" in
  a) aflag='true' ;;
  v)
    verbose='true'
    ;;
  *) err "Unexpected option ${flag}" ;;
esac
```

### Variables and quoting

- Prefer `"${var}"` over `"$var"`. Leave positional and special parameters bare (`"$1"`, `$#`, `$?`) unless braces are needed (`${10}`).
- Quote anything with variables, command substitutions, spaces, or metacharacters. Braces do not replace quotes.
- Pass arguments on with `"$@"`; use `$*` only to join them into a message.
- Use arrays for lists and command flags, never a space separated string:

```bash
flags=(--recursive --verbose)
flags+=(--dry-run)
rsync "${flags[@]}" "${src}" "${dest}"
```

### Features

- Command substitution is `$(command)`, never backticks.
- Tests use `[[ ... ]]`, not `[ ... ]` or `test`. Use `-z` and `-n` for empty and non-empty strings, and `==` for string equality.
- Numbers use `(( ... ))` or `$(( ... ))`, never `let`, `expr`, or `$[ ]`. Do not compare numbers with `<` or `>` inside `[[ ]]`. Avoid a bare `(( i++ ))` under `set -e`; write `(( i += 1 ))` or `i=$(( i + 1 ))`.
- Glob with an explicit path: `rm -v ./*`, not `rm -v *`.
- Avoid `eval` and aliases; write functions instead.
- Do not pipe into `while` (the loop runs in a subshell). Use process substitution or `readarray`:

```bash
while read -r line; do
  last_line="${line}"
done < <(your_command)
```

- Do not read lines with `for x in $(...)`.
- Prefer builtins and parameter expansion over `sed`, `awk`, or `expr` for simple string work (`${file%.txt}`, `${path##*/}`).

### Naming and structure

- Functions and variables: `lower_case_with_underscores`; `name() {` with the brace on the same line. Namespaced library functions may use `pkg::func`.
- Loop variables mirror the collection: `for zone in "${zones[@]}"`.
- Constants and exported variables: `UPPER_CASE`, declared at the top, marked `readonly` (and `export` when needed).
- Inside functions, declare variables `local`. When assigning from a command, declare first so the exit status is not hidden:

```bash
local my_var
my_var="$(my_func)" || return
```

- Put all functions after constants and before any other code. A script with at least one function ends with `main "$@"`, with `main` as the last function.

### Calling commands

- Check every return value that matters: `if ! mv "${src}" "${dest}"; then err ...; exit 1; fi`.
- For pipelines, copy `PIPESTATUS` right away if you need it: `return_codes=("${PIPESTATUS[@]}")`.

---

## Critical rules

Before returning a script, confirm:

- [ ] Shell is the right tool (under about 100 lines, simple control flow)
- [ ] `#!/bin/bash` and a header comment describing the file
- [ ] Constants are UPPER_CASE, `readonly`, and at the top
- [ ] Functions and variables are lower_case_with_underscores; file name uses underscores
- [ ] Non-trivial functions have a comment block; function variables are `local`
- [ ] `main` is the last function and the file ends with `main "$@"`
- [ ] Every expansion is quoted and uses `"${var}"`; lists and flags are arrays
- [ ] `$()` not backticks; `[[ ]]` not `[ ]`; `(( ))` for arithmetic
- [ ] Errors go to STDERR and return values are checked
- [ ] 2 space indents, no tabs, lines of 80 characters or fewer
- [ ] No `eval`, aliases, pipes into `while`, or bare `*` globs
- [ ] ShellCheck passes (or the user is told to run it)
- [ ] Edits to an existing script follow that script's style first

## Common follow-up skills

- `posit-sys-admin` agent: install and maintenance scripts for Posit servers.
- `r-program`: R projects that keep helper scripts in `inst/scripts/`.
- `r-shinyelectron-pkg` and `py-shinyelectron-pkg`: build and CI scripts for desktop installers.
- `writing-style`: tutorials that show shell code in terminal chunks.
