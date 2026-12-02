#!/usr/bin/env python3
"""Headless smoke test for the wxPython part of the Karaoke add-on.

Run it with a real wxPython (here: the distribution one) under Xvfb::

    xvfb-run -a /usr/bin/python3 tests/gui_smoke.py

It drives the window, the karaoke state machine, the cache and the settings
panel with the NVDA API stubbed out, and exits non-zero if any check fails.
"""

import sys
import tempfile
import time
from pathlib import Path

import wx

HERE = Path(__file__).resolve().parent

results = []


def check(name, condition, detail=""):
	ok = bool(condition)
	results.append((name, ok))
	print(("PASS  " if ok else "FAIL  ") + name + ("" if ok or not detail else f"  -> {detail!r}"))
	return ok


def main():
	tmp = Path(tempfile.mkdtemp(prefix="karaoke-smoke-"))
	sys.path.insert(0, str(HERE))

	app = wx.App(False)  # noqa: F841 - must exist before any wx object

	import nvda_stub

	nvda_stub.install(config_path=str(tmp / "config"))
	main_frame = nvda_stub.create_main_frame()
	sys.path.insert(0, nvda_stub.addon_path())

	import config as nvda_config
	import gui
	from karaoke import GlobalPlugin, core, providers, settings, store
	from karaoke.window import KaraokeFrame, SearchDialog

	# -- plugin registration ----------------------------------------------
	plugin = GlobalPlugin()
	check("configuration section registered", "karaoke" in nvda_config.conf.spec)
	check("Tools menu item created", plugin._toolsMenuItem is not None)
	check(
		"settings panel registered",
		settings.KaraokeSettingsPanel in gui.settingsDialogs.NVDASettingsDialog.categoryClasses,
	)
	check("gesture script present", hasattr(plugin, "script_openKaraoke"))
	metadata = getattr(plugin.script_openKaraoke, "__script_metadata__", None) or {}
	check(
		"no key combination is bound by default",
		"gesture" not in metadata,
		str(metadata),
	)
	import karaoke.window as karaoke_window

	check(
		"gettext translation installed in every module",
		callable(karaoke_window._) and callable(settings._),
	)

	# -- window and menu bar ----------------------------------------------
	frame = KaraokeFrame(main_frame)
	menu_bar = frame.GetMenuBar()
	menu_labels = [menu_bar.GetMenuLabelText(i) for i in range(menu_bar.GetMenuCount())]
	check("menu bar has File/Karaoke/Text", menu_labels == ["File", "Karaoke", "Text"], menu_labels)
	karaoke_menu = menu_bar.GetMenu(1)
	karaoke_labels = [item.GetItemLabelText() for item in karaoke_menu.GetMenuItems() if not item.IsSeparator()]
	check(
		"karaoke menu items",
		"Start" in karaoke_labels and "Read current line" in karaoke_labels and "Text later (+0.5 s)" in karaoke_labels,
		karaoke_labels,
	)
	check("text area is read-only", not frame.text.IsEditable())
	check("text area accessible name", frame.text.GetName() == "Lyrics", frame.text.GetName())

	# -- displaying a document --------------------------------------------
	record = {"title": "Test Song", "artist": "Test Artist", "album": "Test Album", "duration": 95}
	result = {
		"source": "LRCLIB (synchronised)",
		"title": "Test Song",
		"artist": "Test Artist",
		"album": "Test Album",
		"duration": 95,
		"lines": core.parse_lrc("[00:12.00]Line one\n[00:15.30]Line two\n[00:20.00]Line three\n"),
	}
	frame._displayResult(record, result)
	text = frame.text.GetValue()
	check("header contains title", "Test Song" in text)
	check("header contains source", "Source: LRCLIB (synchronised)" in text)
	check("all lines displayed", len(text.splitlines()) == len(frame._doc_lines) == 8, len(text.splitlines()))
	check("karaoke map built", len(frame._karaoke_map) == 3, frame._karaoke_map)

	bounds = frame._lineBounds(5)
	check(
		"line bounds map to the right lyric line",
		bounds is not None and frame.text.GetRange(bounds[0], bounds[1]) == "Line one",
		None if bounds is None else frame.text.GetRange(bounds[0], bounds[1]),
	)

	# -- karaoke state machine ---------------------------------------------
	frame._startKaraoke()
	check("karaoke timer running", frame._timer.IsRunning())
	frame._karaoke_start = time.monotonic() - 15.4
	frame._karaoke_index = -2  # force a state change
	frame._onTimer(None)
	check("karaoke advanced to the second line", frame._karaoke_index == 1, frame._karaoke_index)
	check("highlighted the matching paragraph", frame._highlighted_line == frame._karaoke_map[1]["line"])

	frame._onKaraokeRepeatCommand(None)
	check("repeat line steps back", frame._karaoke_index == 0, frame._karaoke_index)

	nvda_stub.spoken.clear()
	frame._onKaraokeReadLineCommand(None)
	check("read current line speaks it", "Line one" in nvda_stub.spoken, nvda_stub.spoken)

	offset = frame._offset_ms
	frame._onKaraokeEarlierCommand(None)
	check("text earlier subtracts 500 ms", frame._offset_ms == offset - 500, frame._offset_ms)
	frame._onKaraokeLaterCommand(None)
	check("text later adds 500 ms", frame._offset_ms == offset, frame._offset_ms)
	frame._onKaraokeResetOffsetCommand(None)
	check("offset reset", frame._offset_ms == 0)

	frame._onToggleSpeakCommand(None)
	check("voice during playback toggled", frame._karaoke_speak is True and frame._speakMenuItem.IsChecked())
	frame._onToggleScrollCommand(None)
	check("scrolling toggled", frame._scroll_during_playback is False and not frame._scrollMenuItem.IsChecked())
	frame._onToggleScrollCommand(None)
	frame._onToggleSpeakCommand(None)

	frame._onKaraokeStopCommand(None)
	check("karaoke stopped", not frame._karaoke_active and not frame._timer.IsRunning())
	check("highlight cleared", frame._highlighted_line is None)

	# -- find / go to line --------------------------------------------------
	frame._find_text = "Line two"
	frame._findNext()
	check("find selects the match", frame.text.GetStringSelection() == "Line two", frame.text.GetStringSelection())
	frame._find_text = "does not exist"
	nvda_stub.spoken.clear()
	frame._findNext()
	check("find reports a miss", any("not found" in message for message in nvda_stub.spoken), nvda_stub.spoken)

	# -- saving ------------------------------------------------------------
	out_dir = tmp / "docs"
	out_dir.mkdir()
	frame._documentsFolder = lambda: str(out_dir)
	frame._onSaveDocumentCommand(None)
	files = sorted(p.name for p in out_dir.iterdir())
	check("document written", len(files) == 1 and files[0].endswith(".txt"), files)
	if files:
		content = (out_dir / files[0]).read_text(encoding="utf-8")
		check("document contains every line", "Line three" in content and content.startswith("Test Song"))

	# -- cache -------------------------------------------------------------
	cache_dir = tmp / "cache"
	settings.conf()["cacheDirectory"] = str(cache_dir)
	check("cache save works", store.save(record, result))
	check("cache file count", store.file_count() == 1)
	index = store.load_index()
	check("cache index marks entries offline", len(index) == 1 and index[0]["from_cache"] is True)
	check("cache load returns lyrics", (store.load(record) or {}).get("title") == "Test Song")
	check("cache lookup by artist", len(store.cache_hits("test artist")) == 1)
	check("cache lookup is accent/punctuation insensitive", len(store.cache_hits("testartist")) == 1)
	check("cache lookup finds nothing for a stranger", len(store.cache_hits("nirvana")) == 0)

	# -- search dialog (without the modal loop) ----------------------------
	dialog = SearchDialog(frame, lambda rec: None)
	dialog._last_query = "a"
	dialog._applyResults("a", [{"artist": "A", "title": "T", "album": "", "duration": 95}])
	check("suggestion list populated", dialog.suggestionsList.GetCount() == 1)
	check("suggestion label shows the count", "(1)" in dialog.suggestionsLabel.GetLabel(), dialog.suggestionsLabel.GetLabel())
	resolved = dialog._resolveRecord()
	check("dialog resolves the selected record", resolved is not None and resolved["title"] == "T", resolved)
	dialog.Destroy()

	dialog = SearchDialog(frame, lambda rec: None)
	dialog.queryField.SetValue("Mendes - Senorita")
	dialog._last_query = None
	resolved = dialog._resolveRecord()
	check(
		"dialog splits a typed 'artist - title'",
		resolved == {"title": "Senorita", "artist": "Mendes", "album": "", "duration": None},
		resolved,
	)
	dialog.Destroy()

	# -- cache reset confirmation -----------------------------------------
	nvda_stub.message_box_answers.append(wx.YES)
	nvda_stub.spoken.clear()
	frame._onResetCacheCommand(None)
	check("cache reset asked for confirmation", any("Delete all 1" in message for message in nvda_stub.message_boxes))
	check("cache reset deleted the entry", store.file_count() == 0)

	# -- settings panel ----------------------------------------------------
	panel = settings.KaraokeSettingsPanel(frame)
	check("settings panel title", panel.title == "Karaoke", panel.title)
	panel.cacheDirectoryEdit.SetValue(str(tmp / "chosen"))
	panel.speakCheckBox.SetValue(True)
	panel.scrollCheckBox.SetValue(False)
	panel.offsetSpin.SetValue(250)
	panel.onSave()
	check(
		"settings panel saved the values",
		settings.conf()["cacheDirectory"] == str(tmp / "chosen")
		and settings.conf()["speakDuringPlayback"] is True
		and settings.conf()["scrollDuringPlayback"] is False
		and settings.conf()["offsetMs"] == 250,
		dict(settings.conf()),
	)

	# -- providers surface -------------------------------------------------
	check("providers exposes search/fetch", callable(providers.search) and callable(providers.fetch_online))

	# -- shutdown ----------------------------------------------------------
	plugin.terminate()
	check("Tools menu item removed", plugin._toolsMenuItem is None)
	check(
		"settings panel unregistered",
		settings.KaraokeSettingsPanel not in gui.settingsDialogs.NVDASettingsDialog.categoryClasses,
	)
	check("configuration section unregistered", "karaoke" not in nvda_config.conf.spec)

	frame.destroy()
	main_frame.Destroy()

	failed = [name for name, ok in results if not ok]
	print()
	print(f"{len(results) - len(failed)}/{len(results)} checks passed")
	if failed:
		print("failed checks:")
		for name in failed:
			print("  - " + name)
	return 1 if failed else 0


if __name__ == "__main__":
	sys.exit(main())
