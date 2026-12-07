"""The Karaoke window: online search, lyrics display and sing-along scrolling.

The window is a plain ``wx.Frame`` with a real menu bar - File, Karaoke and
Text - plus an extra "Text" menu for the usual find/goto actions. Speech
output uses NVDA's own speech subsystem so it works with whatever synthesiser
the user has configured.
"""

import os
import threading
import time

import addonHandler
import gui
import gui.guiHelper
import gui.settingsDialogs
import ui
import wx

try:
	from speech import speakMessage
except ImportError:  # pragma: no cover - only outside NVDA

	def speakMessage(text, priority=None):
		pass


try:
	from logHandler import log
except ImportError:  # pragma: no cover - only outside NVDA
	import logging

	log = logging.getLogger(__name__)

from . import core, providers, settings, store

addonHandler.initTranslation()

#: Short pause before typed text is sent to the network (keeps typing responsive).
SEARCH_DEBOUNCE_SECONDS = 0.4
#: Karaoke timer resolution.
TIMER_INTERVAL_MS = 100
GAP_MARKER = "\u2588"
READ_AHEAD_MARKER_MIN_MS = 500
#: Poll interval used to notice that the search field changed.
SEARCH_POLL_INTERVAL_MS = 150
#: Folder for "save as document", created inside the user's documents folder.
DOCUMENTS_SUBDIR = "Karaoke"


def speak(text):
	"""Speak ``text`` through NVDA (never raises)."""
	if not text:
		return
	try:
		speakMessage(str(text))
	except Exception:
		log.exception("speaking failed")


# ---------------------------------------------------------------------------
# Search dialog
# ---------------------------------------------------------------------------


