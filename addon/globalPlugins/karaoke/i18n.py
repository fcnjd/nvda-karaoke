"""Initialises gettext translation for this add-on.

``addonHandler.initTranslation()`` installs the ``_`` function into the
``builtins`` namespace, so every module of this add-on can simply call
``_("...")``. Outside of NVDA (for example when running the unit tests on a
development machine) a pass-through stub is installed instead.
"""

try:
	import addonHandler
except ImportError:  # pragma: no cover - only happens outside NVDA
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message  # noqa: E731
else:
	addonHandler.initTranslation()
