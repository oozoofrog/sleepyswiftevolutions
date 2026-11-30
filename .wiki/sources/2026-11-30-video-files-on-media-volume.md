---
type: chronicle
date: "2026-11-30"
---

# Video files on the media volume

The creator asked to keep video files on the separate media disk as a rule (`"영상 파일은 별도 미디어 디스크에 저장 하는게 좋갰어요 규칙으로."`). The creator chose to write renders there directly and to move all existing videos, including those tracked in Git.

- Root: `/Volumes/medias/Videos/SwiftEvolution/<episode>/`. `src/lib/paths.ts` exposes `MEDIA_VIDEOS_DIR`, `mediaDir`, `videoPath`, `koVideoPath` and `endingsReceiptPath`. `pnpm evo render` stops with a message when the media volume is missing.
- Thumbnails, music previews and `*.endings.json` receipts stay in `episodes/<episode>/out/`.
- On 2026-11-30, 96 files (2.1 GB) were copied and checked by SHA-256, then removed from the repository: 42 Git-tracked review files and 54 untracked renders. `episodes/<episode>/out/<path>` became `<root>/<episode>/<path>`. Other folders such as `unicode-1.0/motion/` keep their relative path.
- Wiki and journal links to videos now use `file:///Volumes/medias/...`. Earlier commits still hold the removed review files.
