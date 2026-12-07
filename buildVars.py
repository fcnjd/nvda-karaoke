# Build customizations
# Change this file instead of sconstruct or manifest files, whenever possible.

from site_scons.site_tools.NVDATool.typings import (
	AddonInfo,
	BrailleTables,
	SpeechDictionaries,
	SymbolDictionaries,
)

# Since some strings in `addon_info` are translatable,
# we need to include them in the .po files.
# Gettext recognizes only strings given as parameters to the `_` function.
# To avoid initializing translations in this module we simply import a "fake" `_` function
# which returns whatever is given to it as an argument.
from site_scons.site_tools.NVDATool.utils import _

# Add-on information variables
addon_info = AddonInfo(
	# add-on Name/identifier, internal for NVDA
	addon_name="karaoke",
	# Add-on summary/title, usually the user visible name of the add-on
	# Translators: Summary/title for this add-on
	# to be shown on installation and add-on information found in add-on store
	addon_summary=_("Karaoke"),
	# Add-on description
	# Translators: Long description to be shown for this add-on on add-on information from add-on store
	addon_description=_(
		"""Search song lyrics online, read them in a window with a menu bar and sing
along with the karaoke mode, which scrolls the text along by the LRC timestamps
of the song. Lyrics can be cached for offline use and saved as a plain text
document.""",
	),
	# version
	addon_version="1.3.1",
	# Brief changelog for this version
	# Translators: what's new content for the add-on version to be shown in the add-on store
	addon_changelog=_(
		"""1.3.1: Voice output during playback is now controlled only in Karaoke settings.
1.3.0: Smart Skip can be switched on or off in Karaoke settings. The cursor
and visible view always follow the current line during playback. Updated NVDA
APIs and tested with NVDA 2026.3.2.
1.2.2: the cursor now follows each lyric line during karaoke playback.
Starting and stopping are announced.
1.2.1: cursor movement during karaoke playback now synchronizes the clock to
the selected lyric line. This can be turned off in Karaoke settings.
1.2.0: karaoke timing now defaults to a one-second lead in settings. Smart Skip
shows the next line after a real line end, with a marker during longer gaps.
Ctrl+F9 synchronizes playback to the lyric line at the cursor.
1.1.0: the search field is now an editable combo box. Type your query and
the suggestions appear in the same control, browse them with the up and down
arrow keys, and press Enter to load the selected song or the text you typed. A
persistent status line reports the number of suggestions. This also fixes
searches that silently returned nothing when the query was typed while an
earlier request was still running.
1.0.1: the add-on no longer occupies a key combination - the command
"Opens the Karaoke window for searching and displaying song lyrics" can be
assigned individually under Input gestures, category Karaoke.
1.0.0: first release: online lyric search and display, karaoke playback with
optional voice output, local offline cache and export as a text document.""",
	),
	# Author(s)
	addon_author="Julian Dreykorn <dreykorn.julian@gmail.com>",
	# URL for the add-on documentation support
	addon_url="https://github.com/fcnjd/nvda-karaoke",
	# URL for the add-on repository where the source code can be found
	addon_sourceURL=None,
	# Documentation file name
	addon_docFileName="readme.html",
	# Minimum NVDA version supported (e.g. "2019.3.0", minor version is optional)
	addon_minimumNVDAVersion="2024.1.0",
	# Last NVDA version supported/tested (e.g. "2024.4.0", ideally more recent than minimum version)
	addon_lastTestedNVDAVersion="2026.3.2",
	# Add-on update channel (default is None, denoting stable releases,
	# and for development releases, use "dev".)
	# Do not change unless you know what you are doing!
	addon_updateChannel=None,
	# Add-on license such as GPL 2
	addon_license="GPL v2",
	# URL for the license document the ad-on is licensed under
	addon_licenseURL="https://www.gnu.org/licenses/gpl-2.0.html",
)

# Define the python files that are the sources of your add-on.
# You can either list every file (using "/" as a path separator)
# or use glob expressions.
pythonSources: list[str] = ["addon/globalPlugins/karaoke/*.py"]

# Files that contain strings for translation. Usually your python sources
i18nSources: list[str] = pythonSources + ["buildVars.py"]

# Files that will be ignored when building the nvda-addon file
# Paths are relative to the addon directory, not to the root directory of your addon sources.
# You can either list every file (using "/" as a path separator)
# or use glob expressions.
excludedFiles: list[str] = [
	# Byte-code caches (created by running the tests or the sources locally)
	# must never end up inside the packaged add-on.
	"**/__pycache__/*",
	"**/*.pyc",
]

# Base language for the NVDA add-on
# If your add-on is written in a language other than english, modify this variable.
# For example, set baseLanguage to "es" if your add-on is primarily written in spanish.
# You must also edit .gitignore file to specify base language files to be ignored.
baseLanguage: str = "en"

# Markdown extensions for add-on documentation
# Most add-ons do not require additional Markdown extensions.
# If you need to add support for markup such as tables, fill out the below list.
# Extensions string must be of the form "markdown.extensions.extensionName"
# e.g. "markdown.extensions.tables" to add tables.
markdownExtensions: list[str] = []

# Custom braille translation tables
# If your add-on includes custom braille tables (most will not), fill out this dictionary.
# Each key is a dictionary named according to braille table file name,
# with keys inside recording the following attributes:
# displayName (name of the table shown to users and translatable),
# contracted (contracted (True) or uncontracted (False) braille code),
# output (shown in output table list),
# input (shown in input table list).
brailleTables: BrailleTables = {}

# Custom speech symbol dictionaries
# Symbol dictionary files reside in the locale folder, e.g. `locale\en`, and are named `symbols-<name>.dic`.
# If your add-on includes custom speech symbol dictionaries (most will not), fill out this dictionary.
# Each key is the name of the dictionary,
# with keys inside recording the following attributes:
# displayName (name of the speech dictionary shown to users and translatable),
# mandatory (True when always enabled, False when not).
symbolDictionaries: SymbolDictionaries = {}

# Custom speech dictionaries (distinct from symbol dictionaries above)
# Speech dictionary files reside in the speechDicts folder and are named `name.dic`.
# If your add-on includes custom speech (pronunciation) dictionaries (most will not), fill out this dictionary.
# Each key is the name of the dictionary,
# with keys inside recording the following attributes:
# displayName (name of the speech dictionary shown to users and translatable),
# mandatory (True when always enabled, False when not).
speechDictionaries: SpeechDictionaries = {}
