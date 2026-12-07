"""Configuration and the Karaoke settings panel in NVDA's settings dialog."""

import os

import addonHandler
import config
import globalVars
import gui
import gui.guiHelper
import gui.nvdaControls
import gui.settingsDialogs
import wx

addonHandler.initTranslation()

CONF_SECTION = "karaoke"

confspec = {
	"cacheDirectory": 'string(default="")',
	"speakDuringPlayback": "boolean(default=False)",
	"scrollDuringPlayback": "boolean(default=True)",
	"resyncOnCursorMove": "boolean(default=True)",
	"offsetMs": "integer(default=-1000, min=-5000, max=5000)",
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

		self.resyncCheckBox = helper.addItem(
			wx.CheckBox(
				self,
				# Translators: Label of a check box; moving the lyrics cursor aligns the karaoke clock.
				label=_("&Synchronize karaoke when the cursor moves"),
			),
		)
		self.resyncCheckBox.SetValue(bool(conf().get("resyncOnCursorMove", True)))

		self.offsetSpin = helper.addLabeledControl(
			# Translators: Label of a spin control for the karaoke timing offset in milliseconds.
			_("Timing &offset (milliseconds):"),
			gui.nvdaControls.SelectOnFocusSpinCtrl,
			min=-5000,
			max=5000,
			initial=int(conf().get("offsetMs", -1000)),
		)

	def onSave(self):
		section = conf()
		section["cacheDirectory"] = self.cacheDirectoryEdit.GetValue().strip()
		section["speakDuringPlayback"] = bool(self.speakCheckBox.GetValue())
		section["scrollDuringPlayback"] = bool(self.scrollCheckBox.GetValue())
		section["resyncOnCursorMove"] = bool(self.resyncCheckBox.GetValue())
		section["offsetMs"] = int(self.offsetSpin.GetValue())
