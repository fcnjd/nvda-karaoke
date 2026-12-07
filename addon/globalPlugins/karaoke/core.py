"""Pure helper functions of the Karaoke add-on.

This module deliberately imports *no* NVDA and *no* wxPython modules, so it can
be tested with plain Python on any machine. The NVDA glue lives in
``__init__.py``, the wx GUI in ``window.py``.
"""

import hashlib
import re
import unicodedata

# [mm:ss.xx] or [mm:ss:xx] (LRC line timestamp)
_LRC_LINE = re.compile(r"\[(\d{1,3}):(\d{1,2}(?:[.:]\d{1,3})?)\]")
# <mm:ss.xx> (word timestamp from word-synchronised / enhanced LRC)
_LRC_WORD = re.compile(r"<\d{1,3}:\d{1,2}(?:[.:]\d{1,3})?>")

# Labels used when building the document. They are passed in already
# translated by the caller (this module must stay free of NVDA imports); the
# values here are the English source strings.
DEFAULT_LABELS = {
	"source": "Source: {source}",
	"sync_available": "Karaoke mode available.",
	"sync_unavailable": "No timestamps - sing-along is not possible.",
}

# ---------------------------------------------------------------------------
# Timestamps
# ---------------------------------------------------------------------------


def lrc_timestamp_to_ms(minutes, seconds):
	"""Convert an LRC timestamp (minutes, seconds) to milliseconds.

	``seconds`` may be a plain number (``02.50``), a decimal comma
	(``02,50``) or the ``ss:xx`` frame form (``02:50``); in the frame form the
	part after the colon is a fraction of a second.
	"""
	text = str(seconds).replace(",", ".")
	if ":" in text:
		whole, _separator, fraction = text.partition(":")
		value = float(whole or 0) + float(f"0.{fraction}") if fraction else float(whole or 0)
	else:
		value = float(text)
	return int((int(minutes) * 60 + value) * 1000)


def _fill_ends(lines):
	"""Fill missing ``end`` values with the ``start`` of the next line.

	Existing ``end`` values are left untouched.
	"""
	next_start = None
	for line in reversed(lines):
		if line.get("start") is not None:
			if next_start is not None and line.get("end") is None:
				line["end"] = next_start
				line["end_filled"] = True
			next_start = line["start"]


def parse_lrc(text):
	"""Turn LRC text into a list of ``{text, start, end}`` (ms).

	``start``/``end`` stay ``None`` when a line carries no timestamp.
	Word timestamps (``<mm:ss.xx>``) are stripped; the line timestamp counts.
	"""
	lines = []
	if not text:
		return lines
	for raw in text.splitlines():
		stamps = _LRC_LINE.findall(raw)
		body = _LRC_LINE.sub("", raw)
		body = _LRC_WORD.sub("", body).strip()
		if not stamps:
			if body:
				lines.append({"text": body, "start": None, "end": None})
			continue
		start = lrc_timestamp_to_ms(*stamps[0])
		lines.append({"text": body, "start": start, "end": None})
	_fill_ends(lines)
	return lines


def normalize_lines(raw_lines):
	"""Normalise lrcmux JSON lines ``{text,start,end}``.

	lrcmux returns ``start``/``end`` in **milliseconds** according to its
	OpenAPI schema.
	"""
	lines = []
	for entry in raw_lines or []:
		text = (entry.get("text") or "").strip()
		start = _to_ms(entry.get("start"))
		end = _to_ms(entry.get("end"))
		if not text and start is None:
			continue
		lines.append({"text": text, "start": start, "end": end})
	_fill_ends(lines)
	return lines


def _to_ms(value):
	"""Robustly convert a millisecond value to ``int`` (``None`` stays ``None``)."""
	if value is None:
		return None
	try:
		return round(float(value))
	except (TypeError, ValueError):
		return None


# ---------------------------------------------------------------------------
# Document building and karaoke
# ---------------------------------------------------------------------------


def format_duration(seconds):
	"""Format seconds as ``m:ss`` (empty string when the duration is missing)."""
	if seconds in (None, ""):
		return ""
	try:
		seconds = int(float(seconds))
	except (TypeError, ValueError):
		return ""
	return f"{seconds // 60}:{seconds % 60:02d}"


