# Karaoke — NVDA add-on

Search song lyrics online, read them in a window with a real menu bar, and
sing along with the karaoke mode that scrolls the text by the LRC timestamps
of the song. Lyrics can be cached for offline use and exported as a plain text
document.

This is an NVDA add-on (global plugin) built from the free-standing
lyrics/karaoke concept of a braille notepad application. All device-specific
code (braille keyboard handling, device UI toolkit, device paths) has been
removed and replaced by NVDA's wxPython GUI, NVDA's speech output and NVDA's
tool menu/gesture/settings integration.

* Add-on name: `karaoke`
* Version: 1.2.2
* Minimum NVDA version: 2024.1.0
* Licence: GPL v2 or later
* Repository: <https://github.com/fcnjd/nvda-karaoke>

## Features

* **Tools menu → Karaoke...** opens the window. No key combination is bound
  by default - assign one under Input gestures, category "Karaoke".
* **Search** online (LRCLIB) with a live suggestion list; cached songs are
  mixed in and marked `· offline`.
* **Two providers**, both key-less: the [lrcmux](https://lrcmux.dev)
  aggregator first (usually word-synchronised), [LRCLIB](https://lrclib.net)
  as the search list and fallback.
* **Karaoke mode**: the current line is highlighted and scrolled into view
  (`Ctrl+F5` start, `Ctrl+F6` stop, `Ctrl+F7` repeat line, `Ctrl+F8` read the
  current line, `Ctrl+F9` synchronize playback to the line at the cursor).
* **The cursor follows the song**: on every line change the cursor is moved to
  the line being sung, so a Braille display follows along - the counterpart of
  the b.note device's caret behaviour (the colour highlight alone is invisible
  on a display). Independent of automatic scrolling.
* **Re-sync on cursor movement**: moving the cursor to a *different* timed lyric
  line while karaoke plays aligns the clock to that line - the counterpart of
  the routing key on the b.note device. On by default; can be switched off in
  the Karaoke settings.
* Starting and stopping karaoke announce "Karaoke started." / "Karaoke stopped."
  as an NVDA message and in the status bar.
* **Smart Skip**: when the source gives a real line end, the next line is shown
  as soon as the previous one stops sounding. If that is at least 500 ms before
  the next line starts, it is prefixed with a `█` marker while it is being read
  ahead; the marker is display-only and never saved.
* **Offline cache**: every fetched song is stored as JSON and can be played
  back without any network access (File → Offline titles..., `Ctrl+O`).
* **Export**: File → Save as document... (`Ctrl+S`) writes the lyrics to
  `Documents/Karaoke/<artist> - <title>.txt`.
* **Settings panel** in NVDA's settings dialog, category "Karaoke": cache
  folder, speak the current line during playback, scroll automatically,
  synchronization on cursor movement and the timing offset (default −1000 ms,
  i.e. one second early; range −5000 … +5000 ms).
* Full English and German localisation.

## Layout

```
addon/globalPlugins/karaoke/
    __init__.py     GlobalPlugin: Tools menu item, gesture, settings panel
    window.py       wx.Frame with the File/Karaoke/Text menu bar, search
                    dialog, karaoke state machine, export
    providers.py    LRCLIB + lrcmux HTTP access
    store.py        JSON cache (offline library) and cache reset
    settings.py     config section and the NVDA settings panel
    core.py         pure logic: LRC parser, document builder, karaoke index,
                    cache keys, filename sanitising, search folding
addon/doc/{en,de}/readme.md
addon/locale/de/LC_MESSAGES/nvda.po
tests/              unit tests, GUI smoke test, live provider check
tools/              NVDA API checker, German catalogue generator
```

`core.py` deliberately imports neither NVDA nor wxPython, so it is fully
unit-tested on any machine.

## Building

Requires Python 3.10+, [SCons](https://scons.org) 4.10+, the GNU gettext
tools (`msgfmt`) and [Markdown](https://pypi.org/project/Markdown/):

```bash
python -m venv .venv && . .venv/bin/activate
pip install scons markdown

scons            # -> karaoke-1.2.0.nvda-addon
scons pot        # -> karaoke.pot (translation template)
```

Install the resulting `.nvda-addon` by opening it with NVDA running, or via
NVDA menu → Tools → Add-on store → Install from external file.

## Download and Add-on Store

Releases are published as GitHub release assets:

<https://github.com/fcnjd/nvda-karaoke/releases>

The add-on has **not** been submitted to the NV Access Add-on Store yet; see
[STORE_SUBMISSION.md](STORE_SUBMISSION.md) for the prepared submission and the
open prerequisites.

## Verifying

```bash
pytest tests/                              # pure logic (no NVDA needed)
python tests/live_providers.py             # real LRCLIB/lrcmux requests
xvfb-run -a /usr/bin/python3 tests/gui_smoke.py   # drives the wx GUI on Linux
python tools/check_nvda_api.py ~/nvda-src  # checks every NVDA symbol used
```

`tests/gui_smoke.py` needs wxPython and works on Linux with the distribution
package `python3-wxgtk4.0`; it stubs NVDA's API surface in
`tests/nvda_stub.py` and exercises the window, the menus, the karaoke state
machine, the cache, the search dialog and the settings panel.

## Compatibility

The add-on was verified **statically** against the official NVDA source at tag
`release-2026.3.1` (commit `08788e9`): all 15 NVDA APIs it uses were resolved
to their definitions in that release. `lastTestedNVDAVersion` in the manifest
reflects that static check.

It has **not** been executed inside NVDA: that needs Windows with NVDA, which
was not available in the build environment. The wxPython GUI was exercised
headlessly on Linux, which covers the layout and logic but not NVDA's
screen-reader integration (object navigation, speech, braille). See
`DELIVERY.md` for the manual test plan.
