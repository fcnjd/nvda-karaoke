#!/usr/bin/env python3
"""Generate the German catalogue for the Karaoke add-on from ``karaoke.pot``.

Run ``scons pot`` first, then::

    python tools/make_de_po.py

Strings that have no translation in :data:`GERMAN` are written with an empty
``msgstr`` so that ``msgattrib --untranslated`` keeps finding them.
"""

import re
from pathlib import Path

GERMAN = {
	"Karaoke": "Karaoke",
	"Lyrics": "Liedtext",
	"&Karaoke": "&Karaoke",
	"&Karaoke...": "&Karaoke...",
	"Search lyrics": "Liedtext suchen",
	"&Search:": "&Suchen:",
	"&Suggestions": "&Vorschläge",
	"Suggestions": "Vorschläge",
	"offline": "Offline",
	"Enter a title or pick a suggestion.": "Bitte einen Titel eingeben oder einen Vorschlag wählen.",
	"Ready. Use File, Search online to find a song.": "Bereit. Über Datei, Online suchen einen Titel finden.",
	"&File": "&Datei",
	"&Search online...": "&Online suchen...",
	"Re&load (no cache)": "neu &laden (ohne Cache)",
	"Save as &document...": "als &Dokument speichern...",
	"&Offline titles...": "&Offline-Titel...",
	"Reset cache...": "Cache lee&ren...",
	"&Close": "S&chließen",
	"Start": "&Start",
	"Stop": "Sto&pp",
	"Repeat line": "Zeile &wiederholen",
	"Read current line": "aktuelle Zeile &vorlesen",
	"Text later (+0.5 s)": "Text &später (+0,5 s)",
	"Text earlier (-0.5 s)": "Text &früher (-0,5 s)",
	"Reset timing offset": "Zeitversatz &zurücksetzen",
	"Scroll the lyrics": "&Mitscrollen",
	"Voice during playback": "Sprachausgabe beim &Mitlauf",
	"&Text": "&Text",
	"Find in lyrics...": "Im Liedtext &suchen...",
	"Find next": "&Weitersuchen",
	"Go to line...": "Zu &Zeile springen...",
	"Loading lyrics ...": "Liedtext wird geladen …",
	"Ready.": "Bereit.",
	"No lyrics found. Try another spelling or another suggestion.": (
		"Kein Liedtext gefunden. Andere Schreibweise oder einen anderen Vorschlag versuchen."
	),
	"Source: {source}": "Quelle: {source}",
	"Karaoke mode available.": "Karaoke-Modus verfügbar.",
	"No timestamps - sing-along is not possible.": "Kein Zeitstempel – Mitlaufen nicht möglich.",
	"Loaded {title} by {artist}: {count} lines.": "Geladen: {title} von {artist}, {count} Zeilen.",
	"unknown title": "unbekannter Titel",
	"unknown artist": "unbekannter Interpret",
	"Karaoke stopped.": "Karaoke gestoppt.",
	"No lyrics loaded.": "Kein Liedtext geladen.",
	"Text later.": "Text später.",
	"Text earlier.": "Text früher.",
	"Timing offset reset.": "Zeitversatz zurückgesetzt.",
	"Scrolling on.": "Mitscrollen an.",
	"Scrolling off.": "Mitscrollen aus.",
	"Voice output on.": "Sprachausgabe an.",
	"Voice output off.": "Sprachausgabe aus.",
	"No timestamps available for this title.": "Für diesen Titel liegen keine Zeitstempel vor.",
	"Text to find:": "Zu suchender Text:",
	"Find in lyrics": "Im Liedtext suchen",
	"Text not found.": "Text nicht gefunden.",
	"Line number (1 - {total}):": "Zeilennummer (1 - {total}):",
	"Go to line": "Zu Zeile springen",
	"No lyrics in the cache yet.": "Es sind noch keine Liedtexte im Cache.",
	"Saved titles": "Gespeicherte Titel",
	"Delete all {count} cached titles?": "Alle {count} gespeicherten Titel löschen?",
	"Reset cache": "Cache leeren",
	"Deleted {count} cached titles, {failed} failed.": (
		"{count} gespeicherte Titel gelöscht, {failed} fehlgeschlagen."
	),
	"Deleted {count} cached titles.": "{count} gespeicherte Titel gelöscht.",
	"No lyrics loaded yet.": "Es ist noch kein Liedtext geladen.",
	"lyrics": "Liedtext",
	"Saved as {name} in the {folder} folder.": "Gespeichert als {name} im Ordner {folder}.",
	"Saving failed: {error}": "Speichern fehlgeschlagen: {error}",
	"&Cache folder:": "&Cache-Ordner:",
	"Speak the &current line during karaoke playback": "Aktuelle Zeile beim &Mitlauf vorlesen",
	"&Scroll the lyrics automatically during karaoke playback": (
		"Liedtext beim Mitlauf automatisch &mitscrollen"
	),
	"Timing &offset (milliseconds):": "Zeit&versatz (Millisekunden):",
	"Opens the Karaoke window for searching and displaying song lyrics": (
		"Öffnet das Karaoke-Fenster zum Suchen und Anzeigen von Liedtexten"
	),
	"""Search song lyrics online, read them in a window with a menu bar and sing
along with the karaoke mode, which scrolls the text along by the LRC timestamps
of the song. Lyrics can be cached for offline use and saved as a plain text
document.""": """Songtexte im Internet suchen, in einem Fenster mit Menüleiste
anzeigen und im Karaoke-Modus anhand der LRC-Zeitstempel des Liedes mitsingen.
Liedtexte lassen sich für die Offline-Nutzung zwischenspeichern und als reine
Textdatei speichern.""",
	"""1.0.1: the add-on no longer occupies a key combination - the command
"Opens the Karaoke window for searching and displaying song lyrics" can be
assigned individually under Input gestures, category Karaoke.
1.0.0: first release: online lyric search and display, karaoke playback with
optional voice output, local offline cache and export as a text document.""": """1.0.1: Das Add-on belegt keine eigene Tastenkombination mehr - der Befehl
„Öffnet das Karaoke-Fenster zum Suchen und Anzeigen von Liedtexten“ lässt sich
unter Tastenbefehle in der Kategorie Karaoke individuell zuweisen.
1.0.0: Erste Version: Online-Suche und Anzeige von Liedtexten,
Karaoke-Wiedergabe mit optionaler Sprachausgabe, lokaler
Offline-Zwischenspeicher und Export als Textdokument.""",
}