def build_document(title, artist, album=None, duration=None, source=None, lines=None, labels=None):
	"""Build the display lines and the karaoke mapping.

	Returns ``(doc_lines, karaoke_map, offset)``:

	* ``doc_lines``   - one paragraph per entry (header + lyrics)
	* ``karaoke_map`` - list of ``{start, end, line, text}`` (stamped lines only)
	* ``offset``      - number of header lines, i.e. paragraph index =
	  offset + lyric line index

	``labels`` carries the translated header labels; missing keys fall back to
	the English source strings in :data:`DEFAULT_LABELS`.
	"""
	lines = lines or []
	text_labels = dict(DEFAULT_LABELS)
	if labels:
		text_labels.update(labels)
	has_sync = any(line.get("start") is not None for line in lines)

	header = [title or "", artist or ""]
	meta = []
	if album:
		meta.append(album)
	if duration:
		meta.append(format_duration(duration))
	if source:
		meta.append(text_labels["source"].format(source=source))
	header.append(" · ".join(meta))
	header.append(text_labels["sync_available"] if has_sync else text_labels["sync_unavailable"])
	header.append("")

	offset = len(header)
	doc_lines = list(header)
	karaoke_map = []
	for index, line in enumerate(lines):
		text = line.get("text") or ""
		doc_lines.append(text)
		if line.get("start") is not None:
			karaoke_map.append(
				{
					"start": int(line["start"]),
					"end": int(line["end"]) if line.get("end") is not None else None,
					"end_filled": bool(line.get("end_filled")),
					"line": offset + index,
					"text": text,
				}
			)
	return doc_lines, karaoke_map, offset


def is_read_ahead(entry, elapsed_ms):
	"""Whether the displayed line has not reached its own start yet."""
	return entry.get("start") is not None and entry["start"] > elapsed_ms


def current_line_index(karaoke_map, elapsed_ms, smart_skip=True):
	"""Index of the line to show; optionally use real preceding ends for Smart Skip."""
	index = -1
	for position, entry in enumerate(karaoke_map):
		start = entry.get("start")
		if start is None:
			continue
		ready = start
		if smart_skip and position > 0:
			previous = karaoke_map[position - 1]
			if (
				not previous.get("end_filled", True)
				and previous.get("end") is not None
				and previous["end"] >= previous.get("start", previous["end"])
			):
				ready = min(start, previous["end"])
		if elapsed_ms >= ready:
			index = position
	return index


# ---------------------------------------------------------------------------
# Cache and file names
# ---------------------------------------------------------------------------


def cache_key(artist, title, album=None):
	"""Stable cache key built from artist, title and album."""
	parts = [
		(artist or "").strip().lower(),
		(title or "").strip().lower(),
		(album or "").strip().lower(),
	]
	raw = "|".join(parts)
	return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def sanitize_filename(name, fallback="lyrics"):
	"""Turn a title into a usable file name (without extension)."""
	name = re.sub(r'[\\/:*?"<>|\r\n\t]', "_", name or "").strip()
	name = re.sub(r"_{2,}", "_", name)
	return name[:120].strip("_. ") or fallback


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------


def fold(text):
	"""Lower-case, drop accents and punctuation so spelling variants match.

	"Mendes - Senorita" and "Mendes – Señorita" fold to the same text, and a
	compact spelling without spaces also matches (so "acdc" finds "AC/DC").
	"""
	if not text:
		return ""
	decomposed = unicodedata.normalize("NFKD", str(text))
	without_accents = "".join(char for char in decomposed if not unicodedata.combining(char))
	cleaned = "".join(char if char.isalnum() else " " for char in without_accents.casefold())
	return " ".join(cleaned.split())


def match_record(record, query):
	"""True when every word of ``query`` occurs in artist/title/album."""
	folded_query = fold(query)
	words = [word for word in folded_query.split() if word]
	if not words:
		return False
	haystack = fold(" ".join(str(record.get(key) or "") for key in ("artist", "title", "album")))
	if all(word in haystack for word in words):
		return True
	compact_query = folded_query.replace(" ", "")
	if len(compact_query) < 3:
		return False
	return compact_query in haystack.replace(" ", "")


def split_query(text):
	"""Split "artist - title" (or "artist – title") into its two parts."""
	for separator in (" - ", " – ", " — ", " by "):
		if separator in text:
			artist, title = text.split(separator, 1)
			return artist.strip(), title.strip()
	return "", text


def record_label(record, offline_marker="offline"):
	"""Human readable label for a search result."""
	artist = record.get("artist") or ""
	title = record.get("title") or ""
	if artist and title:
		label = f"{artist} – {title}"
	else:
		label = title or artist
	duration = format_duration(record.get("duration"))
	if duration:
		label += f" ({duration})"
	if record.get("from_cache") and offline_marker:
		label += f" · {offline_marker}"
	return label


def merge_results(online, local):
	"""Online hits first, then cached ones that are not already listed."""

	def key(record):
		return (fold(record.get("artist") or ""), fold(record.get("title") or ""))

	seen = {key(record) for record in online}
	merged = list(online)
	for record in local:
		if key(record) in seen:
			continue
		seen.add(key(record))
		merged.append(record)
	return merged
