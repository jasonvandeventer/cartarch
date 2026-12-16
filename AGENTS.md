# Cartarch contributor and automation instructions

## Mandatory pre-commit Ruff gate

Before committing any Python source, tests, migration, or Ruff configuration,
execute the repository-pinned Ruff version from requirements-dev.txt against
the complete proposed tree:

    ruff check .
    ruff format --check .

Both commands must exit zero. Fix failures and rerun both before committing.
Record the version, tree or diff identity, and results in the development
checkpoint. Never infer a pass from manual inspection, a previous commit's
CI, or mock tests. Do not disable, skip, or weaken the gate to obtain a pass.

Local checkout setup: install requirements-dev.txt and pre-commit in the
development environment, then run git config --local core.hooksPath .githooks.
The tracked pre-commit hook checks the staged tree and pinned Ruff version
before the existing pre-commit suite. Do not use --no-verify.

GitHub API commits bypass local hooks. Any automated contributor using that
route must first execute Ruff against the exact proposed tree in a real
checkout or equivalent isolated environment. If Ruff or that tree cannot
be accessed, stop Python/configuration commits and report the blocker.
CI remains a second, independent gate, not a substitute for preflight.
Pure documentation and shell-hook changes may be committed to establish
the gate without Python edits; validate those changes with appropriate
checks and disclose the limitation.

Production releases remain subject to separate explicit owner approval.
