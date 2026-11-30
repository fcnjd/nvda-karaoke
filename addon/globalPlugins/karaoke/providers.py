"""Online lyric lookup.

Two key-less public sources are used:

* the **lrcmux** aggregator (``https://api.lrcmux.dev``), which usually
  returns line- or word-synchronised timestamps and is therefore tried first;
* **LRCLIB** (``https://lrclib.net``) for the live search list and as the
  fallback when lrcmux has nothing.

``requests`` is bundled with NVDA, so no third-party package has to be
shipped inside the add-on.
"""

import requests

from . import i18n  # noqa: F401  (installs _())
from . import core

LRCLIB_SEARCH_URL = "https://lrclib.net/api/search"
LRCLIB_GET_URL = "https://lrclib.net/api/get"
LRCMUX_GET_URL = "https://api.lrcmux.dev/get"

#: Identify the add-on politely; some providers ask for a descriptive agent.
USER_AGENT = "karaoke-nvda/1.0 (NVDA screen reader add-on)"

REQUEST_TIMEOUT = 7

#: How many search hits are kept from the LRCLIB search endpoint.
SEARCH_LIMIT = 20


def search(query, limit=SEARCH_LIMIT, session=None):
	"""Search LRCLIB for ``query`` and return normalised record dicts.

	Raises ``requests.RequestException`` on network problems; the caller
	decides whether that is worth reporting to the user.
	"""
	if not query:
		return []
	requester = session or requests
	response = requester.get(
		LRCLIB_SEARCH_URL,
		params={"q": query},
		headers={"User-Agent": USER_AGENT},
		timeout=REQUEST_TIMEOUT,
	)
	if response.status_code != 200:
		return []
	try:
		data = response.json()
	except ValueError:
		return []

	results = []
	seen = set()
	for record in data or []:
		title = record.get("trackName") or record.get("name") or ""
		artist = record.get("artistName") or ""
		key = (artist.lower(), title.lower())
		if key in seen:
			continue
		seen.add(key)
		results.append(
			{
				"title": title,
				"artist": artist,
				"album": record.get("albumName") or "",
				"duration": record.get("duration"),
			}
		)
		if len(results) >= limit:
			break
	return results


def fetch_online(record, session=None):
	"""Fetch the lyrics for ``record``; lrcmux first, LRCLIB as fallback.

	Returns a dict with ``source``, ``lines``, ``title``, ``artist``,
	``album`` and ``duration``, or ``None`` when nothing was found.
	"""
	artist = record.get("artist") or ""
	title = record.get("title") or ""
	album = record.get("album") or ""
	duration = record.get("duration")

	result = fetch_lrcmux(artist, title, album, duration, session=session)
	if result and result.get("lines"):
		return result
	return fetch_lrclib(artist, title, album, duration, session=session)


def fetch_lrcmux(artist, title, album, duration, session=None):
	"""Fetch synchronised lyrics from the lrcmux aggregator."""
	params = {}
	if artist:
		params["artist"] = artist
	if title:
		params["title"] = title
	if album:
		params["album"] = album
	if duration:
		try:
			params["duration"] = int(float(duration))
		except (TypeError, ValueError):
			pass
	if not params:
		return None
	requester = session or requests
	try:
		response = requester.get(
			LRCMUX_GET_URL,
			params=params,
			headers={"User-Agent": USER_AGENT},
			timeout=REQUEST_TIMEOUT,
		)
	except requests.RequestException:
		return None
	if response.status_code != 200:
		return None
	try:
		data = response.json()
	except ValueError:
		return None

	lines = core.normalize_lines(data.get("lines"))
	if not lines:
		return None
	track = data.get("track") or {}
	meta = data.get("meta") or {}
	source = (meta.get("source") or {}).get("name") or "lrcmux"
	level = meta.get("level")
	return {
		"source": f"{source} (lrcmux, {level})" if level else f"{source} (lrcmux)",
		"lines": lines,
		"title": track.get("title") or title,
		"artist": track.get("artist") or artist,
		"album": track.get("album") or album,
		"duration": track.get("duration") or duration,
	}


def fetch_lrclib(artist, title, album, duration, session=None):
	"""Fetch lyrics from LRCLIB (synchronised when available, else plain)."""
	params = {}
	if artist:
		params["artist_name"] = artist
	if title:
		params["track_name"] = title
	if album:
		params["album_name"] = album
	if duration:
		try:
			params["duration"] = int(float(duration))
		except (TypeError, ValueError):
			pass
	if not params:
		return None
	requester = session or requests
	try:
		response = requester.get(
			LRCLIB_GET_URL,
			params=params,
			headers={"User-Agent": USER_AGENT},
			timeout=REQUEST_TIMEOUT,
		)
	except requests.RequestException:
		return None
	if response.status_code != 200:
		return None
	try:
		data = response.json()
	except ValueError:
		return None

	lines = core.parse_lrc(data.get("syncedLyrics"))
	source = "LRCLIB (synchronised)"
	if not lines:
		plain = data.get("plainLyrics") or ""
		if not plain:
			return None
		lines = [{"text": line.strip(), "start": None, "end": None} for line in plain.splitlines() if line.strip()]
		source = "LRCLIB (text)"
	return {
		"source": source,
		"lines": lines,
		"title": data.get("trackName") or title,
		"artist": data.get("artistName") or artist,
		"album": data.get("albumName") or album,
		"duration": data.get("duration") or duration,
	}
