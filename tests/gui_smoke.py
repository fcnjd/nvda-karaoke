#!/usr/bin/env python3
"""Headless smoke test for the wxPython part of the Karaoke add-on.

Run it with a real wxPython (here: the distribution one) under Xvfb::

    xvfb-run -a /usr/bin/python3 tests/gui_smoke.py

It drives the window, the karaoke state machine, the cache and the settings
panel with the NVDA API stubbed out, and exits non-zero if any check fails.
"""

import sys
import tempfile
import threading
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
	# Realise the window before driving its text control: on wxGTK, styling or
	# re-filling a text view that was never shown corrupts the GTK text buffer
	# and the process dies later in an unrelated call. In NVDA the window is
	# always shown before karaoke runs, so this mirrors real use.
	frame.Show()
	wx.YieldIfNeeded()
	menu_bar = frame.GetMenuBar()
	menu_labels = [menu_bar.GetMenuLabelText(i) for i in range(menu_bar.GetMenuCount())]
	check("menu bar has File/Karaoke/Text", menu_labels == ["File", "Karaoke", "Text"], menu_labels)
	karaoke_menu = menu_bar.GetMenu(1)
	karaoke_labels = [
		item.GetItemLabelText() for item in karaoke_menu.GetMenuItems() if not item.IsSeparator()
	]
	check(
		"karaoke menu items",
		"Start" in karaoke_labels
		and "Read current line" in karaoke_labels
		and "Synchronize to current line" in karaoke_labels
		and not any(
			"Text later" in label or "Text earlier" in label or "Reset timing offset" in label
			for label in karaoke_labels
		),
		karaoke_labels,
	)
	check(
		"default lead and limits",
		settings.confspec["offsetMs"] == "integer(default=-1000, min=-5000, max=5000)"
		and frame._offset_ms == -1000,
	)
	check(
		"cursor resync enabled by default", settings.confspec["resyncOnCursorMove"] == "boolean(default=True)"
	)
	check(
		"Smart Skip enabled in config by default", settings.confspec["smartSkip"] == "boolean(default=True)"
	)
	check("text area is read-only", not frame.text.IsEditable())
	check("Smart Skip enabled by default", frame._smart_skip)
	check(
		"Smart Skip has no menu item",
		not hasattr(frame, "_smartSkipMenuItem")
		and all("Smart Skip" not in label for label in karaoke_labels),
		karaoke_labels,
	)
	check(
		"voice during playback has no menu item",
		not hasattr(frame, "_speakMenuItem")
		and all("Voice during playback" not in label for label in karaoke_labels),
		karaoke_labels,
	)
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
	nvda_stub.spoken.clear()
	frame._startKaraoke()
	check("karaoke timer running", frame._timer.IsRunning())
	check(
		"start announced once in speech and status",
		nvda_stub.spoken.count("Karaoke started.") == 1
		and frame.GetStatusBar().GetStatusText() == "Karaoke started.",
		nvda_stub.spoken,
	)
	frame._karaoke_start = time.monotonic() - 15.4
	frame._karaoke_index = -2  # force a state change
	frame._onTimer(None)
	check("karaoke advanced to the second line", frame._karaoke_index == 1, frame._karaoke_index)
	check("highlighted the matching paragraph", frame._highlighted_line == frame._karaoke_map[1]["line"])
	check(
		"caret follows current lyric line",
		frame.text.GetInsertionPoint() == frame._lineBounds(frame._karaoke_map[1]["line"])[0],
		frame.text.GetInsertionPoint(),
	)
	clock_after_follow = frame._karaoke_start
	frame._onTimer(None)
	check("own caret move does not resync clock", frame._karaoke_start == clock_after_follow)

	# A routing key inside the line that is playing must not restart it -
	# only pointing at a different line re-syncs, as in the reference.
	line_start = frame._lineBounds(frame._karaoke_map[1]["line"])[0]
	frame.text.SetInsertionPoint(line_start + 3)
	clock_inside_line = frame._karaoke_start
	frame._onTimer(None)
	check(
		"pointer inside the running line does not restart it",
		frame._karaoke_start == clock_inside_line,
		frame._karaoke_index,
	)

	frame._onKaraokeRepeatCommand(None)
	check("repeat line steps back", frame._karaoke_index == 0, frame._karaoke_index)

	nvda_stub.spoken.clear()
	frame._onKaraokeReadLineCommand(None)
	check("read current line speaks it", "Line one" in nvda_stub.spoken, nvda_stub.spoken)

	frame.text.SetInsertionPoint(frame._lineBounds(7)[0])
	frame._onTimer(None)
	check("cursor move selects timed line", frame._karaoke_index == 2 and frame._highlighted_line == 7)
	check(
		"cursor move aligns clock",
		abs((time.monotonic() - frame._karaoke_start) * 1000 - (20000 + frame._offset_ms)) < 100,
	)
	clock_before_untimed = frame._karaoke_start
	frame.text.SetInsertionPoint(0)
	frame._onTimer(None)
	check("cursor move ignores untimed header", frame._karaoke_start == clock_before_untimed)

	settings.conf()["resyncOnCursorMove"] = False
	frame._stopKaraoke()
	frame._startKaraoke()
	check("cursor resync setting re-read on start", frame._resync_on_cursor_move is False)
	frame.text.SetInsertionPoint(frame._lineBounds(7)[0])
	clock_before_disabled = frame._karaoke_start
	frame._onTimer(None)
	check("disabled cursor resync leaves clock alone", frame._karaoke_start == clock_before_disabled)
	settings.conf()["resyncOnCursorMove"] = True
	frame._stopKaraoke()
	frame._startKaraoke()
	check("cursor resync re-enabled on start", frame._resync_on_cursor_move is True)

	frame.text.SetInsertionPoint(frame._lineBounds(7)[0])
	frame._onKaraokeSynchronizeCommand(None)
	check("resync selects cursor line", frame._karaoke_index == 2 and frame._highlighted_line == 7)
	check(
		"resync aligns clock",
		abs((time.monotonic() - frame._karaoke_start) * 1000 - (20000 + frame._offset_ms)) < 100,
	)
	frame._onTimer(None)
	check("resync timer remains on cursor line", frame._karaoke_index == 2)
	frame.text.SetInsertionPoint(0)
	frame._onKaraokeSynchronizeCommand(None)
	check("resync ignores untimed header", frame._karaoke_index == 2)
	frame._karaoke_speak = True
	nvda_stub.spoken.clear()
	frame.text.SetInsertionPoint(frame._lineBounds(6)[0])
	frame._onKaraokeSynchronizeCommand(None)
	check("resync speaks when enabled", "Synchronized." in nvda_stub.spoken)
	frame._karaoke_speak = False
	# ... and it must stay silent while voice output is off, for the
	# cursor-move path as well as the explicit command.
	nvda_stub.spoken.clear()
	frame.text.SetInsertionPoint(frame._lineBounds(5)[0])
	frame._onTimer(None)
	check("cursor resync is silent while voice is off", not nvda_stub.spoken, nvda_stub.spoken)

	frame._karaoke_speak = True
	nvda_stub.spoken.clear()
	frame._onKaraokeStopCommand(None)
	check("karaoke stopped", not frame._karaoke_active and not frame._timer.IsRunning())
	check(
		"stop announced once without extra speech",
		nvda_stub.spoken == ["Karaoke stopped."]
		and frame.GetStatusBar().GetStatusText() == "Karaoke stopped.",
		nvda_stub.spoken,
	)
	nvda_stub.spoken.clear()
	frame._stopKaraoke()
	check("stop without playback is silent", not nvda_stub.spoken, nvda_stub.spoken)
	frame._karaoke_speak = False
	check("highlight cleared", frame._highlighted_line is None)
	frame.text.SetInsertionPoint(frame._lineBounds(5)[0])
	clock_before_stopped = frame._karaoke_start
	frame._onTimer(None)
	check("cursor move ignores stopped karaoke", frame._karaoke_start == clock_before_stopped)
	frame._onKaraokeSynchronizeCommand(None)
	check("resync ignores stopped karaoke", frame._karaoke_index == -1)

	# The offset lives in NVDA's settings; a change there must reach the next
	# karaoke run even though the window object survives the settings dialog.
	settings.conf()["offsetMs"] = 1500
	frame._startKaraoke()
	check("offset re-read when karaoke starts", frame._offset_ms == 1500, frame._offset_ms)
	frame._onKaraokeStopCommand(None)
	settings.conf()["offsetMs"] = -1000
	initial_speak = settings.conf().get("speakDuringPlayback", False)
	settings.conf()["speakDuringPlayback"] = True
	frame._startKaraoke()
	check("voice during playback re-read on start", frame._karaoke_speak is True)
	frame._stopKaraoke()
	settings.conf()["speakDuringPlayback"] = initial_speak
	# Leave no trace for the checks that follow.
	frame._karaoke_speak = bool(initial_speak)

	# A real end gives a gap in which the next line is displayed early.
	gap_result = dict(
		result,
		lines=core.normalize_lines(
			[
				{"text": "Line one", "start": 1000, "end": 1500},
				{"text": "Line two", "start": 3000, "end": None},
			]
		),
	)
	frame._displayResult(record, gap_result)
	frame.text.SetInsertionPoint(frame._lineBounds(6)[0])
	frame._startKaraoke()
	frame._karaoke_start = time.monotonic() - (1500 + frame._offset_ms) / 1000
	clock_before_marker = frame._karaoke_start
	frame._onTimer(None)
	check("read-ahead marker shown", frame.text.GetLineText(6).startswith("█ Line two"))
	frame._onTimer(None)
	check("marker restoration does not resync", frame._karaoke_start == clock_before_marker)
	check("marker absent from document", frame._doc_lines[6] == "Line two")
	marker_dir = tmp / "marker_doc"
	marker_dir.mkdir()
	frame._documentsFolder = lambda: str(marker_dir)
	frame._onSaveDocumentCommand(None)
	marker_files = list(marker_dir.iterdir())
	check(
		"saved document omits marker",
		bool(marker_files) and all("█" not in path.read_text(encoding="utf-8") for path in marker_files),
	)
	check("marker keeps highlight", frame._highlighted_line == 6)
	check("marker keeps cursor paragraph", frame._textPosition(frame.text.GetInsertionPoint())[0] == 6)
	frame._karaoke_start = time.monotonic() - (2501 + frame._offset_ms) / 1000
	frame._onTimer(None)
	check("marker removed below 500 ms", frame.text.GetLineText(6) == "Line two")
	frame._karaoke_start = time.monotonic() - (2499 + frame._offset_ms) / 1000
	frame._onTimer(None)
	check("marker shown over 500 ms", frame.text.GetLineText(6).startswith("█ Line two"))
	frame._karaoke_start = time.monotonic() - (3000 + frame._offset_ms) / 1000
	frame._onTimer(None)
	check("marker removed at line start", frame.text.GetLineText(6) == "Line two")
	frame._karaoke_start = time.monotonic() - (1500 + frame._offset_ms) / 1000
	frame._onTimer(None)
	frame._stopKaraoke()
	check("marker removed on stop", frame.text.GetLineText(6) == "Line two")
	# Smart Skip is selected in settings and re-read on the next start.
	settings.conf()["smartSkip"] = False
	frame._startKaraoke()
	check("Smart Skip off re-read on start", frame._smart_skip is False)
	frame._karaoke_start = time.monotonic() - (1500 + frame._offset_ms) / 1000
	frame._onTimer(None)
	check(
		"Smart Skip off waits for own start without marker",
		frame._karaoke_index == 0 and frame.text.GetLineText(6) == "Line two",
	)
	frame._karaoke_start = time.monotonic() - (3000 + frame._offset_ms) / 1000
	frame._onTimer(None)
	check("Smart Skip off advances at own start", frame._karaoke_index == 1)
	frame._stopKaraoke()
	settings.conf()["smartSkip"] = True
	frame._startKaraoke()
	check("Smart Skip on re-read on start", frame._smart_skip is True)
	frame._karaoke_start = time.monotonic() - (1500 + frame._offset_ms) / 1000
	frame._onTimer(None)
	check("Smart Skip on advances at previous end", frame._karaoke_index == 1)
	check("read-ahead marker appears", frame.text.GetLineText(6).startswith("█ Line two"))
	check(
		"cursor sits on the marked lyric line",
		frame.text.GetInsertionPoint() == frame.text.XYToPosition(2, 6),
	)
	frame._stopKaraoke()
	frame._displayResult(record, result)

	# -- find / go to line --------------------------------------------------
	frame._find_text = "Line two"
	frame._findNext()
	check(
		"find selects the match",
		frame.text.GetStringSelection() == "Line two",
		frame.text.GetStringSelection(),
	)
	frame._find_text = "does not exist"
	nvda_stub.spoken.clear()
	frame._findNext()
	check(
		"find reports a miss", any("not found" in message for message in nvda_stub.spoken), nvda_stub.spoken
	)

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
	check("search field is an editable combo box", isinstance(dialog.queryField, wx.ComboBox))
	check("dialog keeps a usable size", dialog.GetSize().width >= 420 and dialog.GetSize().height >= 280)
	frame.Show()
	dialog.Show()
	wx.YieldIfNeeded()
	check("search field gets focus", wx.Window.FindFocus() is dialog.queryField)
	# Requirement 2 (Up/Down navigation) remains unverified: wxGTK does not
	# change a closed editable combo's selection for synthetic arrow keys.
	# wxTE_PROCESS_ENTER on wx.ComboBox is also Windows-only.
	nvda_stub.spoken.clear()
	dialog._onTimer(None)
	check("empty search keeps initial status", dialog.suggestionsLabel.GetLabel() == "No search yet.")
	check("empty search is not announced", not nvda_stub.spoken)
	dialog._last_query = "a"
	dialog._typed_query = "a"
	dialog._applyResults(
		"a", [{"artist": "A", "title": "T", "album": "", "duration": 95}], dialog._generation
	)
	check("suggestion combo populated", dialog.queryField.GetCount() == 1)
	check(
		"result count is spoken and shown",
		any("suggestion" in message for message in nvda_stub.spoken)
		and dialog.suggestionsLabel.GetLabel() == "1 suggestion",
		(nvda_stub.spoken, dialog.suggestionsLabel.GetLabel()),
	)
	resolved = dialog._resolveRecord()
	check(
		"Enter without selection resolves best match",
		resolved is not None and resolved["title"] == "T",
		resolved,
	)
	dialog.queryField.SetSelection(0)
	dialog._applyResults(
		"a",
		[
			{"artist": "A", "title": "T", "album": "", "duration": 95},
			{"artist": "A", "title": "Another", "album": "", "duration": 95},
		],
		dialog._generation,
	)
	check("new results refresh selected combo", dialog.queryField.GetCount() == 2)
	check("selected suggestion survives refresh", dialog._resolveRecord()["title"] == "T")
	dialog.queryField.SetValue("senorita 2019")
	dialog._last_query = "senorita 2019"
	dialog._applyResults(
		"senorita 2019",
		[{"artist": "Shawn Mendes", "title": "Senorita", "album": "", "duration": 191}],
		dialog._generation,
	)
	check("provider qualifier result remains visible", dialog.queryField.GetCount() == 1)
	check(
		"count is persistent without interrupting typing",
		dialog.suggestionsLabel.GetLabel() == "1 suggestion",
	)
	nvda_stub.spoken.clear()
	dialog._updateChoices()
	check(
		"refreshing the list alone announces nothing",
		not nvda_stub.spoken,
		nvda_stub.spoken,
	)
	dialog.queryField.SetSelection(0)
	dialog._applyResults(
		"senorita 2019",
		[{"artist": "Another", "title": "Song", "album": "", "duration": 191}],
		dialog._generation,
	)
	check("lost selection restores typed text", dialog.queryField.GetValue() == "senorita 2019")
	dialog.queryField.SetValue("senorita")
	dialog.queryField.SetInsertionPoint(3)
	dialog._last_query = "senorita"
	dialog._applyResults(
		"senorita", [{"artist": "A", "title": "Senorita", "album": "", "duration": 95}], dialog._generation
	)
	check("results preserve query caret", dialog.queryField.GetInsertionPoint() == 3)

	# The two defects the final review found: a rebuild must not drop an active
	# text selection, and the shadow copy of the query must not diverge from
	# what the field shows.
	class _SkipEvent:
		def Skip(self):
			pass

	dialog.queryField.SetValue("abba")
	dialog.queryField.SetInsertionPoint(0)
	dialog.queryField.SetTextSelection(0, 4)
	dialog._last_query = "abba"
	dialog._applyResults(
		"abba",
		[{"artist": "ABBA", "title": "Mamma Mia", "album": "", "duration": 213}],
		dialog._generation,
	)
	check(
		"list rebuild keeps an active text selection",
		dialog.queryField.GetTextSelection() == (0, 4),
		dialog.queryField.GetTextSelection(),
	)
	dialog.queryField.SetSelection(0)
	dialog._onQueryTyped(_SkipEvent())
	check(
		"picking a suggestion keeps the shadow query in sync",
		dialog._typed_query == dialog.queryField.GetValue(),
		(dialog._typed_query, dialog.queryField.GetValue()),
	)

	dialog.queryField.SetValue("yellow")
	check("typing does not rebuild suggestions", dialog.queryField.GetCount() == 1)
	check("new text does not resolve an old result", dialog._resolveRecord()["title"] == "yellow")
	dialog.Destroy()

	# A slow prefix request must not swallow the full query or apply stale results.
	dialog = SearchDialog(frame, lambda rec: None)
	first_started = threading.Event()
	release_first = threading.Event()
	searched = []
	original_search = providers.search
	original_cache_hits = store.cache_hits
	original_debounce = karaoke_window.SEARCH_DEBOUNCE_SECONDS

	def controlled_search(query):
		searched.append(query)
		if query == "s":
			first_started.set()
			release_first.wait(2)
		return [
			{
				"artist": "Camila Cabello",
				"title": "Senorita" if query == "senorita" else "Stale",
				"album": "",
				"duration": 191,
			}
		]

	try:
		providers.search = controlled_search
		store.cache_hits = lambda query: []
		karaoke_window.SEARCH_DEBOUNCE_SECONDS = 0.05
		dialog.queryField.SetValue("s")
		deadline = time.monotonic() + 2
		while time.monotonic() < deadline and not first_started.is_set():
			wx.YieldIfNeeded()
			time.sleep(0.01)
		check("first search reaches provider", first_started.is_set())
		for letter in "enorita":
			dialog.queryField.SetValue(dialog.queryField.GetValue() + letter)
			wx.YieldIfNeeded()
		# The complete query must finish while the prefix remains blocked.
		deadline = time.monotonic() + 2
		while time.monotonic() < deadline and (
			dialog.queryField.GetCount() == 0 or dialog.queryField.GetClientData(0)["title"] != "Senorita"
		):
			wx.YieldIfNeeded()
			time.sleep(0.01)
		check(
			"rapid typing returns results for the complete text",
			"senorita" in searched
			and dialog.queryField.GetCount() == 1
			and dialog.queryField.GetClientData(0)["title"] == "Senorita",
			searched,
		)
		check("complete result is displayed", dialog._resolveRecord()["title"] == "Senorita")
		release_first.set()
		deadline = time.monotonic() + 1
		while time.monotonic() < deadline:
			wx.YieldIfNeeded()
			time.sleep(0.01)
		check(
			"abandoned prefix results are discarded",
			dialog.queryField.GetCount() == 1 and dialog.queryField.GetClientData(0)["title"] == "Senorita",
		)
	finally:
		release_first.set()
		providers.search = original_search
		store.cache_hits = original_cache_hits
		karaoke_window.SEARCH_DEBOUNCE_SECONDS = original_debounce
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
	check(
		"cache reset asked for confirmation",
		any("Delete all 1" in message for message in nvda_stub.message_boxes),
	)
	check("cache reset deleted the entry", store.file_count() == 0)

	# -- settings panel ----------------------------------------------------
	panel = settings.KaraokeSettingsPanel(frame)
	check("settings panel title", panel.title == "Karaoke", panel.title)
	check("settings panel default lead", panel.offsetSpin.GetValue() == -1000)
	check("settings panel cursor resync default", panel.resyncCheckBox.GetValue() is True)
	check("settings panel Smart Skip default", panel.smartSkipCheckBox.GetValue() is True)
	check(
		"settings panel voice during playback default off",
		settings.confspec["speakDuringPlayback"] == "boolean(default=False)"
		and panel.speakCheckBox.GetValue() is False,
	)
	check("settings panel has no following checkbox", hasattr(panel, "scrollCheckBox") is False)
	check("settings panel limits", panel.offsetSpin.GetMin() == -5000 and panel.offsetSpin.GetMax() == 5000)
	panel.cacheDirectoryEdit.SetValue(str(tmp / "chosen"))
	panel.speakCheckBox.SetValue(True)
	panel.smartSkipCheckBox.SetValue(False)
	panel.resyncCheckBox.SetValue(False)
	panel.offsetSpin.SetValue(250)
	panel.onSave()
	check(
		"settings panel saved the values",
		settings.conf()["cacheDirectory"] == str(tmp / "chosen")
		and settings.conf()["speakDuringPlayback"] is True
		and settings.conf()["smartSkip"] is False
		and settings.conf()["resyncOnCursorMove"] is False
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
