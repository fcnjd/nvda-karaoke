#!/usr/bin/env python3
"""Live check of the two lyric providers used by the add-on.

Runs with plain Python (the ``requests`` package is all that is needed) and
talks to the real public APIs::

    python tests/live_providers.py

The first part is a pure parser test against captured payloads, so it works
offline. The second part does real network calls and reports failures instead
of hiding them.
"""

import sys
import types
from pathlib import Path

KARAOKE_DIR = Path(__file__).resolve().parent.parent / "addon" / "globalPlugins" / "karaoke"

# Register a bare package so the add-on's relative imports work without
# executing ``karaoke/__init__.py`` (which needs NVDA and wxPython).
_package = types.ModuleType("karaoke")
_package.__path__ = [str(KARAOKE_DIR)]
sys.modules["karaoke"] = _package

import karaoke.core as core  # noqa: E402
import karaoke.providers as providers  # noqa: E402

results = []


def check(name, condition, detail=""):
	ok = bool(condition)
	results.append((name, ok))
	print(("PASS  " if ok else "FAIL  ") + name + ("" if ok or not detail else f"  -> {detail!r}"))


class FakeResponse:
	def __init__(self, payload, status_code=200):
		self._payload = payload
		self.status_code = status_code

	def json(self):
		return self._payload


class FakeSession:
	"""Returns canned payloads per URL, so the parsing can be tested offline."""

	def __init__(self, payloads):
		self.payloads = payloads
		self.calls = []

	def get(self, url, params=None, headers=None, timeout=None):
		self.calls.append((url, params))
		return FakeResponse(self.payloads.get(url, {}), self.payloads.get(url + "#status", 200))


def main():
	# -- offline parsing ---------------------------------------------------
	lrc = "[00:12.00]Line one\n[00:15.30]Line two\n"
	lrclib_payload = {
		"trackName": "Test",
		"artistName": "Artist",
		"albumName": "Album",
		"duration": 95,
		"syncedLyrics": lrc,
		"plainLyrics": "Line one\nLine two\n",
	}
	lrcmux_payload = {
		"track": {"title": "Test", "artist": "Artist", "album": "Album", "duration": 95},
		"meta": {"source": {"name": "Deezer"}, "level": "word"},
		"lines": [{"text": "Line one", "start": 12000, "end": 15300}, {"text": "Line two", "start": 15300}],
	}
	session = FakeSession(
		{
			providers.LRCLIB_SEARCH_URL: [
				{"trackName": "Test", "artistName": "Artist", "albumName": "Album", "duration": 95},
				{"trackName": "Test", "artistName": "Artist", "albumName": "Album", "duration": 95},
			],
			providers.LRCLIB_GET_URL: lrclib_payload,
			providers.LRCMUX_GET_URL: lrcmux_payload,
		},
	)
	records = providers.search("test", session=session)
	check("LRCLIB search de-duplicates by artist/title", len(records) == 1, records)
	result = providers.fetch_lrcmux("Artist", "Test", "Album", 95, session=session)
	check("lrcmux payload parsed", result is not None and len(result["lines"]) == 2, result and result.get("source"))
	check("lrcmux source string", result["source"] == "Deezer (lrcmux, word)", result["source"])
	result = providers.fetch_lrclib("Artist", "Test", "Album", 95, session=session)
	check("LRCLIB synced lyrics parsed", result is not None and result["lines"][0]["start"] == 12000, result)
	check("LRCLIB source string", result["source"] == "LRCLIB (synchronised)", result["source"])

	# -- live network ------------------------------------------------------
	print()
	print("Live network checks (these need internet access):")
	try:
		records = providers.search("Creep Radiohead")
	except Exception as exc:  # noqa: BLE001
		check("live LRCLIB search", False, exc)
	else:
		check("live LRCLIB search returns hits", len(records) > 0, len(records))
		if records:
			print(f"       first hit: {records[0]['artist']} – {records[0]['title']}")

	synced_any = False
	for artist, title in (("Radiohead", "Creep"), ("Adele", "Hello")):
		try:
			result = providers.fetch_online({"artist": artist, "title": title, "album": "", "duration": None})
		except Exception as exc:  # noqa: BLE001
			check(f"live fetch {artist} - {title}", False, exc)
			continue
		lines = (result or {}).get("lines") or []
		synced = sum(1 for line in lines if line.get("start") is not None)
		check(f"live fetch {artist} - {title} returns lines", len(lines) > 0, len(lines))
		synced_any = synced_any or synced > 0
		print(f"       {artist} - {title}: {result.get('source')}, {len(lines)} lines, {synced} with timestamps")
	check("at least one live source is synchronised", synced_any)

	failed = [name for name, ok in results if not ok]
	print()
	print(f"{len(results) - len(failed)}/{len(results)} checks passed")
	return 1 if failed else 0


if __name__ == "__main__":
	sys.exit(main())
