#!/usr/bin/env python3
"""Verify every NVDA API the add-on uses against a checkout of the NVDA source.

The add-on can only be executed inside NVDA on Windows, so this script is the
static half of the verification: it resolves each imported module to its source
file in the NVDA repository and checks that the attribute the add-on touches is
defined (or re-exported) there.

Usage::

    python tools/check_nvda_api.py /path/to/nvda-source-release

Exit code 0 means every symbol was found.
"""

import re
import sys
from pathlib import Path

#: module -> path inside the NVDA repository
MODULE_FILES = {
	"globalPluginHandler": "source/globalPluginHandler.py",
	"scriptHandler": "source/scriptHandler.py",
	"addonHandler": "source/addonHandler/__init__.py",
	"gui": "source/gui/__init__.py",
	"gui.guiHelper": "source/gui/guiHelper.py",
	"gui.nvdaControls": "source/gui/nvdaControls.py",
	"gui.settingsDialogs": "source/gui/settingsDialogs.py",
	"speech": "source/speech/__init__.py",
	"ui": "source/ui.py",
	"config": "source/config/__init__.py",
	"globalVars": "source/globalVars.py",
	"NVDAState": "source/NVDAState.py",
}

#: (module, attribute, human readable purpose)
REQUIRED: list[tuple[str, str, str]] = [
	("globalPluginHandler", "GlobalPlugin", "base class of the add-on"),
	("scriptHandler", "script", "decorator that registers the add-on's command"),
	("addonHandler", "initTranslation", "loads the gettext catalogue"),
	("addonHandler", "ngettext", "translates the suggestion count plural"),
	("gui", "mainFrame", "parent window and NVDA menu bar"),
	("gui", "messageBox", "confirmation and error dialogs"),
	("gui.guiHelper", "BoxSizerHelper", "settings panel layout"),
	("gui.nvdaControls", "SelectOnFocusSpinCtrl", "timing offset spin control"),
	("gui.settingsDialogs", "SettingsPanel", "base class of the settings panel"),
	("gui.settingsDialogs", "NVDASettingsDialog", "settings category registry"),
	("speech", "speakMessage", "karaoke voice output"),
	("ui", "message", "spoken status messages"),
	("config", "conf", "persistent add-on configuration"),
	("NVDAState", "WritePaths", "location of the NVDA configuration directory"),
]

EXTRA: list[tuple[str, str, str]] = [
	(
		"source/gui/__init__.py",
		r"\bself\.toolsMenu\b",
		"gui.mainFrame.sysTrayIcon.toolsMenu",
	),
	(
		"source/gui/settingsDialogs.py",
		r"categoryClasses\s*:\s*list",
		"gui.settingsDialogs.NVDASettingsDialog.categoryClasses",
	),
]


def definition_patterns(attribute):
	"""Regexes that count as evidence for ``attribute`` in an NVDA source file.

	The last pattern is deliberately unanchored: NVDA installs some names as
	*string literals* rather than as definitions, for example
	``addonHandler.initTranslation`` builds
	``{translations.ngettext: "ngettext", ...}`` and then does
	``setattr(module, installAs, funcName)``. Requiring the quote at the start
	of the line would report those names as missing.
	"""
	return [
		rf"^\s*def {re.escape(attribute)}\b",
		rf"^\s*class {re.escape(attribute)}\b",
		rf"^\s*{re.escape(attribute)}\s*[:=]",
		rf'^\s*"{re.escape(attribute)}"',
		rf"^\s*{re.escape(attribute)},\s*$",
		rf'"{re.escape(attribute)}"',
	]


def main():
	if len(sys.argv) != 2:
		raise SystemExit(__doc__)
	root = Path(sys.argv[1]).resolve()
	if not (root / "source").is_dir():
		raise SystemExit(f"{root} does not look like an NVDA checkout")

	failures = []
	version_file = root / "source" / "buildVersion.py"
	version_text = version_file.read_text(encoding="utf-8", errors="replace") if version_file.exists() else ""
	parts = dict(re.findall(r"^version_(year|major|minor)\s*=\s*(\d+)", version_text, re.MULTILINE))
	version = ".".join(parts[key] for key in ("year", "major", "minor")) if len(parts) == 3 else "unknown"
	print(f"NVDA source: {root}")
	print(f"version:     {version}")
	print()

	for module, attribute, purpose in REQUIRED:
		relative = MODULE_FILES[module]
		path = root / relative
		if not path.exists():
			failures.append(f"{module}.{attribute}: {relative} missing")
			print(f"FAIL  {module}.{attribute:<30} ({purpose})")
			continue
		text = path.read_text(encoding="utf-8", errors="replace")
		if any(re.search(pattern, text, re.MULTILINE) for pattern in definition_patterns(attribute)):
			print(f"ok    {module}.{attribute:<30} ({purpose})")
		else:
			failures.append(f"{module}.{attribute} not found in {relative}")
			print(f"FAIL  {module}.{attribute:<30} ({purpose})")

	print()
	for relative, pattern, label in EXTRA:
		path = root / relative
		text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
		if re.search(pattern, text):
			print(f"ok    {label}")
		else:
			failures.append(f"{label} not found in {relative}")
			print(f"FAIL  {label}")

	print()
	if failures:
		print(f"{len(failures)} symbol(s) not verified:")
		for failure in failures:
			print("  - " + failure)
		return 1
	print(f"All {len(REQUIRED) + len(EXTRA)} NVDA API usages verified against this checkout.")
	return 0


if __name__ == "__main__":
	sys.exit(main())
