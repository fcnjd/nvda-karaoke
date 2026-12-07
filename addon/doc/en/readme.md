# Karaoke

* Author: Julian Dreykorn
* NVDA compatibility: 2024.1 through 2026.3.2 (last tested)
* License: GNU General Public License version 2

The Karaoke add-on searches song lyrics online, displays them in a window
with a real menu bar and can scroll the text along with the music
("karaoke mode") using the LRC timestamps of the song.

## Opening the window

Open the window from NVDA's menu: Tools, "Karaoke...".

The add-on deliberately occupies no key combination of its own, because
`NVDA+…` gestures are often already taken by other add-ons. To assign one,
open NVDA's Input Gestures dialog (`NVDA+N`, Preferences, Input gestures),
expand the "Karaoke" category and activate the command "Opens the Karaoke
window for searching and displaying song lyrics", then press the keys you
want.

On first use the window opens the online search straight away. Use File,
"Search online..." (`Ctrl+F`) at any time.

## Searching

Type part of the artist and/or the title into the Search field. Suggestions
appear in the same editable combo box when the search completes. The status
below the field shows the number of hits; use NVDA object navigation or the
review cursor to read it. Use the up and down arrow keys to hear and select a suggestion.
Press `Enter` to load the selected song immediately. If no suggestion is
selected, `Enter` loads the typed text. You can enter an artist and title
separated by a dash (`Artist - Title`).

Songs that are already in the local cache are mixed into the suggestion list
and marked with `· offline`. They are found regardless of accents and
punctuation, so "senorita" also finds "Señorita".

Sources are the key-less public services [lrcmux](https://lrcmux.dev) and
[LRCLIB](https://lrclib.net). No account and no API key are needed.

## Reading the lyrics

The lyrics are shown in a read-only text area. You can move through them with
the usual cursor keys. The header shows title, artist, album, duration and
where the lyrics came from, and states whether karaoke is possible for this
title (that is, whether timestamps are available).

## Karaoke mode

Press `Ctrl+F5` (Karaoke, Start) to start the sing-along. The cursor and visible
view always follow each lyric line, so the Braille display follows the song.
The text follows the timestamps of the song. `Ctrl+F6` stops the sing-along and
leaves the cursor in place for free reading. NVDA announces
when karaoke starts and stops.

* `Ctrl+F7` - repeat line: steps one line back so it is played again
* `Ctrl+F8` - read current line: speaks the line that is currently highlighted
* `Ctrl+F9` - synchronize to current line: while karaoke is running, place the cursor on a timed lyric line and align the karaoke clock to it
* `Ctrl+Shift+V` - switch voice output during playback on/off

Voice output during playback is off by default so that the synthesiser does
not slow the scrolling down; every menu command that changes it reports the
new state.

By default, moving the cursor to a timed lyric line while karaoke is running
also synchronizes the karaoke clock to that line. This includes Braille routing
keys, arrow keys and mouse clicks. Moving to a line without a timestamp does
nothing. You can turn this off in Karaoke settings; `Ctrl+F9` remains available
for manual synchronization.

When a source provides a real end time, Smart Skip shows the next line as soon
as the previous line ends. If this is at least 500 ms before the next line
starts, a `█` marker appears before that line in the lyrics view. It disappears
within 500 ms of the line's start or when karaoke stops. The marker is never
saved in a document. Smart Skip is on by default and can be switched off in
Karaoke settings. With it off, each line appears only at its own start
time, and no read-ahead marker appears.

## Text menu

* `Ctrl+Shift+F` - find text in the lyrics
* `F3` - find next
* `Ctrl+G` - go to line

## Cache and export

Every fetched song is stored in a local cache, so it can be displayed - and
sung along to - without any internet connection.

* File, "Offline titles..." (`Ctrl+O`) lists everything in the cache and
  loads the selected song without any network access.
* File, "Save as document..." (`Ctrl+S`) writes the displayed lyrics as a
  plain `.txt` file into the `Karaoke` folder inside your documents folder.
  Such exports survive a cache reset.
* File, "Reset cache..." asks for confirmation and then deletes every cached
  song. Saved documents are not touched.

## Settings

The cache folder, whether the current line is spoken during playback,
Smart Skip, synchronization on cursor movement and the timing offset can be
changed in NVDA's settings dialog, category
"Karaoke".
The timing offset defaults to −1000 ms, so the text appears one second early.
It can be set from −5000 to +5000 ms; positive values delay the text.

## Notes

* Lyrics are fetched from public, community-maintained databases. Modern
  pop and rock titles are usually well covered; folk songs, hymns and very
  old recordings often have no entry.
* Karaoke works line by line. Word-synchronised sources are reduced to their
  line timestamps.
