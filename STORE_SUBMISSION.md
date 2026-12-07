# Publishing in the NVDA Add-on Store

Status: 07.12.2026. Everything needed for the submission is prepared here except
the steps that need Julian's explicit go-ahead (filling in the issue form).

## How the store works

1. The built `karaoke-<version>.nvda-addon` is hosted at a stable public
   `https://…nvda-addon` URL — here as a GitHub release asset.
2. Submission goes through the **"Add-on registration" issue form** in
   [`nvaccess/addon-datastore`](https://github.com/nvaccess/addon-datastore/issues/new?template=registerAddon.yml).
   The form generates a pull request that adds a small JSON metadata file for
   that exact version.
3. First submission of an add-on: NV Access must approve the publisher for this
   add-on (up to 2 weeks). Later updates do not need re-approval.
4. The pull request is validated automatically (VirusTotal scan, manifest,
   NVDA API versions). If everything passes it is merged automatically and the
   version appears in the store shortly after.

## Values for the submission form

Use the **newest** release — `v1.2.2` supersedes `v1.2.1` and `v1.2.0`, which
were published only so they could be tested.

* **Submission name:** `karaoke 1.2.2`
* **Add-on package URL (download):**
  `https://github.com/fcnjd/nvda-karaoke/releases/download/v1.2.2/karaoke-1.2.2.nvda-addon`
  (must start with `https://` and end with `.nvda-addon` — it does.)
* **Source URL:** `https://github.com/fcnjd/nvda-karaoke`
* **Publisher:** GitHub user `fcnjd`
* **Channel:** `stable`
* **License name:** `GPL v2`
* **License URL:** `https://www.gnu.org/licenses/gpl-2.0.html`

## Already done

* Add-on repository is public: `https://github.com/fcnjd/nvda-karaoke`.
* Release `v1.2.2` exists with the `.nvda-addon` asset; the asset was fetched
  back and compared byte for byte (`sha256 fbbf0bdb23f2bb03acbe3acac72d3995…`).
* Packaged manifest checked: `version = 1.2.2`, `url = https://…` (the store
  rejects `url = None`).
* Version format, `https://` URLs and both NVDA API versions
  (`minimumNVDAVersion = 2024.1.0`, `lastTestedNVDAVersion = 2026.3.1`) are
  present and non-experimental in the store's `nvdaAPIVersions.json`.

## Steps that still need a go-ahead

1. **Fill in the submission form** — values above. This creates the PR against
   `nvaccess/addon-datastore`.
2. **Wait for publisher approval** (up to 2 weeks) and watch the issue/PR until
   it is closed.

## Known open points

* **The add-on has never run inside NVDA.** That is the biggest gap before a
  submission: manifest, announcements, focus and braille behaviour.
  Submitting before that means pre-empting the reviewers' feedback.
* Two behaviours can only be confirmed on a real device, because this machine
  has no Windows: (a) whether NVDA's braille display follows a programmatic
  cursor move in a read-only text field — the whole point of 1.2.2 — and
  (b) whether braille routing keys move a cursor the add-on can see (they must
  be tethered to the focus, not to the review cursor).
* `lastTestedNVDAVersion = 2026.3.1` is checked statically against the source
  tag `release-2026.3.1`, **not** executed. The latest stable API version in the
  store is `2026.3.2`; a static re-check against it would be cheap and would
  remove a likely reviewer question.
* `minimumNVDAVersion = 2024.1.0` is valid (≥ 2019.1).
* Manifest `updateChannel = None` means "stable" in the store — correct here.
