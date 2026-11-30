"""Local lyrics cache.

Every fetched song is stored as a small JSON file in the configured cache
folder, so a cached title can be displayed - karaoke included - without any
network access. The cache is the *library for offline use*; "save as
document" is the export for other applications.
"""

import json
from pathlib import Path

try:
	from logHandler import log
except ImportError:  # pragma: no cover - only outside NVDA
	import logging

	log = logging.getLogger(__name__)

from . import core


def cache_directory():
	"""Directory holding the cached songs (from the add-on settings)."""
	from . import settings

	return Path(settings.cacheDirectory())


def _directory(directory):
	return Path(directory) if directory is not None else cache_directory()


def cache_files(directory=None):
	"""All ``*.json`` cache files, sorted by name; never raises."""
	base = _directory(directory)
	try:
		return sorted(base.glob("*.json"))
	except OSError as exc:
		log.warning("cache directory unreadable: %s", exc)
		return []


def file_count(directory=None):
	"""Number of files currently in the cache."""
	return len(cache_files(directory))


def load_index(directory=None):
	"""Every song kept in the local cache, sorted by artist/title."""
	records = []
	for path in cache_files(directory):
		try:
			data = json.loads(path.read_text(encoding="utf-8"))
		except (OSError, ValueError) as exc:
			log.warning("cache entry unreadable (%s): %s", path.name, exc)
			continue
		if not isinstance(data, dict) or not data.get("lines"):
			continue
		data["from_cache"] = True
		records.append(data)
	records.sort(key=lambda item: core.fold(f"{item.get('artist') or ''} {item.get('title') or ''}"))
	return records


def cache_hits(query, directory=None):
	"""Cached songs matching the typed text."""
	return [record for record in load_index(directory) if core.match_record(record, query)]


def path_for(record, directory=None):
	"""Path of the cache file belonging to ``record``."""
	key = core.cache_key(record.get("artist"), record.get("title"), record.get("album"))
	return _directory(directory) / f"{key}.json"


def load(record, directory=None):
	"""Return the cached lyrics for ``record``, or ``None``."""
	path = path_for(record, directory)
	try:
		if not path.exists():
			return None
		data = json.loads(path.read_text(encoding="utf-8"))
	except (OSError, ValueError) as exc:
		log.warning("cache unreadable: %s", exc)
		return None
	if isinstance(data, dict) and data.get("lines"):
		return data
	return None


def save(record, result, directory=None):
	"""Write ``result`` to the cache; returns ``True`` on success."""
	path = path_for(record, directory)
	try:
		path.parent.mkdir(parents=True, exist_ok=True)
		path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
		return True
	except OSError as exc:
		log.warning("writing the cache failed: %s", exc)
		return False


def clear(directory=None):
	"""Delete every cached song. Returns ``(removed, failed)``."""
	removed = 0
	failed = 0
	for path in cache_files(directory):
		try:
			path.unlink()
			removed += 1
		except OSError as exc:
			log.warning("could not delete %s: %s", path.name, exc)
			failed += 1
	return removed, failed
