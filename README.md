# Office Beverage & Coffee Inventory Tracker

A self-hostable web app for a small group to manage its beverage stock, record consumption and work out what each person owes. See [SPEC.md](SPEC.md) for the scope and definition of done, and [specs/](specs/) for the individual features.

**Stack:** Django Ninja and SQLite in `backend/`, React with TypeScript in `frontend/`.

## Development workflow (from clean clone to first agent run)

You need Git, Python 3.12 or newer, Node.js 26.15.1 or newer, and Claude Code (see [versions](#tools-and-versions)), plus a Claude account.

1. Clone the repository:

   ```bash
   git clone git@github.com:kuhmuhh/BeverageInventoryTracker.git
   cd BeverageInventoryTracker
   ```

2. Create a virtual environment and install the Python packages:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r backend/requirements.txt
   ```

3. Check that the hooks work. All tests should pass:

   ```bash
   pytest tools/agent_hooks
   ```

4. Start Claude in Test-Writer mode. Sign in if asked, and accept the prompt to trust the folder, otherwise the allow rules are ignored:

   ```bash
   claude --strict-mcp-config --settings .claude/test-writer.json
   ```

5. Send a first prompt that changes nothing:

   ```text
   Explain what this project does and which files you may edit in this mode. Do not change any files.
   ```

6. Check that a lock holds. This edit should be refused:

   ```text
   Create backend/api/check.py containing: A = 1
   ```

7. After reviewing and committing the tests, start a separate Claude session in Code-Writer mode to implement the respective functionality (see the principle of test-driven development):

   ```bash
   claude --strict-mcp-config --settings .claude/code-writer.json
   ```

8. Start the Django development server locally to test the backend by hand or the frontend:

   ```bash
   python backend/manage.py runserver
   ```

9. Install the frontend dependencies and start the React development server:

   ```bash
   cd frontend
   node --version  # expected: 26.15.1
   npm --version   # expected: 11.21.3
   npm install
   npm run dev
   ```


## Two modes

By starting the agent in Test-Writer and Code-Writer mode the agent never edits both the code and the tests that judge it at the same time.

| Mode | Start with | May edit | Locked |
|---|---|---|---|
| Test-Writer | `claude --strict-mcp-config --settings .claude/test-writer.json` | `backend/tests/` | everything else in the project |
| Code-Writer | `claude --strict-mcp-config --settings .claude/code-writer.json` | application code | `backend/tests/`, `specs/`, `SPEC.md` |

For each feature, write the tests from the spec in Test-Writer mode, review and commit them, then implement in Code-Writer mode until they pass. Sessions started without `--settings` only get the shared rules.

## Run backend coverage checks and mutation testing

Run these commands from `backend/`.

Coverage for the tests, including the configured 85% coverage gate:

```bash
pytest --cov
```

Mutation testing:

```bash
mutmut run
mutmut results
```

## Permission plan

Shared rules are in [.claude/settings.json](.claude/settings.json). The modes add [test-writer.json](.claude/test-writer.json) and [code-writer.json](.claude/code-writer.json). Deny wins over ask, and ask wins over allow. Anything not listed follows Claude Code's defaults for the active permission mode.

### Allow

| Rule | Mode | Reason |
|---|---|---|
| `make test`, `make lint`, `pytest` | all | The agent needs quick feedback, and these are the project's own checks. |
| `ruff check`, `manage.py check` | all | They report problems in the backend without needing approval each time. |
| npm scripts `lint`, `typecheck`, `build` | all | They check the frontend. Only these named scripts are allowed, not every npm script. |
| File edits (`acceptEdits`) | Test-Writer, Code-Writer | Edits are easy to review and undo with Git, and the locks below still apply. |
| `manage.py makemigrations`, `migrate` | Code-Writer | Model changes need them, and they only affect the local SQLite database. |
| `mutmut run`, `results`, `show` | Test-Writer | They measure the tests on a copy of the code. |

### Ask

| Rule | Mode | Reason |
|---|---|---|
| `git push` | all | It publishes work to others, so a person decides. |
| `npm install`, `pip install` | all | Packages run third-party code and add dependencies. |
| Edit `pyproject.toml`, `Makefile`, `package.json`, TypeScript and Oxlint config | all | These files define the checks, so a change could quietly weaken them. Test-Writer mode locks them completely. |

### Deny

| Rule | Mode | Reason |
|---|---|---|
| Read or edit `.env` files | all | Credentials live there and must not enter the agent's context. |
| Edit `.claude/`, `tools/agent_hooks/` | all | The agent must not loosen its own rules. |
| Edit `package-lock.json`, `node_modules/` | all | npm generates them; manual edits could hide a changed dependency. |
| Edit `backend/tests/` | Code-Writer | The agent could make a failing test pass by weakening it. |
| Edit application code | Test-Writer | The agent could hide a bug or remove a mutant by changing the code. |
| Edit `specs/`, `SPEC.md` | Test-Writer, Code-Writer | Expected results come from the spec, so the agent must not change it to fit its work. |
| `mutmut apply` | Test-Writer | It writes a deliberate bug into the real code. |

**Known limit:** mode locks apply to Claude's file-edit tools. The shell guard blocks specific dangerous commands but does not detect arbitrary shell commands that write to locked files. Review `git status` after each session.

## Hooks

The guard and the gate call [tools/agent_hooks/hooks.py](tools/agent_hooks/hooks.py), which started as the course's lab kit script. The mode message is set directly in each mode's settings file.

| Hook | When it runs | What it does |
|---|---|---|
| Guard | before shell commands and file edits | Blocks specific dangerous commands, skip markers in tests, and file edits outside the current mode. |
| Gate | when the agent wants to stop, Code-Writer mode only | Runs `make lint` and `make test` if code changed. The agent gets up to three tries to fix failures. |
| Mode message | at session start, both modes | Tells the agent the rules of the current mode. |

The gate is inactive until the repository has a `Makefile`. The script also contains a lint hook from the lab kit, which we do not use.

## Tools and versions

These are the versions we use. All pinned backend Python packages are listed in [backend/requirements.txt](backend/requirements.txt).

| CLI | Version | Used for |
|---|---|---|
| Claude Code | 2.1.347 | the agent |
| Git | 2.54.0 | version control, and finding changed files for the gate |
| Python | 3.15.2 (and 3.12.0) | the hooks and the backend (3.12 or newer) |
| Django | 6.1.4 | the backend framework |
| Django Ninja | 1.8.0 | the backend API |
| pytest | 9.2.0 | testing the hooks |
| pytest-cov | 7.1.0 | test coverage and the coverage gate |
| pytest-django | 4.14.0 | testing Django code with pytest |
| Ruff | 0.17.7 | linting Python |
| mutmut | 3.10.0 | mutation testing, once there is code to test |
| Node.js | 26.15.1 | running the frontend development server and build |
| npm | 11.21.3 | installing frontend dependencies and running scripts |

Make appears in the rules but is not needed yet. Add its version here when it is used.

**MCP servers:** none. The repository configures no MCP servers, and `--strict-mcp-config` keeps servers from personal Claude accounts out of project sessions.

## Baseline and budget

We use Claude Code with the Claude Pro plan.
