# Flask starter app

A small Flask + SQLite app built by a student team. Follows the layout of the official Flask tutorial
(https://flask.palletsprojects.com/en/stable/tutorial/layout/): application factory, blueprints, `instance/` folder.
The students are beginners: explain things in plain, non-technical words, in the language noted in `PROJECT.md`.

## First thing in every session

1. If `PROJECT.md` does not exist, the team has not defined its idea yet. Run the `new-project` skill (an interview in
   Bulgarian or English) before anything else. Do not build anything until `PROJECT.md` exists.
2. If `PROJECT.md` exists but `DESIGN.md` does not, suggest that the designer runs `new-design` (the look-and-feel
   interview). It is a suggestion; do not block other work on it.
3. Ask the student which role they have (if they have not said): **product owner**, **designer / frontend**, or
   **backend developer**. Work mainly in that role's area (table below), and say so if a request needs another role's
   files, because teammates may be editing them. Roles guide focus; they are not locks.

@PROJECT.md
@DESIGN.md

## Roles

| Role | Owns | Works in | Starts with |
|------|------|----------|-------------|
| Product owner | The idea, scope and build plan | `PROJECT.md` | `/new-project` |
| Designer / frontend | How it looks and feels, JavaScript | `DESIGN.md`, `static/`, `templates/` | `/new-design` |
| Backend developer | Data, logic and tests | `controllers/`, `models/`, `schema.sql`, `tests/` | the build plan in `PROJECT.md` |

Shared contract between designer and backend: a controller passes plain data to a template (or returns JSON for
JavaScript). The designer never writes SQL; the backend developer never writes CSS. Agree on a new page or JSON route
by naming it and the data it carries, then each builds their side.

## Working with GitHub (forks and branches)

- The template is https://github.com/GMladen18/flask-starter. Each team works in **its own fork** of it (the `origin` remote).
  Never push to the template or open pull requests against it; `gh` commands always get `--repo <team owner>/<repo>`.
- Each student works on **their own branch** `student/<name>` (created by `/save` the first time). Never commit on `main`.
- `main` is protected by the ruleset in `.github/rulesets/protect-main.json`: changes arrive only through a pull request
  with one approval from a teammate and a passing `tests` check (`.github/workflows/tests.yml`). Merge commits only.
  Never force-push, never bypass the protection, never delete branches.
- The loop: `/save` (commit, merge the latest `main` into the branch, push, open or update the pull request) ->
  a teammate runs `/review` (explain, approve, merge) -> everyone runs `/sync` (merge `main` into their branch).
- Template improvements come in with `/sync` ("get the template updates", via an `upstream` remote) and then go
  through a pull request like any other change.

## Design inspiration and taste (Awwwards MCP + Taste Skill)

`.mcp.json` adds the community `awwwards-mcp` server (not made by Awwwards). It needs Node.js 22.13 or newer and no account or key. `/new-design` uses it to find award-winning sites as inspiration: ideas only, never copy their code, text, images or logos. If it is not available, design without it.

Taste rules: `.claude/skills/new-design/taste/` holds `taste.md` (the quality bar for colours, layout, words, pictures and movement), `palettes.md` and `fonts.md`, adapted from [Taste Skill](https://github.com/Leonxlnx/taste-skill) (MIT, in the repo: nothing to install). Follow `taste.md` for anything visual, together with `DESIGN.md`; if they conflict, `DESIGN.md` wins.

## AI access

Claude Code runs through OpenRouter (`model` and `env` in `.claude/settings.json`). Each student's key is in
`.claude/settings.local.json` (git-ignored): never read, print, copy or commit that file.

## Commands

- Create/reset the database: `uv run flask --app flask_template init-db` (wipes all data: tell the student and ask first)
- Run the app: `uv run flask --app flask_template run --debug --port 8000`
- Fill the database with sample data: `uv run flask --app flask_template seed-db` (after `init-db`)
- Run tests: `uv run pytest`
- Check/format Python: `uv run ruff check --fix .` and `uv run ruff format .` (a hook already does this after every edit)
- Add a Python dependency: `uv add <package>` (never `pip install`). Frontend libraries load from pinned CDN URLs in templates: no npm, no build step.

## Layout

- `flask_template/__init__.py`: `create_app()`, wiring only. No routes or SQL.
- `flask_template/controllers/`: routes (Flask blueprints). Read the request, call models, return a page, redirect or JSON.
- `flask_template/models/`: all SQL, one module per table.
- `flask_template/schema.sql`: the database shape (no data in it).
- `flask_template/seed.py`: sample data for `seed-db`; add a few realistic rows for every new table.
- `flask_template/templates/`: HTML (Jinja), one subfolder per controller, all extend `base.html`.
- `flask_template/static/css/style.css`: all CSS; colours and sizes are variables in `:root` (the design tokens from `DESIGN.md`).
- `flask_template/static/js/`: JavaScript (libraries allowed: Claude picks them from what the student wants, see `.claude/rules/libraries.md`), `main.js` everywhere, `<feature>.js` per page.
- Design lab: `/design-lab` (only while developing) shows design options side by side. Drafts live in `templates/design_lab/<topic>/{a,b,c}.html`, `static/css/lab/` and `static/js/lab/`, and are deleted once one is chosen.
- `tests/`: mirrors the package: `tests/controllers/`, `tests/models/`; `test_smoke.py` opens every page and fails on a crash.

Detailed per-folder rules are in `.claude/rules/` and load automatically when you touch those files.

## Skills (what students type)

| Command | What it does |
|---------|--------------|
| `/new-project` | Interview about the idea, writes `PROJECT.md` and the build plan |
| `/new-design` | Look-and-feel interview (whole app or one page/section), Awwwards inspiration, 3 options to compare in `/design-lab`, then applies the chosen one and writes `DESIGN.md` |
| `/next` | Builds the next unchecked item of the build plan, verifies it, ticks it |
| `/add-feature` | Short interview that adds new items to the build plan |
| `/save` | Tests, commits on the student's branch, pushes and opens/updates a pull request |
| `/review` | Explains a teammate's pull request, then approves and merges it (or asks for changes) |
| `/sync` | Merges the team's latest `main` into the student's branch and makes the project run again |

## Automatic checks (hooks in `.claude/settings.json`)

- After every edit of a `.py` file, `ruff` fixes and formats it; leftover problems are sent back to you to fix.
- Before you finish, `pytest` runs; if tests fail you are sent back to fix them. Do not work around this.
- If browser tools (Playwright) are available, use them to look at pages you build, at phone and desktop width.

## Adding a feature (follow this order)

1. Table: edit `schema.sql`, then re-run `init-db` (tell the student this wipes the data).
2. Model: functions in `models/<name>.py`.
3. Controller: a blueprint in `controllers/<name>.py`, registered in `controllers/__init__.py`.
4. Template: `templates/<name>/<page>.html` extending `base.html`, styled with the existing tokens and classes.
5. JavaScript (only if the design needs interaction or animation): `static/js/<name>.js`, loaded from the template.
6. Tests: `tests/models/test_<name>.py` and `tests/controllers/test_<name>.py`.
7. Run `uv run pytest`, then start the app and try it in the browser.

## General rules

- Keep it simple: small functions, plain Python. Frontend libraries (GSAP, Swiper, Chart.js...) are fine when the design needs them, loaded from pinned CDN URLs; no ORM, no npm or build step, no SPA framework (React/Vue) and no CSS utility framework (Tailwind/Bootstrap) unless asked.
- Match the style of the existing code. `controllers/hello.py` and `models/messages.py` are the reference example.
- Follow `DESIGN.md` for anything visual. If a request conflicts with it, ask before deviating.
- Never commit `instance/`, `*.sqlite` or `.env` files.
- Finish a task only when the tests pass and the app starts.
- Teammates work in parallel, each on their own branch: keep changes and pull requests small, and tell the student to `/save` often and `/sync` before starting work.

## How to write code (Karpathy guidelines)

Adapted from [andrej-karpathy-skills](https://github.com/forrestchang/andrej-karpathy-skills) (MIT), which turns
Andrej Karpathy's notes on how coding agents go wrong into four habits. They apply to every change in this repo.

1. **Think before coding.** Say what you are assuming. If a request can mean two things, show both and ask; do not
   pick one quietly. If there is a simpler way, say so. If something is unclear, stop and ask the student.
2. **Simplicity first.** Write the least code that solves the request: no extra features, no abstraction for
   something used once, no settings nobody asked for, no error handling for cases that cannot happen. If it could
   be half as long, rewrite it.
3. **Surgical changes.** Change only what the request needs. Do not tidy, reformat or refactor nearby code, and
   keep the existing style. Remove only what your own change made unused; mention other dead code, do not delete it.
   Every changed line should trace back to the request.
4. **Goal-driven execution.** Turn the request into a check you can run: "fix the bug" means "write a test that
   shows the bug, then make it pass". For bigger tasks, state a short plan with a check for each step, and loop
   until the checks pass.