class SearchDialog(wx.Dialog):
	"""Search for a song online (and in the local cache)."""

	def __init__(self, parent, on_accept):
		super().__init__(
			parent,
			title=_("Search lyrics"),
			style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
		)
		self._on_accept = on_accept
		self._last_query = None
		self._generation = 0
		self._results = []
		self._results_query = None
		self._typed_query = ""
		self._updating_choices = False
		self._alive = True

		mainSizer = wx.BoxSizer(wx.VERTICAL)
		helper = gui.guiHelper.BoxSizerHelper(self, sizer=mainSizer)

		# Translators: Label of the search field in the lyrics search dialog.
		self.queryField = helper.addLabeledControl(
			_("&Search:"), wx.ComboBox, style=wx.CB_DROPDOWN | wx.TE_PROCESS_ENTER
		)
		self.queryField.Bind(wx.EVT_TEXT, self._onQueryTyped)
		self.queryField.Bind(wx.EVT_TEXT_ENTER, self._onAcceptCommand)
		# Translators: Persistent search status, updated when results arrive.
		self.suggestionsLabel = wx.StaticText(self, label=_("No search yet."))
		helper.addItem(self.suggestionsLabel)

		helper.addDialogDismissButtons(wx.OK | wx.CANCEL, separated=True)
		self.Bind(wx.EVT_BUTTON, self._onAcceptCommand, id=wx.ID_OK)
		self.Bind(wx.EVT_BUTTON, self._onCancelCommand, id=wx.ID_CANCEL)

		self.SetSizer(mainSizer)
		mainSizer.Fit(self)
		self.SetSize((640, 420))
		self.SetMinSize((420, 280))
		self.Bind(wx.EVT_WINDOW_DESTROY, self._onDestroy, source=self)

		self._timer = wx.Timer(self)
		self.Bind(wx.EVT_TIMER, self._onTimer, self._timer)
		self._timer.Start(SEARCH_POLL_INTERVAL_MS)
		wx.CallAfter(self._focusQuery)

	def _focusQuery(self):
		if self._alive:
			self.queryField.SetFocus()

	# -- search plumbing ---------------------------------------------------

	def _onQueryTyped(self, event):
		if self._updating_choices:
			event.Skip()
			return
		selection = self.queryField.GetSelection()
		if selection != wx.NOT_FOUND and self.queryField.GetString(selection) == self.queryField.GetValue():
			# The text changed because a suggestion was picked, not because the
			# user typed. Record it anyway: the shadow copy must never diverge
			# from what the field shows, and moving _last_query along with it
			# stops the timer from searching for the item label.
			self._typed_query = self.queryField.GetValue()
			self._last_query = self._typed_query.strip()
			event.Skip()
			return
		self._typed_query = self.queryField.GetValue()
		# Translators: Persistent status while suggestions are being fetched.
		self.suggestionsLabel.SetLabel(_("Searching…") if self._typed_query.strip() else _("No search yet."))
		self.Layout()
		event.Skip()

	def _onTimer(self, event):
		query = self._typed_query.strip()
		if query == self._last_query:
			return
		log.debug("search query changed: %r", query)
		self._last_query = query
		self._generation += 1
		generation = self._generation
		if not query:
			self._results = []
			self._results_query = None
			self._updateChoices()
			# Translators: Persistent status before a search has been made.
			self.suggestionsLabel.SetLabel(_("No search yet."))
			self.Layout()
			return
		self._startSearch(query, generation)

	def _startSearch(self, query, generation):
		if not self._alive or generation != self._generation:
			return
		threading.Thread(target=self._searchWorker, args=(query, generation), daemon=True).start()

	def _searchWorker(self, query, generation):
		"""Background fetch with a short delay so typing stays responsive."""
		local = []
		results = []
		try:
			time.sleep(SEARCH_DEBOUNCE_SECONDS)
			if not self._alive or generation != self._generation:
				# The user kept typing - this result is outdated.
				log.debug("search discarded before fetch: %r", query)
				return
			log.debug("search fetch started: %r", query)
			# Include local hits in the final result batch.
			try:
				local = store.cache_hits(query)
			except Exception:
				log.exception("cache lookup failed")
				local = []
			try:
				results = providers.search(query)
			except Exception:
				log.exception("suggestion search failed")
				results = []
			results = core.merge_results(results, local)
		finally:
			log.debug("search fetch finished: %r", query)
		if self._alive and generation == self._generation:
			self._postResults(query, results, generation)

	def _postResults(self, query, results, generation):
		if not self._alive:
			return
		try:
			wx.CallAfter(self._applyResults, query, results, generation)
		except RuntimeError:
			# The dialog was destroyed between the check and the call.
			pass

	def _applyResults(self, query, results, generation):
		if (
			not self._alive
			or generation != self._generation
			or query != self._last_query
			or query != self._typed_query.strip()
		):
			log.debug("search results discarded: %r", query)
			return
		self._results = results or []
		self._results_query = query
		log.debug("search results applied: %r, %d records", query, len(self._results))
		self._updateChoices()
		count = self.queryField.GetCount()
		# Translators: Persistent and spoken number of search suggestions.
		message = ngettext("{count} suggestion", "{count} suggestions", count).format(count=count)
		self.suggestionsLabel.SetLabel(message)
		self.Layout()
		# Spoken once per completed search, i.e. after the debounce has elapsed
		# and the user has stopped typing, so this cannot cut off the echo of a
		# character. The label above carries the same text for the review cursor
		# and for braille.
		ui.message(message)

	def _updateChoices(self):
		selection = self.queryField.GetSelection()
		selected_label = (
			self.queryField.GetString(selection)
			if selection != wx.NOT_FOUND
			and self.queryField.GetString(selection) == self.queryField.GetValue()
			else None
		)
		caret = self.queryField.GetInsertionPoint()
		text_selection = self.queryField.GetTextSelection()
		seen = set()
		records: list[tuple[str, dict[str, object]]] = []
		for record in self._results:
			# Translators: Marker for a song already available offline.
			label = core.record_label(record, offline_marker=_("offline"))
			if label in seen:
				continue
			seen.add(label)
			records.append((label, record))
		# What the field should read after the rebuild:
		# - the picked suggestion is still in the new list: keep exactly what the
		#   field shows, so a rebuild never yanks the text out from under the
		#   user while they are browsing;
		# - the picked suggestion is gone: show the text the current results
		#   belong to, never the stale item label as free text;
		# - nothing is picked: same, the query the results belong to.
		if selected_label is not None and selected_label in seen:
			value = self.queryField.GetValue()
		elif self._results_query is not None:
			value = self._results_query
		else:
			value = self.queryField.GetValue()
		self._updating_choices = True
		try:
			self.queryField.Clear()
			for label, record in records:
				self.queryField.Append(label, record)
			if selected_label in seen:
				self.queryField.SetSelection(
					next(index for index, (label, _record) in enumerate(records) if label == selected_label)
				)
			elif self.queryField.GetValue() != value:
				self.queryField.ChangeValue(value)
			if text_selection[0] != text_selection[1]:
				# Clear() dropped any active selection; restore the range, since
				# otherwise the next keystroke appends instead of replacing.
				self.queryField.SetTextSelection(*text_selection)
			else:
				self.queryField.SetInsertionPoint(caret)
		finally:
			self._updating_choices = False

	# -- accepting ---------------------------------------------------------

	def _resolveRecord(self):
		selection = self.queryField.GetSelection()
		if selection != wx.NOT_FOUND and self.queryField.GetString(selection) == self.queryField.GetValue():
			return self.queryField.GetClientData(selection)
		query = self._typed_query.strip()
		if not query:
			return None
		if self._results and query == self._results_query:
			return self._results[0]
		artist, title = core.split_query(query)
		return {"title": title, "artist": artist, "album": "", "duration": None}

	def _onAcceptCommand(self, event):
		record = self._resolveRecord()
		if record is None:
			# Translators: Message shown when the search field is empty.
			gui.messageBox(
				_("Enter a title or pick a suggestion."),
				_("Karaoke"),
				wx.OK | wx.ICON_INFORMATION,
				self,
			)
			return
		self.EndModal(wx.ID_OK)
		wx.CallAfter(self._on_accept, record)

	def _onCancelCommand(self, event):
		self.EndModal(wx.ID_CANCEL)

	def _onDestroy(self, event):
		self._alive = False
		if self._timer.IsRunning():
			self._timer.Stop()
		event.Skip()


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------


