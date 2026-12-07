"""Unit tests for the pure logic of the Karaoke add-on.

These run with plain Python (no NVDA, no wxPython): the module under test
must stay free of NVDA imports.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "addon" / "globalPlugins" / "karaoke"))

import core

SYNCED_LRC = """[00:12.00]Line one
[00:15.30]Line two
[00:20.00]Line three
"""

WORD_LRC = "[00:01.00]<00:01.00>Hello <00:01.50>world\n[00:03.00]<00:03.00>Bye\n"


def test_lrc_timestamp_to_ms():
	assert core.lrc_timestamp_to_ms("01", "02.50") == 62500
	assert core.lrc_timestamp_to_ms("0", "0") == 0
	assert core.lrc_timestamp_to_ms("1", "02:50") == 62500  # colon form


def test_parse_lrc_assigns_starts_and_fills_ends():
	lines = core.parse_lrc(SYNCED_LRC)
	assert [line["text"] for line in lines] == ["Line one", "Line two", "Line three"]
	assert [line["start"] for line in lines] == [12000, 15300, 20000]
	# ends are filled from the next start; the last one stays None
	assert lines[0]["end"] == 15300
	assert lines[1]["end"] == 20000
	assert lines[2]["end"] is None
	assert [line.get("end_filled", False) for line in lines] == [True, True, False]


def test_parse_lrc_strips_word_timestamps():
	lines = core.parse_lrc(WORD_LRC)
	assert lines[0]["text"] == "Hello world"
	assert lines[0]["start"] == 1000


def test_parse_lrc_keeps_unstamped_lines():
	lines = core.parse_lrc("[00:01.00]A\nplain text\n")
	assert lines[1]["text"] == "plain text"
	assert lines[1]["start"] is None


def test_normalize_lines_ms():
	lines = core.normalize_lines(
		[
			{"text": "A", "start": 1000, "end": None},
			{"text": "B", "start": 2500.4, "end": 3000},
			{"text": "  ", "start": None},
		]
	)
	assert len(lines) == 2
	assert lines[0]["end"] == 2500
	assert lines[1]["start"] == 2500
	assert lines[0]["end_filled"] is True
	assert not lines[1].get("end_filled", False)


def test_build_document_layout_and_karaoke_map():
	lines = core.parse_lrc(SYNCED_LRC)
	doc_lines, karaoke_map, offset = core.build_document(
		"Title", "Artist", album="Album", duration=95, source="Test", lines=lines
	)
	# header: title, artist, album/duration/source, sync state, blank
	assert doc_lines[0] == "Title"
	assert doc_lines[1] == "Artist"
	assert "Album" in doc_lines[2]
	assert "1:35" in doc_lines[2]
	assert "Source: Test" in doc_lines[2]
	assert offset == 5
	assert len(doc_lines) == offset + 3
	assert [entry["line"] for entry in karaoke_map] == [5, 6, 7]
	assert karaoke_map[0]["text"] == "Line one"
	assert karaoke_map[0]["end_filled"] is True


def test_build_document_without_timestamps_has_empty_map():
	lines = [{"text": "A", "start": None, "end": None}]
	doc_lines, karaoke_map, _offset = core.build_document("T", "A", lines=lines)
	assert karaoke_map == []
	assert "not possible" in doc_lines[3]


def test_build_document_uses_translated_labels():
	lines = core.parse_lrc(SYNCED_LRC)
	doc_lines, _map, _offset = core.build_document(
		"T",
		"A",
		lines=lines,
		labels={"source": "Quelle: {source}", "sync_available": "Karaoke möglich."},
	)
	assert "Karaoke möglich." in doc_lines[3]


def test_current_line_index():
	_map = [{"start": 1000}, {"start": 2000}, {"start": 3000}]
	assert core.current_line_index(_map, 0) == -1
	assert core.current_line_index(_map, 1000) == 0
	assert core.current_line_index(_map, 2999) == 1
	assert core.current_line_index(_map, 10_000) == 2


def test_smart_skip_uses_real_end_only():
	lines = core.normalize_lines(
		[
			{"text": "A", "start": 1000, "end": 1500},
			{"text": "B", "start": 3000, "end": None},
			{"text": "C", "start": 5000, "end": None},
		]
	)
	_doc, karaoke_map, _offset = core.build_document("T", "A", lines=lines)
	assert core.current_line_index(karaoke_map, 1499) == 0
	assert core.current_line_index(karaoke_map, 1500) == 1
	assert core.current_line_index(karaoke_map, 1500, smart_skip=False) == 0
	assert core.current_line_index(karaoke_map, 2999, smart_skip=False) == 0
	assert core.current_line_index(karaoke_map, 3000, smart_skip=False) == 1
	assert core.is_read_ahead(karaoke_map[1], 1500)
	assert not core.is_read_ahead(karaoke_map[1], 3000)
	assert core.current_line_index(karaoke_map, 4999) == 1
	assert core.current_line_index(karaoke_map, 5000) == 2


def test_smart_skip_ignores_invalid_or_late_ends():
	for end in (500, 3500):
		karaoke_map = [
			{"start": 1000, "end": end, "end_filled": False},
			{"start": 3000},
		]
		assert core.current_line_index(karaoke_map, 2000) == 0


def test_format_duration():
	assert core.format_duration(95) == "1:35"
	assert core.format_duration("95") == "1:35"
	assert core.format_duration(None) == ""
	assert core.format_duration("abc") == ""


def test_cache_key_is_stable_and_distinguishes_inputs():
	key = core.cache_key("Artist", "Title", "Album")
	assert key == core.cache_key("artist", "title", "album")
	assert len(key) == 16
	assert key != core.cache_key("Artist", "Title", "Other")


def test_sanitize_filename():
	assert core.sanitize_filename('AC/DC - Back: in "Black"?') == "AC_DC - Back_ in _Black"
	assert core.sanitize_filename("") == "lyrics"
	assert core.sanitize_filename("...") == "lyrics"
	assert len(core.sanitize_filename("x" * 300)) <= 120


def test_fold_and_match_record():
	record = {"artist": "Mendes", "title": "Señorita", "album": ""}
	assert core.match_record(record, "senorita")
	assert core.match_record(record, "mendes - senorita")
	assert core.match_record(record, "SEÑORITA")
	assert not core.match_record(record, "yellow")
	assert core.match_record({"artist": "AC/DC", "title": "TNT"}, "acdc")


def test_merge_results_prefers_online():
	online = [{"artist": "A", "title": "T"}]
	local = [{"artist": "a", "title": "t", "from_cache": True}, {"artist": "B", "title": "U"}]
	merged = core.merge_results(online, local)
	assert len(merged) == 2
	assert merged[0] is online[0]
	assert merged[1]["title"] == "U"


def test_record_label():
	assert core.record_label({"artist": "A", "title": "T", "duration": 95}) == "A – T (1:35)"
	assert core.record_label({"title": "T"}, offline_marker="offline") == "T"
	assert (
		core.record_label({"artist": "A", "title": "T", "from_cache": True}, offline_marker="offline")
		== "A – T · offline"
	)


@pytest.mark.parametrize(
	("text", "expected"),
	[
		("Artist - Title", ("Artist", "Title")),
		("Artist – Title", ("Artist", "Title")),
		("Title", ("", "Title")),
	],
)
def test_split_query(text, expected):
	assert core.split_query(text) == expected
