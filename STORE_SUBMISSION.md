# Publishing in the NVDA Add-on Store

Status: 07.12.2026. Everything is prepared; the one remaining step — submitting
the issue form — has to be a click in a browser signed in as `fcnjd` (see
"Why the web form and not the API" below).

## How the store works

1. The built `karaoke-<version>.nvda-addon` is hosted at a stable public
   `https://…nvda-addon` URL — here as a GitHub release asset.
2. Submission goes through the **["Add-on registration" issue form](https://github.com/nvaccess/addon-datastore/issues/new?template=registerAddon.yml)**
   in `nvaccess/addon-datastore`. Submitting the form creates an issue with the
   label `autoSubmissionFromIssue`; that label starts a workflow which adds a
   small JSON metadata file for that exact version in a branch and opens a pull
   request.
3. First submission of an add-on: NV Access must approve the submitter for this
   add-on (up to 2 weeks). Later updates do not need re-approval.
4. The pull request is validated automatically (the `addon.nvda-addon` is
   downloaded from the URL, its manifest read, the SHA256 and API versions
   checked, and the file scanned by VirusTotal). If everything passes it is
   merged automatically and the version appears in the store a few hours later.

## Values for the submission form (karaoke 1.3.1)

Fill the fields in this order — the last two are pre-filled by the template.

1. **Download URL** (required):
   `https://github.com/fcnjd/nvda-karaoke/releases/download/v1.3.1/karaoke-1.3.1.nvda-addon`
   (must start with `https://` and end with `.nvda-addon` — it does, and the
   URL is a direct download of this exact version, which the store requires.)
2. **Source URL** (required): `https://github.com/fcnjd/nvda-karaoke`
3. **Publisher** (required): `Julian Dreykorn`
   (the form asks for the individual, group or company responsible for the
   add-on — the same name as in the manifest `author`. The *submitting account*
   is `fcnjd`, which is what the approval step looks at.)
4. **Channel** (dropdown, required): `stable`
5. **License Name**: `GPL v2` (pre-filled, leave it)
6. **License URL**: `https://www.gnu.org/licenses/gpl-2.0.html` (pre-filled)

## Why the web form and not the API

The workflow triggers on the **label** `autoSubmissionFromIssue`, which GitHub
applies itself when the form is submitted. Nothing else starts it — the
repository has no workflow that reacts to `issues: opened` (checked: only
`sendJsonFile.yml` on `labeled`, plus scheduled/`workflow_call` workflows).

A token cannot apply that label: `fcnjd` has pull-only access to
`nvaccess/addon-datastore` (`permissions: {admin: false, maintain: false,
pull: true, push: false, triage: false}`), and GitHub allows labels only with
push access — the REST API even documents that labels are *silently dropped*
otherwise ("Only users with push access can set labels for new issues"), and
"Anyone with triage access to a repository can apply and dismiss labels" for the
UI. So an issue created through the API or the CLI would look like a submission
and do nothing. The form is the only path, and it needs a signed-in browser.

## Already done

* Add-on repository is public: `https://github.com/fcnjd/nvda-karaoke`.
* Release `v1.3.1` exists with the `.nvda-addon` asset; the asset was fetched
  back and compared byte for byte
  (`sha256 2cffca662eff6dd6311aa78a9a615d3c4dfacf53b94db675ce9df44430ae78ff`).
* The download URL answers `200` and delivers exactly that file.
* Packaged manifest checked inside the archive: `version = 1.3.1`,
  `url = https://…` (the store rejects `url = None`),
  `minimumNVDAVersion = 2024.1.0`, `lastTestedNVDAVersion = 2026.3.2`.
* Version format and both API versions are present and **not** experimental in
  the store's `transform/nvdaAPIVersions.json` (`2026.3.2` is marked stable
  there, so channel `stable` is correct).

## After submitting

The workflow comments on the issue, creates the pull request and — because this
is the first submission for this add-on — posts the note that NV Access will
approve the submitter. That can take up to two weeks and needs no action from
the submitter. Whatever happens next (comments, approval, merge) is mailed to
the submitting account, so no watch job is set up for it.

## Known open points

* Tested by the author in NVDA 2026.3.2: the cursor moves the braille display
  and the routing-key re-sync works when braille is tethered to the focus. Not
  verified anywhere: whether the re-sync also works with review tethering, and
  whether removing the `Freeze`/`Thaw` wrapper around a text rebuild (a wxGTK
  text-buffer crash, reproducible without the add-on) has any effect under
  Windows — the native edit control there should not share that bug, but that is
  reasoning, not a test.
* `lastTestedNVDAVersion = 2026.3.2` is both the API version checked statically
  against the source tag `release-2026.3.2` and the version really tested.
* `minimumNVDAVersion = 2024.1.0` is valid (≥ 2019.1) and holds for every API
  used, `NVDAState.WritePaths` included.
* Manifest `updateChannel = None` means "stable" in the store — correct here.
