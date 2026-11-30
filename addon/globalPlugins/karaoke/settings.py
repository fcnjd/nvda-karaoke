"""Configuration and the Karaoke settings panel in NVDA's settings dialog."""

import os

import config
import globalVars
import gui
import gui.guiHelper  # noqa: F401 - ensure the submodule is loaded
import gui.nvdaControls  # noqa: F401
import gui.settingsDialogs  # noqa: F401
import wx

from . import i18n  # noqa: F401  (installs _())

CONF_SECTION = "karaoke"

confspec = {
	"cacheDirectory": 'string(default="")',
	"speakDuringPlayback": "boolean(default=False)",
	"scrollDuringPlayback": "boolean(default=True)",
	"offsetMs": "integer(default=0, min=-60000, max=60000)",
}


def registerConfig():
	"""Make the ``karaoke`` configuration section known to NVDA."""
	config.conf.spec[CONF_SECTION] = confspec


def unregisterConfig():
	config.conf.spec.pop(CONF_SECTION, None)


def conf():
	"""The ``karaoke`` configuration section (created on first use)."""
	if CONF_SECTION not in config.conf:
		config.conf[CONF_SECTION] = {}
	return config.conf[CONF_SECTION]


def defaultCacheDirectory():
	"""Default cache folder: ``<NVDA configuration>/karaoke/cache``."""
	base = getattr(globalVars.appArgs, "configPath", None)
	if not base:
		base = os.path.join(os.path.expanduser("~"), ".karaoke-nvda")
	return os.path.join(base, "karaoke", "cache")


def cacheDirectory():
	"""Configured cache folder, falling back to the default."""
	value = (conf().get("cacheDirectory") or "").strip()
	return value or defaultCacheDirectory()


class KaraokeSettingsPanel(gui.settingsDialogs.SettingsPanel):
	# Translators: The title of the Karaoke category in NVDA's settings dialog.
	title = _("Karaoke")

	def makeSettings(self, sizer):
		helper = gui.guiHelper.BoxSizerHelper(self, sizer=sizer)

		self.cacheDirectoryEdit = helper.addLabeledControl(
			# Translators: Label of the edit field for the lyrics cache folder.
			_("&Cache folder:"),
			wx.TextCtrl,
		)
		self.cacheDirectoryEdit.SetValue(cacheDirectory())

		self.speakCheckBox = helper.addItem(
			wx.CheckBox(
				self,
				# Translators: Label of a check box; when checked the current lyric line is spoken during playback.
				label=_("Speak the &current line during karaoke playback"),
			),
		)
		self.speakCheckBox.SetValue(bool(conf().get("speakDuringPlayback")))

		self.scrollCheckBox = helper.addItem(
			wx.CheckBox(
				self,
				# Translators: Label of a check box; when checked the lyrics view scrolls along during playback.
				label=_("&Scroll the lyrics automatically during karaoke playback"),
			),
		)
		self.scrollCheckBox.SetValue(bool(conf().get("scrollDuringPlayback")))

		self.offsetSpin = helper.addLabeledControl(
			# Translators: Label of a spin control for the karaoke timing offset in milliseconds.
			_("Timing &offset (milliseconds):"),
			gui.nvdaControls.SelectOnFocusSpinCtrl,
			min=-60000,
			max=60000,
			initial=int(conf().get("offsetMs") or 0),
		)

	def onSave(self):
		section = conf()
		section["cacheDirectory"] = self.cacheDirectoryEdit.GetValue().strip()
		section["speakDuringPlayback"] = bool(self.speakCheckBox.GetValue())
		section["scrollDuringPlayback"] = bool(self.scrollCheckBox.GetValue())
		section["offsetMs"] = int(self.offsetSpin.GetValue())
