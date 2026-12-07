"""Minimal stand-ins for the NVDA modules the add-on imports.

The real modules only exist inside NVDA on Windows. This stub implements just
enough of the API surface that the add-on touches, so the wxPython code can be
exercised on a development machine (under Xvfb) without NVDA.

Call :func:`install` before importing the add-on package.
"""

import builtins
import logging
import os
import sys
import types
from pathlib import Path

import wx

#: Every message that the add-on sent to NVDA's speech/braille output.
spoken = []
#: Every NVDA message box that was shown (so tests can auto-answer them).
message_boxes = []
#: Answers returned by the stubbed message boxes, in order.
message_box_answers = []


def install(config_path=None):
	"""Install the stub modules into ``sys.modules``."""
	if getattr(sys.modules.get("gui"), "__nvda_stub__", False):
		return

	config_path = config_path or os.path.join(os.path.expanduser("~"), ".karaoke-nvda-test")

	# -- logHandler --------------------------------------------------------
	logHandler = types.ModuleType("logHandler")
	logHandler.log = logging.getLogger("nvda-stub")
	sys.modules["logHandler"] = logHandler

	# -- addonHandler ------------------------------------------------------
	addonHandler = types.ModuleType("addonHandler")

	def initTranslation():
		# NVDA installs ``_`` into the *calling module's* namespace, pointing at
		# the add-on's own catalogue (see addonHandler.initTranslation). Mirror
		# that here so ``from .i18n import _`` works under the stub too.
		import inspect

		frame = inspect.currentframe().f_back
		module = inspect.getmodule(frame)
		if module is not None:
			module._ = lambda message, *args, **kwargs: message
			module.ngettext = lambda singular, plural, count: singular if count == 1 else plural
		builtins._ = lambda message, *args, **kwargs: message

	addonHandler.initTranslation = initTranslation
	sys.modules["addonHandler"] = addonHandler

	# -- globalVars --------------------------------------------------------
	globalVars = types.ModuleType("globalVars")
	globalVars.appArgs = types.SimpleNamespace(configPath=config_path)
	globalVars.appPid = os.getpid()
	sys.modules["globalVars"] = globalVars

	NVDAState = types.ModuleType("NVDAState")
	NVDAState.WritePaths = types.SimpleNamespace(configDir=config_path)
	sys.modules["NVDAState"] = NVDAState

	# -- config ------------------------------------------------------------
	config = types.ModuleType("config")

	class Conf(dict):
		def __init__(self):
			super().__init__()
			self.spec = {}

	config.conf = Conf()
	sys.modules["config"] = config

	# -- speech ------------------------------------------------------------
	speech = types.ModuleType("speech")

	def speakMessage(text, priority=None):
		spoken.append(str(text))

	speech.speakMessage = speakMessage
	sys.modules["speech"] = speech

	# -- ui ----------------------------------------------------------------
	ui = types.ModuleType("ui")

	def message(text, speechPriority=None, brailleText=None):
		spoken.append(str(text))

	ui.message = message
	sys.modules["ui"] = ui

	# -- gui, gui.guiHelper, gui.nvdaControls, gui.settingsDialogs ---------
	gui = types.ModuleType("gui")
	gui.__nvda_stub__ = True

	def messageBox(message, caption="NVDA", style=wx.OK | wx.ICON_ERROR, parent=None):
		message_boxes.append(str(message))
		if message_box_answers:
			return message_box_answers.pop(0)
		return wx.OK

	gui.messageBox = messageBox

	guiHelper = types.ModuleType("gui.guiHelper")

	class LabeledControlHelper:
		def __init__(self, parent, labelText, wxCtrlClass, **kwargs):
			self.label = wx.StaticText(parent, label=labelText)
			self.control = wxCtrlClass(parent, **kwargs)
			self.sizer = wx.BoxSizer(wx.HORIZONTAL)
			self.sizer.Add(self.label, flag=wx.ALIGN_CENTER_VERTICAL)
			self.sizer.Add(self.control, proportion=1, flag=wx.EXPAND | wx.LEFT, border=6)

	class BoxSizerHelper:
		def __init__(self, parent, orientation=None, sizer=None):
			self._parent = parent
			self.sizer = sizer if sizer is not None else wx.BoxSizer(orientation or wx.VERTICAL)
			self._hasItem = False

		def addItem(self, item, **kwargs):
			if isinstance(item, BoxSizerHelper):
				item = item.sizer
			if self._hasItem and self.sizer.GetOrientation() == wx.VERTICAL:
				self.sizer.AddSpacer(8)
			self.sizer.Add(item, **kwargs)
			self._hasItem = True
			return item

		def addLabeledControl(self, labelText, wxCtrlClass, **kwargs):
			labeled = LabeledControlHelper(self._parent, labelText, wxCtrlClass, **kwargs)
			if issubclass(wxCtrlClass, (wx.ListBox, wx.ListCtrl, wx.TreeCtrl)):
				self.addItem(labeled.sizer, flag=wx.EXPAND, proportion=1)
			else:
				self.addItem(labeled.sizer, flag=wx.EXPAND)
			return labeled.control

		def addDialogDismissButtons(self, buttons, separated=False):
			if isinstance(buttons, int):
				self.addItem(self._parent.CreateButtonSizer(buttons), flag=wx.ALIGN_RIGHT)
			return buttons

	guiHelper.BoxSizerHelper = BoxSizerHelper
	guiHelper.LabeledControlHelper = LabeledControlHelper
	gui.guiHelper = guiHelper
	sys.modules["gui.guiHelper"] = guiHelper

	nvdaControls = types.ModuleType("gui.nvdaControls")

	class SelectOnFocusSpinCtrl(wx.SpinCtrl):
		def __init__(self, parent, **kwargs):
			super().__init__(parent, **kwargs)

	nvdaControls.SelectOnFocusSpinCtrl = SelectOnFocusSpinCtrl
	gui.nvdaControls = nvdaControls
	sys.modules["gui.nvdaControls"] = nvdaControls

	settingsDialogs = types.ModuleType("gui.settingsDialogs")

	class SettingsPanel(wx.Panel):
		title = ""

		def __init__(self, parent):
			super().__init__(parent)
			self._buildGui()

		def _buildGui(self):
			self.mainSizer = wx.BoxSizer(wx.VERTICAL)
			self.settingsSizer = wx.BoxSizer(wx.VERTICAL)
			self.makeSettings(self.settingsSizer)
			self.mainSizer.Add(self.settingsSizer, flag=wx.ALL | wx.EXPAND, border=8)
			self.mainSizer.Fit(self)
			self.SetSizer(self.mainSizer)

		def makeSettings(self, sizer):
			raise NotImplementedError

		def onSave(self):
			raise NotImplementedError

	settingsDialogs.SettingsPanel = SettingsPanel

	class NVDASettingsDialog:
		categoryClasses = []  # noqa: RUF012 - mirrors NVDA's own class attribute

	settingsDialogs.NVDASettingsDialog = NVDASettingsDialog
	gui.settingsDialogs = settingsDialogs
	sys.modules["gui.settingsDialogs"] = settingsDialogs

	#: Filled in by the smoke test: a stand-in for NVDA's main frame.
	gui.mainFrame = None
	sys.modules["gui"] = gui

	# -- scriptHandler -----------------------------------------------------
	scriptHandler = types.ModuleType("scriptHandler")

	def script(**kwargs):
		def decorator(func):
			func.__script_metadata__ = kwargs
			return func

		return decorator

	scriptHandler.script = script
	sys.modules["scriptHandler"] = scriptHandler

	# -- globalPluginHandler ----------------------------------------------
	globalPluginHandler = types.ModuleType("globalPluginHandler")

	class GlobalPlugin:
		scriptCategory = ""

		def terminate(self):
			pass

	globalPluginHandler.GlobalPlugin = GlobalPlugin
	sys.modules["globalPluginHandler"] = globalPluginHandler


def create_main_frame():
	"""Create the ``gui.mainFrame`` stand-in and return it."""
	gui = sys.modules["gui"]

	frame = wx.Frame(None, title="NVDA stub main frame")

	class SysTrayIcon:
		def __init__(self, frame):
			self.frame = frame
			self.toolsMenu = wx.Menu()

		def Bind(self, *args, **kwargs):
			pass

	frame.sysTrayIcon = SysTrayIcon(frame)
	gui.mainFrame = frame
	return frame


def addon_path():
	"""Directory that must be on ``sys.path`` to import the add-on package."""
	return str(Path(__file__).resolve().parent.parent / "addon" / "globalPlugins")
