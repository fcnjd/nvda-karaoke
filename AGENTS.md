# AGENTS.md — nvda-karaoke

NVDA add-on (global plugin). Read this before changing anything.

## Layout

```
addon/globalPlugins/karaoke/
    __init__.py     GlobalPlugin: Tools menu item, gesture (unassigned), settings panel
    window.py       wx.Frame with the File/Karaoke/Text menu bar, search dialog,
                    karaoke state machine, export
    providers.py    LRCLIB + lrcmux HTTP access
    store.py        JSON cache (offline library)
    settings.py     config section + NVDA settings panel
    core.py         pure logic: LRC parser, document builder, karaoke index,
                    cache keys, filename sanitising, search folding
addon/doc/{en,de}/readme.md      user documentation (shipped)
addon/locale/de/LC_MESSAGES/nvda.po   German catalogue
tests/                           tests (see below)
tools/                           helper scripts (NVDA API check, .po generator)
buildVars.py, sconstruct, site_scons/   NV Access AddonTemplate build
```

## Rules

* **`core.py` must stay free of NVDA and wxPython imports.** It is the only
  module that is unit-tested with plain Python. Anything that needs NVDA or wx
  belongs in `window.py`, `settings.py`, `providers.py` or `store.py`.
* **Indentation is tabs** (like the NVDA project). `ruff check` and
  `ruff format` are configured in `pyproject.toml` and must pass.
* **Translations:** every module with user-visible strings must call
  `addonHandler.initTranslation()` at the top, after the imports and **before**
  any module-level `_()` use. It installs `_` into the calling module's
  namespace — it does *not* touch `builtins`. Do not import `_` from another
  module.
* Mark translatable literals with a `# Translators: …` comment.
* Never claim compatibility with an NVDA release that has not been checked.

## Build

```bash
python -m venv .venv && . .venv/bin/activate
pip install scons markdown
scons            # -> karaoke-<version>.nvda-addon
scons pot        # -> karaoke.pot
```

## Tests — run all three, in this working directory

The virtualenv lives in the *main* checkout, not in every worktree, so call the
interpreter by absolute path:

```bash
# 1. pure logic (fast)
/home/ubuntu/karaoke-nvda/.venv/bin/python -m pytest tests/ -q

# 2. real wxPython GUI, headless (needs the distribution wxPython + Xvfb)
xvfb-run -a /usr/bin/python3 tests/gui_smoke.py

# 3. live providers (needs internet)
/home/ubuntu/karaoke-nvda/.venv/bin/python tests/live_providers.py

# 4. lint
/home/ubuntu/karaoke-nvda/.venv/bin/ruff check addon/ tests/ tools/ buildVars.py
```

`tests/gui_smoke.py` drives the real window with NVDA's API stubbed out
(`tests/nvda_stub.py`); it exits non-zero and prints `FAIL` lines when a check
fails. Treat it as the primary regression net for GUI work — extend it, do not
replace it.

If `msgfmt` is missing, install `gettext`; the build needs it for the German
catalogue.
