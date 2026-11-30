"""Checks the German catalogue that ships with the add-on.

Skips gracefully when the catalogue has not been built yet (``scons``).
"""

import gettext
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PO = ROOT / "addon" / "locale" / "de" / "LC_MESSAGES" / "nvda.po"
MO = ROOT / "addon" / "locale" / "de" / "LC_MESSAGES" / "nvda.mo"


def parse_po(text):
	entries = {}
	msgid = msgstr = None
	field = None
	for line in text.splitlines():
		if line.startswith("msgid "):
			if field == "msgstr" and msgid:
				entries[msgid] = msgstr
			field = "msgid"
			msgid = line[6:].strip()[1:-1]
			msgstr = ""
		elif line.startswith("msgstr "):
			field = "msgstr"
			msgstr = line[7:].strip()[1:-1]
		elif line.startswith('"') and field:
			value = line.strip()[1:-1].replace('\\"', '"').replace("\\n", "\n")
			if field == "msgid":
				msgid += value
			else:
				msgstr += value
	if field == "msgstr" and msgid:
		entries[msgid] = msgstr
	return entries


@pytest.mark.skipif(not PO.exists(), reason="German catalogue not generated yet")
def test_catalogue_is_complete():
	entries = parse_po(PO.read_text(encoding="utf-8"))
	assert len(entries) > 60
	untranslated = sorted(key for key, value in entries.items() if not value.strip())
	assert untranslated == [], f"untranslated: {untranslated}"


@pytest.mark.skipif(not PO.exists(), reason="German catalogue not generated yet")
def test_catalogue_passes_msgfmt_check():
	result = subprocess.run(
		["msgfmt", "--check", "-o", "/dev/null", str(PO)],
		capture_output=True,
		text=True,
		check=False,
	)
	assert result.returncode == 0, result.stderr


@pytest.mark.skipif(not MO.exists(), reason="run 'scons' first to compile the catalogue")
def test_translations_resolve():
	with MO.open("rb") as handle:
		translation = gettext.GNUTranslations(handle)
	assert translation.gettext("Karaoke") == "Karaoke"
	assert translation.gettext("&File") == "&Datei"
	assert translation.gettext("Source: {source}").format(source="LRCLIB") == "Quelle: LRCLIB"
	assert translation.gettext("Loading lyrics ...") == "Liedtext wird geladen …"


def test_placeholder_names_survive_translation():
	"""Every ``{placeholder}`` of the source string must exist in the translation."""
	entries = parse_po(PO.read_text(encoding="utf-8"))
	for msgid, msgstr in entries.items():
		if not msgstr:
			continue
		source_names = set(re.findall(r"\{(\w+)\}", msgid))
		translated_names = set(re.findall(r"\{(\w+)\}", msgstr))
		assert translated_names == source_names, f"placeholder mismatch for {msgid!r}: {msgstr!r}"
