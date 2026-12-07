# Publishing in the NVDA Add-on Store

Status: 07.12.2026. Everything needed for the submission is prepared here except
the steps that need Julian's explicit go-ahead (creating the release, submitting
the issue form).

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

## Values for the submission form (karaoke 1.2.0)

* **Submission name:** `karaoke 1.2.0`
* **Add-on package URL (download):**
  `https://github.com/fcnjd/nvda-karaoke/releases/download/v1.2.0/karaoke-1.2.0.nvda-addon`
  (must start with `https://` and end with `.nvda-addon` — it does.)
* **Source URL:** `https://github.com/fcnjd/nvda-karaoke`
* **Publisher:** GitHub user `fcnjd`
* **Channel:** `stable`
* **License name:** `GPL v2`
* **License URL:** `https://www.gnu.org/licenses/gpl-2.0.html`

## Steps that still need a go-ahead

1. **Create the release** (public — needs approval):
   ```bash
   cd ~/karaoke-nvda
   git push origin main
   git tag v1.2.0
   git push origin v1.2.0
   gh release create v1.2.0 karaoke-1.2.0.nvda-addon \
     --title "Karaoke 1.2.0" --notes-file <changelog>
   ```
   Afterwards fetch the asset once and compare `sha256sum`.
2. **Fill in the submission form** (needs approval) — values above.
3. **Wait for publisher approval** (up to 2 weeks) and watch the issue/PR until
   it is closed.

## Known open points

* **The add-on has never run inside NVDA.** That is the biggest gap before a
  submission: manifest, announcements, focus and braille behaviour should be
  checked on a real NVDA first. Submitting before that means pre-empting the
  reviewers' feedback.
* `lastTestedNVDAVersion = 2026.3.1` is a valid, non-experimental API version
  (present in the store's `nvdaAPIVersions.json`) and has been checked
  statically against the source tag `release-2026.3.1` — but not executed in
  NVDA. The latest stable API version in the store is `2026.3.2`.
* `minimumNVDAVersion = 2024.1.0` is valid (≥ 2019.1).
* Manifest `updateChannel = None` means "stable" in the store — correct here.
* The store rejects add-ons with `url = None`; `buildVars.py` sets a real
  `https://` URL and the packaged manifest carries it (checked at build time).
