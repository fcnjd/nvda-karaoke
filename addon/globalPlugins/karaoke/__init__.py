"""Karaoke: search song lyrics online and display them with sing-along scrolling.

The add-on adds a "Karaoke..." entry to NVDA's Tools menu and the
``NVDA+alt+k`` gesture. Both open a window with a menu bar (File, Karaoke,
Text) that offers online search, a local offline cache, saving the lyrics as
a text document and a karaoke mode that scrolls the text along using the LRC
timestamps of the song.
"""

import addonHandler
import globalPluginHandler
import gui
import gui.settingsDialogs  # noqa: F401 - ensure the submodule is loaded
import scriptHandler
import wx

from . import i18n  # noqa: F401  (installs _())
from . import settings
from .window import KaraokeFrame

addonHandler.initTranslation()

try:
	from logHandler import log
except ImportError:  # pragma: no cover
	import logging

	log = logging.getLogger(__name__)


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	# Translators: The category of Karaoke commands in the Input Gestures dialog.
	scriptCategory = _("Karaoke")

	def __init__(self):
		super().__init__()
		self._frame = None
		self._toolsMenuItem = None
		settings.registerConfig()
		try:
			gui.settingsDialogs.NVDASettingsDialog.categoryClasses.append(settings.KaraokeSettingsPanel)
		except Exception:  # noqa: BLE001
			log.exception("could not register the Karaoke settings panel")
		self._addToolsMenuItem()

	def _addToolsMenuItem(self):
		try:
			toolsMenu = gui.mainFrame.sysTrayIcon.toolsMenu
			# Translators: The label of the Karaoke item in NVDA's Tools menu.
			self._toolsMenuItem = toolsMenu.Append(wx.ID_ANY, _("&Karaoke..."))
			gui.mainFrame.sysTrayIcon.Bind(wx.EVT_MENU, self._onToolsMenuItem, self._toolsMenuItem)
		except Exception:  # noqa: BLE001
			log.exception("could not add the Karaoke item to the Tools menu")

	def _onToolsMenuItem(self, event):
		self.openWindow()

	def openWindow(self):
		"""Show the Karaoke window, creating it on first use."""
		if self._frame is None:
			self._frame = KaraokeFrame(gui.mainFrame, on_destroy=self._onFrameDestroyed)
		self._frame.show()

	def _onFrameDestroyed(self):
		self._frame = None

	@scriptHandler.script(
		# Translators: Description of the command that opens the Karaoke window.
		description=_("Opens the Karaoke window for searching and displaying song lyrics"),
		category=_("Karaoke"),
		gesture="kb:NVDA+alt+k",
	)
	def script_openKaraoke(self, gesture):
		self.openWindow()

	def terminate(self):
		try:
			settings.unregisterConfig()
		except Exception:  # noqa: BLE001
			log.exception("could not unregister the Karaoke configuration section")
		try:
			gui.settingsDialogs.NVDASettingsDialog.categoryClasses.remove(settings.KaraokeSettingsPanel)
		except ValueError:
			pass
		except Exception:  # noqa: BLE001
			log.exception("could not remove the Karaoke settings panel")
		if self._toolsMenuItem is not None:
			try:
				gui.mainFrame.sysTrayIcon.toolsMenu.Remove(self._toolsMenuItem.GetId())
			except Exception:  # noqa: BLE001
				log.exception("could not remove the Karaoke Tools menu item")
			self._toolsMenuItem = None
		if self._frame is not None:
			try:
				self._frame.destroy()
			except Exception:  # noqa: BLE001
				log.exception("could not destroy the Karaoke window")
			self._frame = None
		super().terminate()