HEADER = """msgid ""
msgstr ""
"Project-Id-Version: karaoke NVDA add-on\\n"
"Report-Msgid-Bugs-To: \\n"
"POT-Creation-Date: \\n"
"PO-Revision-Date: \\n"
"Last-Translator: Julian Dreykorn\\n"
"Language-Team: German\\n"
"Language: de\\n"
"MIME-Version: 1.0\\n"
"Content-Type: text/plain; charset=UTF-8\\n"
"Content-Transfer-Encoding: 8bit\\n"
"Plural-Forms: nplurals=2; plural=(n != 1);\\n"
"""


def parse_pot(text):
	"""Yield ``(comment_block, msgid)`` for every entry of a .pot file."""
	comments = []
	msgid = None
	in_msgid = False
	for line in text.splitlines():
		if line.startswith("#"):
			if msgid is None:
				comments.append(line)
			continue
		if line.startswith("msgid "):
			if msgid is not None:
				yield comments, msgid
				comments = []
			in_msgid = True
			msgid = _unquote(line[len("msgid ") :])
			continue
		if line.startswith("msgstr"):
			in_msgid = False
			continue
		if in_msgid and line.startswith('"'):
			msgid += _unquote(line)
	if msgid is not None:
		yield comments, msgid


def _unquote(line):
	return line.strip()[1:-1].replace('\\"', '"').replace("\\n", "\n")


def quote(value):
	parts = value.split("\n")
	if len(parts) == 1:
		return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
	lines = ['""']
	for index, part in enumerate(parts):
		escaped = part.replace("\\", "\\\\").replace('"', '\\"')
		suffix = "\\n" if index < len(parts) - 1 else ""
		lines.append(f'"{escaped}{suffix}"')
	return "\n".join(lines)


def main():
	root = Path(__file__).resolve().parent.parent
	pot = root / "karaoke.pot"
	target = root / "addon" / "locale" / "de" / "LC_MESSAGES" / "nvda.po"
	if not pot.exists():
		raise SystemExit(f"{pot} not found - run 'scons pot' first")

	entries = list(parse_pot(pot.read_text(encoding="utf-8")))
	out = [HEADER]
	translated = 0
	missing = []
	for comments, msgid in entries:
		if not msgid:
			continue
		german = GERMAN.get(msgid)
		if german is None:
			missing.append(msgid)
			german = ""
		else:
			translated += 1
		out.append("")
		out.extend(comments)
		out.append(f"msgid {quote(msgid)}")
		out.append(f"msgstr {quote(german)}")
	out.append("")

	target.parent.mkdir(parents=True, exist_ok=True)
	target.write_text("\n".join(out), encoding="utf-8")
	print(f"{translated}/{len([m for _c, m in entries if m])} strings translated -> {target.relative_to(root)}")
	if missing:
		print("untranslated:")
		for msgid in missing:
			print("  - " + re.sub(r"\s+", " ", msgid)[:80])


if __name__ == "__main__":
	main()