class KaraokeFrame(wx.Frame):
	"""Searchable lyrics viewer with karaoke scrolling."""

	def __init__(self, parent=None, on_destroy=None):
		super().__init__(
			parent,
			title=_("Karaoke"),
			size=(760, 560),
			style=wx.CAPTION | wx.CLOSE_BOX | wx.RESIZE_BORDER | wx.MAXIMIZE_BOX | wx.MINIMIZE_BOX,
		)
		self.SetMinSize((420, 300))
		self._on_destroy = on_destroy
		self._alive = True

		# Displayed document
		self._doc_lines = []
		self._doc_info = {}
		self._karaoke_map = []
		self._karaoke_offset_lines = 0

		# Karaoke state
		self._karaoke_active = False
		self._karaoke_index = -1
		self._karaoke_start = 0.0
		self._highlighted_line = None
		self._karaoke_marker_line = None
		self._last_caret_position = None
		self._setting_caret = False
		self._scroll_during_playback = bool(settings.conf().get("scrollDuringPlayback", True))
		self._resync_on_cursor_move = bool(settings.conf().get("resyncOnCursorMove", True))
		# Karaoke does NOT read along by itself: speech output only on explicit
		# request (menu item / its own key), otherwise the synthesis would slow
		# the scrolling down.
		self._karaoke_speak = bool(settings.conf().get("speakDuringPlayback", False))

		self._offset_ms = max(-5000, min(5000, int(settings.conf().get("offsetMs", -1000))))
		self._find_text = ""
		self._first_show = True
		self._search_dialog = None

		self._default_style = wx.TextAttr()
		self._highlight_style = wx.TextAttr(wx.Colour(0, 0, 0), wx.Colour(255, 241, 118))

		self._buildGui()
		self._buildMenuBar()

		self._timer = wx.Timer(self)
		self.Bind(wx.EVT_TIMER, self._onTimer, self._timer)
		self.Bind(wx.EVT_CLOSE, self._onCloseCommand)
		self.Bind(wx.EVT_WINDOW_DESTROY, self._onDestroyEvent, source=self)

		self._updateKaraokeMenuChecks()

	# -- construction ------------------------------------------------------

	def _buildGui(self):
		self.panel = wx.Panel(self)
		outer = wx.BoxSizer(wx.VERTICAL)
		self.text = wx.TextCtrl(
			self.panel,
			style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2 | wx.TE_DONTWRAP | wx.HSCROLL,
		)
		# Translators: The accessible name of the read-only text area showing the lyrics.
		self.text.SetName(_("Lyrics"))
		outer.Add(self.text, proportion=1, flag=wx.EXPAND)
		self.panel.SetSizer(outer)
		self.CreateStatusBar()
		self.SetStatusText(_("Ready. Use File, Search online to find a song."))

	def _addMenuItems(self, menu, items):
		for item in items:
			if item is None:
				menu.AppendSeparator()
				continue
			label, accelerator, handler = item
			text = f"{label}\t{accelerator}" if accelerator else label
			menuItem = menu.Append(wx.ID_ANY, text)
			self.Bind(wx.EVT_MENU, handler, menuItem)

	def _addCheckItem(self, menu, label, accelerator, checked, handler):
		text = f"{label}\t{accelerator}" if accelerator else label
		item = menu.AppendCheckItem(wx.ID_ANY, text)
		item.Check(checked)
		self.Bind(wx.EVT_MENU, handler, item)
		return item

	def _buildMenuBar(self):
		menuBar = wx.MenuBar()

		fileMenu = wx.Menu()
		self._addMenuItems(
			fileMenu,
			[
				(_("&Search online..."), "Ctrl+F", self._onSearchCommand),
				(_("Re&load (no cache)"), "Ctrl+R", self._onReloadCommand),
				(_("Save as &document..."), "Ctrl+S", self._onSaveDocumentCommand),
				None,
				(_("&Offline titles..."), "Ctrl+O", self._onOfflineTitlesCommand),
				(_("Reset cache..."), None, self._onResetCacheCommand),
				None,
				(_("&Close"), "Ctrl+W", self._onCloseCommand),
			],
		)
		menuBar.Append(fileMenu, _("&File"))

		karaokeMenu = wx.Menu()
		self._addMenuItems(
			karaokeMenu,
			[
				(_("Start"), "Ctrl+F5", self._onKaraokeStartCommand),
				(_("Stop"), "Ctrl+F6", self._onKaraokeStopCommand),
				(_("Repeat line"), "Ctrl+F7", self._onKaraokeRepeatCommand),
				(_("Read current line"), "Ctrl+F8", self._onKaraokeReadLineCommand),
				# Translators: Karaoke command that aligns playback with the lyric line at the cursor.
				(_("Synchronize to current line"), "Ctrl+F9", self._onKaraokeSynchronizeCommand),
			],
		)
		self._scrollMenuItem = self._addCheckItem(
			karaokeMenu,
			_("Scroll the lyrics"),
			"Ctrl+Shift+S",
			self._scroll_during_playback,
			self._onToggleScrollCommand,
		)
		self._speakMenuItem = self._addCheckItem(
			karaokeMenu,
			_("Voice during playback"),
			"Ctrl+Shift+V",
			self._karaoke_speak,
			self._onToggleSpeakCommand,
		)
		menuBar.Append(karaokeMenu, _("&Karaoke"))

		textMenu = wx.Menu()
		self._addMenuItems(
			textMenu,
			[
				(_("Find in lyrics..."), "Ctrl+Shift+F", self._onFindCommand),
				(_("Find next"), "F3", self._onFindNextCommand),
				(_("Go to line..."), "Ctrl+G", self._onGoToLineCommand),
			],
		)
		menuBar.Append(textMenu, _("&Text"))

		self.SetMenuBar(menuBar)

	def _updateKaraokeMenuChecks(self):
		if getattr(self, "_scrollMenuItem", None) is not None:
			self._scrollMenuItem.Check(self._scroll_during_playback)
		if getattr(self, "_speakMenuItem", None) is not None:
			self._speakMenuItem.Check(self._karaoke_speak)

	# -- showing and closing ----------------------------------------------

	def show(self):
		self.Show()
		self.Raise()
		self.text.SetFocus()
		if self._first_show:
			self._first_show = False
			wx.CallAfter(self._onSearchCommand, None)

	def _onCloseCommand(self, event):
		self._stopKaraoke()
		self.Hide()

	def _onDestroyEvent(self, event):
		self._alive = False
		if self._timer.IsRunning():
			self._timer.Stop()
		event.Skip()
		if self._on_destroy is not None:
			wx.CallAfter(self._on_destroy)

	def destroy(self):
		self._stopKaraoke()
		try:
			self._timer.Stop()
		except Exception:
			log.debug("stopping the karaoke timer failed", exc_info=True)
		if not self.IsBeingDeleted():
			self.Destroy()

	# -- searching ---------------------------------------------------------

	def _onSearchCommand(self, event=None):
		dialog = SearchDialog(self, self._acceptSearchRecord)
		self._search_dialog = dialog
		try:
			dialog.ShowModal()
		finally:
			dialog.Destroy()
			self._search_dialog = None

	def _acceptSearchRecord(self, record):
		if not self._alive:
			return
		if record.get("lines"):
			# A cached hit: everything is already there, no network round trip.
			self._displayResult(record, record)
			return
		self._fetchAndDisplay(record, use_cache=True)

	def _onReloadCommand(self, event):
		if not self._doc_info:
			self._onSearchCommand(None)
			return
		self._fetchAndDisplay(self._doc_info["_record"], use_cache=False)

	# -- fetching ----------------------------------------------------------

	def _fetchAndDisplay(self, record, use_cache=True):
		self.SetStatusText(_("Loading lyrics ..."))
		ui.message(_("Loading lyrics ..."))
		threading.Thread(target=self._fetchWorker, args=(record, use_cache), daemon=True).start()

	def _fetchWorker(self, record, use_cache):
		result = None
		try:
			if record.get("lines"):
				result = record
			else:
				if use_cache:
					result = store.load(record)
				if result is None:
					result = providers.fetch_online(record)
					if result and result.get("lines"):
						store.save(record, result)
		except Exception:
			log.exception("lyrics fetch failed")
		if not self._alive:
			return
		try:
			wx.CallAfter(self._onFetchEnded, record, result)
		except RuntimeError:
			pass

	def _onFetchEnded(self, record, result):
		if not self._alive:
			return
		if not result or not result.get("lines"):
			self.SetStatusText(_("Ready."))
			# Translators: Message shown when no lyrics could be found.
			message = _("No lyrics found. Try another spelling or another suggestion.")
			ui.message(message)
			gui.messageBox(message, _("Karaoke"), wx.OK | wx.ICON_INFORMATION, self)
			return
		self._displayResult(record, result)

	# -- display -----------------------------------------------------------

	def _displayResult(self, record, result):
		docLines, karaokeMap, _offset = core.build_document(
			result.get("title") or record.get("title"),
			result.get("artist") or record.get("artist"),
			result.get("album") or record.get("album"),
			result.get("duration") or record.get("duration"),
			result.get("source"),
			result.get("lines"),
			labels={
				# Translators: Header line showing where the lyrics came from.
				"source": _("Source: {source}"),
				# Translators: Header line shown when the lyrics carry timestamps.
				"sync_available": _("Karaoke mode available."),
				# Translators: Header line shown when the lyrics carry no timestamps.
				"sync_unavailable": _("No timestamps - sing-along is not possible."),
			},
		)
		self._stopKaraoke()
		self.text.Freeze()
		self.text.SetValue("\n".join(docLines))
		self.text.ShowPosition(0)
		self.text.Thaw()
		self._doc_lines = docLines
		self._karaoke_map = karaokeMap
		self._highlighted_line = None
		self._karaoke_marker_line = None
		self._last_caret_position = self.text.GetInsertionPoint()
		recordCopy = dict(record)
		recordCopy.update(
			{
				"title": result.get("title") or record.get("title") or "",
				"artist": result.get("artist") or record.get("artist") or "",
				"album": result.get("album") or record.get("album") or "",
				"duration": result.get("duration") or record.get("duration"),
			}
		)
		recordCopy["_record"] = recordCopy
		self._doc_info = recordCopy

		self.text.SetFocus()
		self.SetStatusText(_("Ready."))
		# Translators: Message announcing the number of lyric lines that were loaded.
		self._announce(
			_("Loaded {title} by {artist}: {count} lines.").format(
				title=self._doc_info.get("title") or _("unknown title"),
				artist=self._doc_info.get("artist") or _("unknown artist"),
				count=len(result.get("lines") or []),
			)
		)

	def _announce(self, message):
		self.SetStatusText(message)
		ui.message(message)

	# -- karaoke -----------------------------------------------------------

	def _onKaraokeStartCommand(self, event):
		self._startKaraoke()

	def _onKaraokeStopCommand(self, event):
		self._stopKaraoke()

	def _onKaraokeRepeatCommand(self, event):
		if self._karaoke_map and self._karaoke_index >= 0:
			self._karaoke_index -= 1

	def _onKaraokeReadLineCommand(self, event):
		"""Speak the line currently marked - only on explicit request."""
		text = None
		if self._karaoke_active and 0 <= self._karaoke_index < len(self._karaoke_map):
			text = self._karaoke_map[self._karaoke_index].get("text")
		if not text:
			text = self._currentCaretLineText()
		if text:
			speak(text)
		else:
			# Translators: Message when there is no line to read.
			speak(_("No lyrics loaded."))

	def _onKaraokeSynchronizeCommand(self, event):
		self._resyncToCaret()

	def _resyncToCaret(self):
		if not self._karaoke_active:
			return
		caret_position = self.text.GetInsertionPoint()
		self._last_caret_position = caret_position
		line, _column = self._textPosition(caret_position)
		for index, entry in enumerate(self._karaoke_map):
			if entry["line"] == line:
				self._karaoke_start = time.monotonic() - (entry["start"] + self._offset_ms) / 1000
				self._karaoke_index = index
				self._setMarker(None)
				self._highlightLine(line)
				if self._karaoke_speak:
					# Translators: Spoken after the karaoke clock is aligned to the cursor line.
					speak(_("Synchronized."))
				return

	def _onToggleScrollCommand(self, event):
		self._scroll_during_playback = not self._scroll_during_playback
		settings.conf()["scrollDuringPlayback"] = self._scroll_during_playback
		self._updateKaraokeMenuChecks()
		speak(_("Scrolling on.") if self._scroll_during_playback else _("Scrolling off."))

	def _onToggleSpeakCommand(self, event):
		self._karaoke_speak = not self._karaoke_speak
		settings.conf()["speakDuringPlayback"] = self._karaoke_speak
		self._updateKaraokeMenuChecks()
		speak(_("Voice output on.") if self._karaoke_speak else _("Voice output off."))

	def _startKaraoke(self):
		if not self._karaoke_map:
			# Translators: Message shown when the current song has no timestamps.
			message = _("No timestamps available for this title.")
			ui.message(message)
			gui.messageBox(message, _("Karaoke"), wx.OK | wx.ICON_INFORMATION, self)
			return
		# The window outlives a visit to NVDA's settings dialog, so pick the
		# offset up again here instead of holding the value from construction.
		self._offset_ms = max(-5000, min(5000, int(settings.conf().get("offsetMs", -1000))))
		self._resync_on_cursor_move = bool(settings.conf().get("resyncOnCursorMove", True))
		self._karaoke_active = True
		self._karaoke_index = -1
		self._highlighted_line = None
		self._setMarker(None)
		self._last_caret_position = self.text.GetInsertionPoint()
		self._karaoke_start = time.monotonic()
		self._timer.Start(TIMER_INTERVAL_MS)
		self._onTimer(None)
		# Translators: Announced when karaoke playback starts.
		self._announce(_("Karaoke started."))

	def _stopKaraoke(self):
		was_active = self._karaoke_active
		self._karaoke_active = False
		self._karaoke_index = -1
		try:
			if self._timer.IsRunning():
				self._timer.Stop()
		except Exception:
			log.debug("stopping the karaoke timer failed", exc_info=True)
		self._clearHighlight()
		self._setMarker(None)
		if was_active:
			# Translators: Announced when karaoke playback stops.
			self._announce(_("Karaoke stopped."))

	def _onTimer(self, event):
		if not self._karaoke_active:
			return
		if not self._karaoke_map:
			self._stopKaraoke()
			return
		if not self._setting_caret:
			caret_position = self.text.GetInsertionPoint()
			if caret_position != self._last_caret_position:
				self._last_caret_position = caret_position
				if self._resync_on_cursor_move and self._pointsAtOtherLine(caret_position):
					self._resyncToCaret()
		elapsed = (time.monotonic() - self._karaoke_start) * 1000 - self._offset_ms
		index = core.current_line_index(self._karaoke_map, elapsed)
		if index < 0:
			self._karaoke_index = index
			self._setMarker(None)
			return
		entry = self._karaoke_map[index]
		marker_line = (
			entry["line"]
			if core.is_read_ahead(entry, elapsed) and entry["start"] - elapsed >= READ_AHEAD_MARKER_MIN_MS
			else None
		)
		index_changed = index != self._karaoke_index
		if not index_changed and marker_line == self._karaoke_marker_line:
			return
		self._karaoke_index = index
		self._setMarker(marker_line)
		if not index_changed:
			return
		self._moveCaretToLine(entry["line"])
		self._highlightLine(entry["line"])
		if self._karaoke_speak:
			try:
				speak(entry["text"])
			except Exception:
				log.exception("speech output failed")

	# -- text helpers ------------------------------------------------------

	def _pointsAtOtherLine(self, position):
		"""Whether the cursor points at a line other than the running one.

		Mirrors the b.note app, which only re-syncs when the reader points at a
		different line: a click inside the line that is playing must not restart
		it. ``Ctrl+F9`` still re-aligns explicitly, even on the same line.
		"""
		line, _column = self._textPosition(position)
		if not 0 <= self._karaoke_index < len(self._karaoke_map):
			return True
		return self._karaoke_map[self._karaoke_index]["line"] != line

	def _moveCaretToLine(self, line):
		"""Follow the timed lyric line without treating this as user navigation."""
		column = 2 if line == self._karaoke_marker_line else 0
		position = self.text.XYToPosition(column, line)
		if position == -1:
			return
		self._setting_caret = True
		try:
			self.text.SetInsertionPoint(position)
			self._last_caret_position = self.text.GetInsertionPoint()
		finally:
			self._setting_caret = False

	def _textPosition(self, position):
		"""Return paragraph and column for a character position in the view."""
		_valid, column, paragraph = self.text.PositionToXY(position)
		return paragraph, column

	def _setMarker(self, line):
		"""Change only the displayed paragraph, preserving the cursor and highlight."""
		if line == self._karaoke_marker_line:
			return
		selection = [self._textPosition(position) for position in self.text.GetSelection()]
		caret = self._textPosition(self.text.GetInsertionPoint())
		highlight = self._highlighted_line
		old_marker_line = self._karaoke_marker_line
		self._setting_caret = True
		self.text.Freeze()
		try:
			view_lines = list(self._doc_lines)
			if line is not None:
				view_lines[line] = f"{GAP_MARKER} {view_lines[line]}"
			self.text.SetValue("\n".join(view_lines))
			self._karaoke_marker_line = line

			def restore(point):
				paragraph, column = point
				if paragraph == old_marker_line:
					column = max(0, column - 2)
				if paragraph == line:
					column += 2
				return self.text.XYToPosition(min(column, len(view_lines[paragraph])), paragraph)

			self.text.SetSelection(*(restore(point) for point in selection))
			self.text.SetInsertionPoint(restore(caret))
			self._last_caret_position = self.text.GetInsertionPoint()
			self._highlighted_line = None
			if highlight is not None:
				self._highlightLine(highlight)
		finally:
			self.text.Thaw()
			self._setting_caret = False

	def _lineBounds(self, index):
		"""Character range (start, end) of a paragraph, or ``None``."""
		if index is None or index < 0:
			return None
		start = self.text.XYToPosition(0, index)
		if start == -1:
			return None
		end = self.text.XYToPosition(0, index + 1)
		if end == -1 or end <= start:
			end = self.text.GetLastPosition()
		else:
			end -= 1
		return start, max(start, end)

	def _clearHighlight(self):
		if self._highlighted_line is None:
			return
		bounds = self._lineBounds(self._highlighted_line)
		if bounds:
			self.text.SetStyle(bounds[0], bounds[1], self._default_style)
		self._highlighted_line = None

	def _highlightLine(self, index):
		self._clearHighlight()
		bounds = self._lineBounds(index)
		if not bounds:
			return
		self.text.SetStyle(bounds[0], bounds[1], self._highlight_style)
		self._highlighted_line = index
		if self._scroll_during_playback:
			self.text.ShowPosition(bounds[0])

	def _currentCaretLineText(self):
		if not self.text.GetValue():
			return None
		try:
			_result, _column, line = self.text.PositionToXY(self.text.GetInsertionPoint())
		except Exception:  # noqa: BLE001
			return None
		if line < 0:
			return None
		return self.text.GetLineText(line)

	def _onFindCommand(self, event):
		dialog = wx.TextEntryDialog(
			self,
			# Translators: Prompt of the "find in lyrics" dialog.
			_("Text to find:"),
			_("Find in lyrics"),
			self._find_text or "",
		)
		if dialog.ShowModal() == wx.ID_OK:
			self._find_text = dialog.GetValue()
			self._findNext()
		dialog.Destroy()

	def _onFindNextCommand(self, event):
		self._findNext()

	def _findNext(self):
		needle = self._find_text
		if not needle:
			self._onFindCommand(None)
			return
		haystack = self.text.GetValue()
		start = self.text.GetSelection()[1]
		position = haystack.lower().find(needle.lower(), start)
		if position < 0:
			position = haystack.lower().find(needle.lower())
		if position < 0:
			# Translators: Message when the search text was not found in the lyrics.
			self._announce(_("Text not found."))
			return
		self.text.SetFocus()
		self.text.SetSelection(position, position + len(needle))
		self.text.ShowPosition(position)
		_result, _column, line = self.text.PositionToXY(position)
		lineText = self.text.GetLineText(line)
		self._announce(lineText or needle)

	def _onGoToLineCommand(self, event):
		total = self.text.GetNumberOfLines()
		if total <= 0:
			return
		value = wx.GetNumberFromUser(
			# Translators: Prompt of the "go to line" dialog.
			_("Line number (1 - {total}):").format(total=total),
			"",
			_("Go to line"),
			1,
			1,
			total,
			self,
		)
		if value < 0:
			return
		bounds = self._lineBounds(value - 1)
		if not bounds:
			return
		self.text.SetFocus()
		self.text.SetInsertionPoint(bounds[0])
		self.text.ShowPosition(bounds[0])
		self._announce(self.text.GetLineText(value - 1))

	# -- offline titles ----------------------------------------------------

	def _onOfflineTitlesCommand(self, event):
		records = store.load_index()
		if not records:
			# Translators: Message shown when the local cache is empty.
			message = _("No lyrics in the cache yet.")
			ui.message(message)
			gui.messageBox(message, _("Karaoke"), wx.OK | wx.ICON_INFORMATION, self)
			return
		display = {}
		labels = []
		for record in records:
			label = core.record_label(record, offline_marker=_("offline"))
			if label in display:
				continue
			display[label] = record
			labels.append(label)
		# Translators: Title of the dialog listing the cached (offline) songs.
		dialog = wx.SingleChoiceDialog(self, _("Saved titles"), _("Saved titles"), labels)
		try:
			if dialog.ShowModal() == wx.ID_OK:
				record = display.get(dialog.GetStringSelection())
				if record is not None:
					self._acceptSearchRecord(record)
		finally:
			dialog.Destroy()

	def _onResetCacheCommand(self, event):
		count = store.file_count()
		if not count:
			message = _("No lyrics in the cache yet.")
			ui.message(message)
			gui.messageBox(message, _("Karaoke"), wx.OK | wx.ICON_INFORMATION, self)
			return
		answer = gui.messageBox(
			# Translators: Confirmation before deleting every cached song.
			_("Delete all {count} cached titles?").format(count=count),
			# Translators: Title of the cache reset confirmation.
			_("Reset cache"),
			wx.YES_NO | wx.ICON_QUESTION,
			self,
		)
		if answer != wx.YES:
			return
		removed, failed = store.clear()
		if failed:
			# Translators: Result message after deleting the cache; some files could not be removed.
			message = _("Deleted {count} cached titles, {failed} failed.").format(
				count=removed, failed=failed
			)
		else:
			# Translators: Result message after deleting the cache.
			message = _("Deleted {count} cached titles.").format(count=removed)
		self._announce(message)

	# -- saving ------------------------------------------------------------

	def _onSaveDocumentCommand(self, event):
		if not self._doc_lines:
			message = _("No lyrics loaded yet.")
			ui.message(message)
			gui.messageBox(message, _("Karaoke"), wx.OK | wx.ICON_INFORMATION, self)
			return
		try:
			folder = self._documentsFolder()
			artist = self._doc_info.get("artist") or ""
			title = self._doc_info.get("title") or ""
			name = core.sanitize_filename(f"{artist} - {title}".strip(" -"), fallback=_("lyrics"))
			path = os.path.join(folder, f"{name}.txt")
			with open(path, "w", encoding="utf-8") as handle:
				handle.write("\n".join(self._doc_lines) + "\n")
			# Translators: Message after saving the lyrics as a text file.
			message = _("Saved as {name} in the {folder} folder.").format(
				name=os.path.basename(path),
				folder=DOCUMENTS_SUBDIR,
			)
		except OSError as exc:
			# Translators: Message when saving the lyrics failed.
			message = _("Saving failed: {error}").format(error=exc)
		self._announce(message)

	def _documentsFolder(self):
		"""``<Documents>/Karaoke``, created if necessary."""
		base = None
		try:
			base = wx.StandardPaths.Get().GetDocumentsDir()
		except Exception:
			log.debug("could not query the documents folder", exc_info=True)
		if not base:
			base = os.path.join(os.path.expanduser("~"), "Documents")
		folder = os.path.join(base, DOCUMENTS_SUBDIR)
		os.makedirs(folder, exist_ok=True)
		return folder
