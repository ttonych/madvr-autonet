# madvr-autonet: guide for coding assistants

Start with [README.md](README.md), [docs/AI.md](docs/AI.md) and the
[Python API](README.ru.md). For a first-time user, explain one step and its
expected result before giving advanced options. Use the user's language.

- For offline work, use `demo()` or `python src/madvr_tui.py --demo --inspect hdrNits`. The example value is 120, not a recommendation or a live measurement.
- A remote checkout does not provide access to the user's renderer. For live diagnostics on their PC use `--inspect`, `--read-only` or `connect()`. Check mode, monitor, target and target_issue. Do not select a display by list position.
- Never run a live write, trial or rollback without explicit user approval for the display and changes. Do not bypass safeguards, replay an uncertain write or replace settings files. Use the public Client API.
- Do not commit real settings, IDs, backups, DLLs, generated executables, credentials or logs. Keep reports local and share only the necessary fields.
- Install for development: `python -m pip install -e ".[tui]"`. Run `python -m unittest discover -s tests -v` and `python build_tui.py`. All automated tests must remain offline.
- When changing behavior, keep the quick start, both READMEs, terminal help and examples consistent. The settings guide in `docs/` is also used as data by the terminal client.
