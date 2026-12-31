# Changelog

All notable changes to postkitty are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.5.0](https://github.com/mertkayacs/postkitty/compare/v1.4.0...v1.5.0) (2026-12-31)


### Features

* **board:** filter target cards by status and platform ([#113](https://github.com/mertkayacs/postkitty/issues/113)) ([0d9706a](https://github.com/mertkayacs/postkitty/commit/0d9706a4edebdf1ce96e161f16e82a7b7de85795)), closes [#44](https://github.com/mertkayacs/postkitty/issues/44)
* **cli:** add hermes postkitty fit preview command ([#112](https://github.com/mertkayacs/postkitty/issues/112)) ([033ac70](https://github.com/mertkayacs/postkitty/commit/033ac70920fdd09a213fa793749e31d64c0e2ca5)), closes [#31](https://github.com/mertkayacs/postkitty/issues/31)
* **cli:** add trim and cover options to make ([#110](https://github.com/mertkayacs/postkitty/issues/110)) ([98ea1f0](https://github.com/mertkayacs/postkitty/commit/98ea1f0024b86419fd362393a45996e5d0d0f6f7)), closes [#30](https://github.com/mertkayacs/postkitty/issues/30)


### Bug Fixes

* reject thread list drafts for platforms without thread support ([#114](https://github.com/mertkayacs/postkitty/issues/114)) ([7cc9df6](https://github.com/mertkayacs/postkitty/commit/7cc9df6ea3d096408a003a853aaa53d4c9782637))
* **scan:** clear alt text for replaced inputs ([#107](https://github.com/mertkayacs/postkitty/issues/107)) ([4884dac](https://github.com/mertkayacs/postkitty/commit/4884dac5e0a239b1830f7880875434833e9f3dd0)), closes [#104](https://github.com/mertkayacs/postkitty/issues/104)
* show the kept file after a failed redo ([#108](https://github.com/mertkayacs/postkitty/issues/108)) ([6e53721](https://github.com/mertkayacs/postkitty/commit/6e53721954949bda8e02352b9cdeaff1262cbb00)), closes [#105](https://github.com/mertkayacs/postkitty/issues/105)
* **video:** flag a different render shape for outside clips ([#102](https://github.com/mertkayacs/postkitty/issues/102)) ([2646060](https://github.com/mertkayacs/postkitty/commit/264606087cb6348c174a4c4edc246feda76fdcc2)), closes [#96](https://github.com/mertkayacs/postkitty/issues/96)


### Documentation

* **platforms:** note official pages checked for Facebook text limit ([#111](https://github.com/mertkayacs/postkitty/issues/111)) ([6f3ad92](https://github.com/mertkayacs/postkitty/commit/6f3ad92d7119ff2768a4cb3124afe954318c3dc3)), closes [#10](https://github.com/mertkayacs/postkitty/issues/10)
* **tools:** document the output folder fallback ([#109](https://github.com/mertkayacs/postkitty/issues/109)) ([4a65e3e](https://github.com/mertkayacs/postkitty/commit/4a65e3e42c9fadb4846df801770c730586ba66c3)), closes [#106](https://github.com/mertkayacs/postkitty/issues/106)

## [1.4.0](https://github.com/mertkayacs/postkitty/compare/v1.3.0...v1.4.0) (2026-12-27)


### Features

* **cli:** check a file against all its targets at once ([#101](https://github.com/mertkayacs/postkitty/issues/101)) ([a64f174](https://github.com/mertkayacs/postkitty/commit/a64f17404ff746cc59cc31adf08eb18d69f2406f))
* **cli:** list recent jobs in the terminal ([#97](https://github.com/mertkayacs/postkitty/issues/97)) ([d2b4364](https://github.com/mertkayacs/postkitty/commit/d2b43642161fcf696661f6b9324bc6bcd45c1a23))
* **cli:** redo one target of a job from the terminal ([#100](https://github.com/mertkayacs/postkitty/issues/100)) ([9311de7](https://github.com/mertkayacs/postkitty/commit/9311de7586f83ecdf09e723567b18f193fb7b142))


### Bug Fixes

* **ci:** expect the outside files that pass since the published limits ([#98](https://github.com/mertkayacs/postkitty/issues/98)) ([d6b593d](https://github.com/mertkayacs/postkitty/commit/d6b593d96a6abf7d443091dcd1f3e2e642e594d7))

## [1.3.0](https://github.com/mertkayacs/postkitty/compare/v1.2.1...v1.3.0) (2026-12-27)


### Features

* **cli:** add --no-split-threads to make ([#93](https://github.com/mertkayacs/postkitty/issues/93)) ([27a8a4a](https://github.com/mertkayacs/postkitty/commit/27a8a4a4e0aa3cab8667f8d45a2dd53b61e972ff))


### Bug Fixes

* **board:** give open links and copy buttons distinct names ([#89](https://github.com/mertkayacs/postkitty/issues/89)) ([99b53d9](https://github.com/mertkayacs/postkitty/commit/99b53d983d34f7149ceef49914ca2d8b370316cb))
* **board:** link thread.txt from thread cards ([#92](https://github.com/mertkayacs/postkitty/issues/92)) ([fe04297](https://github.com/mertkayacs/postkitty/commit/fe042977d485e49ccabbb8d3c7323e38b41a870c))
* **board:** refresh the review board after a write ([#79](https://github.com/mertkayacs/postkitty/issues/79)) ([abadbc5](https://github.com/mertkayacs/postkitty/commit/abadbc545fd0070f1e90a4289e6c534e09fd7337))
* **checks:** use published size limits for outside files ([#80](https://github.com/mertkayacs/postkitty/issues/80)) ([8e664af](https://github.com/mertkayacs/postkitty/commit/8e664af7bde5feebede01219bf0c0d4ee8c44bf3))
* **probe:** name every accepted format in unsupported input errors ([#90](https://github.com/mertkayacs/postkitty/issues/90)) ([bb8016e](https://github.com/mertkayacs/postkitty/commit/bb8016ef604fe19359c0293e012b02c5dbf8e250))
* **scan:** remove targets a rescan no longer plans ([#91](https://github.com/mertkayacs/postkitty/issues/91)) ([27f7f3d](https://github.com/mertkayacs/postkitty/commit/27f7f3d0227807420c10e36e14f198dbb9ffe91e))


### Documentation

* **readme:** clarify Hermes version for catalog install ([#94](https://github.com/mertkayacs/postkitty/issues/94)) ([47be972](https://github.com/mertkayacs/postkitty/commit/47be97200d45f07ba9d01f1bd5bffb08db33a755))

## [1.2.1](https://github.com/mertkayacs/postkitty/compare/v1.2.0...v1.2.1) (2026-12-27)


### Bug Fixes

* **cli:** strip the BOM from terminal text files ([#86](https://github.com/mertkayacs/postkitty/issues/86)) ([adf048c](https://github.com/mertkayacs/postkitty/commit/adf048c65125b9942122c781ffd2966fe3b75ed9))

## [1.2.0](https://github.com/mertkayacs/postkitty/compare/v1.1.1...v1.2.0) (2026-12-26)


### Features

* **cli:** add json output to terminal commands ([#56](https://github.com/mertkayacs/postkitty/issues/56)) ([c814b51](https://github.com/mertkayacs/postkitty/commit/c814b5125cb0adb43c2dbe27a96179877f0cfd97))
* **cli:** say when --captions was not used ([#61](https://github.com/mertkayacs/postkitty/issues/61)) ([b6c5eaa](https://github.com/mertkayacs/postkitty/commit/b6c5eaaa7fa97a716217f79a224e0f110ebcd78a))


### Bug Fixes

* **board:** count copy card hashtags and mentions with the engine ([#69](https://github.com/mertkayacs/postkitty/issues/69)) ([8b5fbf3](https://github.com/mertkayacs/postkitty/commit/8b5fbf3a66f740b744df32d6111e23235d64d606))
* **board:** count skipped targets in the review summary ([#66](https://github.com/mertkayacs/postkitty/issues/66)) ([cfb1b40](https://github.com/mertkayacs/postkitty/commit/cfb1b40ab72ed491539d6ac179b9317e6976b1aa))
* **board:** expose safe-area toggle state ([#78](https://github.com/mertkayacs/postkitty/issues/78)) ([ce3cb18](https://github.com/mertkayacs/postkitty/commit/ce3cb18b8a0cfec976a19ada5c472e239113dcd4)), closes [#74](https://github.com/mertkayacs/postkitty/issues/74)
* **board:** report failed clipboard fallback ([#77](https://github.com/mertkayacs/postkitty/issues/77)) ([5b65807](https://github.com/mertkayacs/postkitty/commit/5b6580762d0f890d8da873d5387c8e402db7dcf3)), closes [#49](https://github.com/mertkayacs/postkitty/issues/49)
* **cli:** keep the unused captions note inside JSON output ([#70](https://github.com/mertkayacs/postkitty/issues/70)) ([a40c2af](https://github.com/mertkayacs/postkitty/commit/a40c2afa786d3bc34e35ac5e180873273e4f8d85))
* **command:** show skipped checks in plain text ([#76](https://github.com/mertkayacs/postkitty/issues/76)) ([3152137](https://github.com/mertkayacs/postkitty/commit/31521370297c70e1831e4f7c31cfd02e38103003))
* **pipeline:** preserve sibling alt text when updating a target ([#55](https://github.com/mertkayacs/postkitty/issues/55)) ([d6b5bf7](https://github.com/mertkayacs/postkitty/commit/d6b5bf780007ed71a529874a114f001cc890ce69))
* **probe:** fall back to the video stream duration ([#75](https://github.com/mertkayacs/postkitty/issues/75)) ([72c2bb9](https://github.com/mertkayacs/postkitty/commit/72c2bb99f5e6038d68b6ba408d442aaf7e4f59b5))
* reject caption times above 59 ([#46](https://github.com/mertkayacs/postkitty/issues/46)) ([c3b52e3](https://github.com/mertkayacs/postkitty/commit/c3b52e32b01ef1f5e07bd1da30366c3aad9e2b89))
* reject unknown platform names in platforms command ([#51](https://github.com/mertkayacs/postkitty/issues/51)) ([7d67f55](https://github.com/mertkayacs/postkitty/commit/7d67f55a1e7c48b2e9828aaeb110ed3288a281d5))
* report unknown platform names in mixed slash commands ([#68](https://github.com/mertkayacs/postkitty/issues/68)) ([a05bf32](https://github.com/mertkayacs/postkitty/commit/a05bf32fb097b575edfd4b34e49f778e2da2ea2b))
* **text:** do not count mentions inside URLs ([#62](https://github.com/mertkayacs/postkitty/issues/62)) ([4fee6e1](https://github.com/mertkayacs/postkitty/commit/4fee6e18033c0579ade1b856017fc38d522ea4df))
* **verify:** route MTS and M2TS files to video checks for mixed targets ([#67](https://github.com/mertkayacs/postkitty/issues/67)) ([1701d44](https://github.com/mertkayacs/postkitty/commit/1701d4403ac430bb2b396dca28160d6d1c017f76))


### Documentation

* **contributing:** welcome big pull requests ([0737494](https://github.com/mertkayacs/postkitty/commit/0737494362ab2430f7f161723f6838a37267d74e))

## [1.1.1](https://github.com/mertkayacs/postkitty/compare/v1.1.0...v1.1.1) (2026-12-17)


### Bug Fixes

* **cli:** report unreadable text files ([#25](https://github.com/mertkayacs/postkitty/issues/25)) ([873f912](https://github.com/mertkayacs/postkitty/commit/873f912da533d8a6523c2ae8768165dedf1bceb3))


### Documentation

* **readme:** add a live downloads badge from the reach-totals feed ([#35](https://github.com/mertkayacs/postkitty/issues/35)) ([c54df3b](https://github.com/mertkayacs/postkitty/commit/c54df3bad85d2a6c2b0150bb0a65251827df84f2))
* **readme:** add sponsorship section ([3eb8d75](https://github.com/mertkayacs/postkitty/commit/3eb8d7550d9757f3da85c9e879aafb21d05b5dc6))
* **readme:** describe the lab as an international lab based in Türkiye ([d86f5e0](https://github.com/mertkayacs/postkitty/commit/d86f5e037948ed6e26fe15c21b4eaa803df833e1))
* **readme:** drop the downloads badge ([#37](https://github.com/mertkayacs/postkitty/issues/37)) ([5514125](https://github.com/mertkayacs/postkitty/commit/5514125171674cdeb9a78996fa3d33f4e4d41204))
* **readme:** link the downloads badge to its platform ([#36](https://github.com/mertkayacs/postkitty/issues/36)) ([b947922](https://github.com/mertkayacs/postkitty/commit/b9479224ed004aa22b515312b802c7c7182c4237))
* **readme:** say the lab is based in Türkiye ([95d7414](https://github.com/mertkayacs/postkitty/commit/95d7414a6e2a5388ec554c222e9595aa9581160c))
* **readme:** shorten sponsorship note ([263aaa7](https://github.com/mertkayacs/postkitty/commit/263aaa78cd6137c52e07b365a1faf25f45f3d12a))

## [1.1.0](https://github.com/mertkayacs/postkitty/compare/v1.0.1...v1.1.0) (2026-12-14)


### Features

* **docs:** list stale platform checks with --stale ([#13](https://github.com/mertkayacs/postkitty/issues/13)) ([02828b8](https://github.com/mertkayacs/postkitty/commit/02828b8b599dd2334b48e8ad5bc9f268996e6f42))


### Bug Fixes

* **text:** count x fold previews by weighted length ([#20](https://github.com/mertkayacs/postkitty/issues/20)) ([9e022ed](https://github.com/mertkayacs/postkitty/commit/9e022ed15a96fbc466dedbb84d9de24760c87c69))
* **text:** ignore URL fragments when counting hashtags ([#28](https://github.com/mertkayacs/postkitty/issues/28)) ([da48f23](https://github.com/mertkayacs/postkitty/commit/da48f23e55112f7abd5f2764f8bf9f2754b08129))


### Reverts

* **deps:** restore the ruamel-yaml range until the plugin manifest matches ([1b50594](https://github.com/mertkayacs/postkitty/commit/1b505943b0247c5d39ff507f58ec8a0b77a5fce6))


### Documentation

* **contributing:** add the check to run after a catalog pin merges ([dd23105](https://github.com/mertkayacs/postkitty/commit/dd23105856edd1a16d819264806e23c8c9058e91))
* **contributing:** explain how to claim an issue ([#29](https://github.com/mertkayacs/postkitty/issues/29)) ([9254f29](https://github.com/mertkayacs/postkitty/commit/9254f2945067c559efdc266947b8512d1cdd988d))
* **contributing:** point new contributors to open issues ([3ac2a0b](https://github.com/mertkayacs/postkitty/commit/3ac2a0b4caa9852ab4f81e89fcec0db2e7b93e08))
* **readme:** add CI badge, good first issue pointer and cross-links ([d0c3ced](https://github.com/mertkayacs/postkitty/commit/d0c3ced572d4340b632dffa8dc5daba4ea3dc9c0))
* **readme:** keep old media files for existing links ([4ce7584](https://github.com/mertkayacs/postkitty/commit/4ce7584f24b4e14f864049ccfad9b8c1db67b62d))
* **readme:** show contributor avatars under the intro ([97a1ddb](https://github.com/mertkayacs/postkitty/commit/97a1ddbe14c69796501991f043476540256a1fa0))
* **readme:** use sharp media ([ebf3d58](https://github.com/mertkayacs/postkitty/commit/ebf3d5855846305f37f2fde1fc78eab72f34e7ae))
* **troubleshooting:** explain the catalog error on Hermes 0.23.0 and older ([69991d8](https://github.com/mertkayacs/postkitty/commit/69991d8f1c7d6f86a9e90379043797f91739f210))

## [1.0.1] - 2026-11-11

### Fixed

- **Captions on a machine without fonts.** ffmpeg draws no caption text there and still exits cleanly, so a video came out without its captions while the result said they were burned in. A bare server or a container is where this happens. postkitty now draws the caption text once before it renders. No font at all stops the call with the reason. Text that no installed font has fails that target and names the characters. A symbol that no font has, an emoji for example, is left out and listed in the result. `/postkitty doctor` checks for a font on its Captions row.
- **Cover frames.** When the cover frame of a finished video cannot be made, the row says so in its advice. The reason was stored and never shown.
- **Setup check.** `/postkitty doctor` prints a fix once when it settles several rows. Without ffmpeg, the same install line appeared three times.

### Changed

- Captions of a split sit on the seam between the two people. At the bottom of the frame they covered the lower face.
- The README and the troubleshooting page say what the ffmpeg that Hermes brings covers: on Windows and most Linux systems there is nothing to install for video, and on macOS ffprobe has to be added.

## [1.0.0] - 2026-11-11

### Changed

- **Breaking:** the tool `postkitty_copy` is now `postkitty_write`. The five tools read as five verbs: scan, write, make, redo, check. The old name has no alias, so open a new chat after updating and Hermes picks up the new one.
- The code is split into a thin Hermes adapter (`schemas.py`, `tools.py`, `command.py`) and an engine library grouped by job: `detect`, `photo`, `video`, `text`, `verify` and `board`. Tool arguments and results kept their shape.
- Every error carries a `hint` that says what to do next, and a misspelled argument is an error that lists the real ones.
- A target that cannot be rendered is a `failed` row with a `reason`, and the other targets keep their files.
- One job is made from one photo and one video. With several photos, the scan result says which one is used.
- File paths may be relative to the session's working folder.
- Five Python packages are declared, in `plugin.yaml` and in `pyproject.toml`: `ruamel.yaml` is new, and Pillow has to be 10.1 or newer.
- The engine no longer imports Hermes. The adapter passes it the session's working folder and the plugin's data folder.

### Added

- Captions. Give `postkitty_make` or `postkitty_redo` the path of an `.srt` or `.vtt` file, and the subtitles are burned into the video inside the platform's caption-safe area. `none` removes them again.
- `/postkitty doctor`, a setup check for Python, ffmpeg and ffprobe, caption support, the Python packages, the face model and the output folder, with one fix line for each problem.
- `/postkitty check <file> [target]`, which checks a file against a target without the model.
- `hermes postkitty`, a terminal command with `make`, `check`, `platforms` and `doctor` for scripts, cron jobs and release automation. It needs no model, so `make` counts and splits the text as written and does not rewrite it.
- `engine.pipeline`, a public Python API with `configure()` and `scan`, `write`, `make`, `redo` and `check` as plain functions that take a dict and return a dict.
- Documentation under `docs/`: how to ask, the tool reference, layouts, platform limits with their sources, the HTTP API, the architecture and troubleshooting.
- `CONTRIBUTING.md`, `SECURITY.md`, `THIRD_PARTY_NOTICES.md` and this changelog.

### Fixed

- **Text.** X is counted by a port of twitter-text, so links, file names that read as links, and emoji count exactly as X counts them. Threads counts every emoji as its UTF-8 bytes. Bluesky's 3,000-byte cap applies to each post of a thread, and the 100-character YouTube title limit is enforced. The preview of what a feed shows before "more" is cut on whole characters. A draft that cannot become a thread gets a note that says what to do.
- **Photos and video.** A focus position (`left`, `center`, `right` or `x:`) is kept as asked, and the result says who is outside the frame. `person:N` frames that one person. Split panels stay inside the photo, CMYK photos are converted through their colour profile, and outputs carry no comment or colour profile from the source. A photo with no face is framed on OpenCV builds without the saliency module too.
- **Video.** A clip is cut only for a hard length limit, and a trim that runs past the end stops at the last frame. HDR sources are tone-mapped to SDR, surround sound is mixed down to stereo, and anamorphic clips are measured at their display size. ffmpeg runs without the `nice` binary, a job folder with a quote in its path renders, and a failed ffmpeg run or repair is reported in plain words.
- **Inputs.** A phone JPEG that holds a second picture is read as a still photo. An animated WebP or PNG is refused as an animated image, as an animated GIF is.
- **Jobs.** Two scans can no longer share a job folder. Job and platform folders stay inside the output folder, a damaged manifest is named in the error with the way out, and finished renders are pruned from `work/`.
- **Face model.** An offline machine gets an answer at once, with the address and the folder for a manual download. A cached model that fails its checksum is replaced by a fresh download.
- **Review board.** A skipped target says why, long unbroken text wraps inside its card, and the contact sheet keeps its badges inside their tiles.
- **Platform data.** Every limit was checked again at the platform's own page on 2026-11-11. The Instagram Reel file cap is 300 MB (it was 1 GB). Instagram feed photos, Threads videos and Threads photos have a file size cap now, and Threads video is checked for container, codec and frame rate. `data/platforms.yaml` is validated when it loads, and a limit without a source is rejected.

## [0.1.0] - 2026-11-08

First release.

### Added

- Five tools for Hermes Agent: `postkitty_scan`, `postkitty_copy`, `postkitty_make`, `postkitty_redo` and `postkitty_check`, with a skill that describes the workflow.
- Targets for Instagram, TikTok, YouTube Shorts, X, LinkedIn, Threads, Bluesky and Facebook, with every limit and its source in `data/platforms.yaml`.
- Photo layouts `crop`, `split`, `seam` and `pad`, planned around the faces the YuNet detector finds.
- Video layouts `crop`, `split`, `speaker` and `pad`, with a trim to each platform's length and a cover frame.
- Text counting with each platform's rule (X weighted characters, Bluesky graphemes, TikTok UTF-16 units) and thread splitting for X, Threads and Bluesky.
- Checks against the platform limits, repairs for failing files, and a review board for every job.
- The `/postkitty` command, which lists every target with its size and main limits.
