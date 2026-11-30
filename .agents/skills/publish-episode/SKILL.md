---
name: publish-episode
description: "Use when the creator asks to publish a finished Swift Evolution episode: upload the full episode and Short to YouTube (captions in four languages, thumbnail, playlists) and post the Short as an Instagram Reel on @oozoofrog. Covers pre-flight, the API upload, read-back verification, the Chrome Reels flow and the receipts."
---

# Publish an episode

Publishing is outward-facing and hard to undo. Run it only after the creator asks for it. Confirm visibility and anything not settled in this file before you post.

Background and recovery steps: [publication procedures](../../../_context/wiki/50%20지식/유튜브와%20인스타그램%20게시%20절차%20및%20장애%20대응.md).

## 1. Pre-flight

1. `pnpm evo validate <id>`, `pnpm lint:ko` and `pnpm evo check-video <id>` pass on the edition you will post.
2. Each format has `audio/<format>/subtitles.srt` plus `subtitles.en.srt`, `subtitles.ja.srt` and `subtitles.zh-Hans.srt` with the same cue count and times.
3. `/Volumes/medias/Videos/SwiftEvolution/<id>/<id>-16x9-ko.mp4` and `<id>-9x16-ko.mp4` are burned from the current render. Video files live on the media volume, never in the repository. Use `/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg` with the style in the wiki page above.
4. Look at `out/<id>-thumb.png` and `out/<id>-short-thumb.png`. They must show the current title and code.
5. Check `data/state.json` for an existing `upload.videoId`. If one exists, do not upload again. Complete only the missing items.
6. Run `pnpm evo upload <id> --privacy <status> --dry-run` and read the title, description, chapters, playlist and file paths. Earlier episodes are `public`. Ask the creator if the visibility is not clear.

## 2. YouTube

1. `pnpm evo upload <id> --privacy <status>` uploads both formats, four caption tracks, thumbnails and playlists, and writes `data/state.json`.
2. Read back what YouTube holds: `npx tsx scripts/verify-youtube.ts <id>`. Each video must report the requested privacy, `upload=processed`, captions `en, ja, ko, zh-Hans`, and `contains video` for its playlist.
3. On `429` or `403 quotaExceeded`, do not upload again. Finish the missing items in YouTube Studio as the wiki page describes.

## 3. Instagram Reel (Chrome, mac-cu)

Instagram web has no caption-track upload, so the Reel uses the burned Korean Short.

1. Staging: hard-link the burned Short into `/Volumes/medias/Videos/SwiftEvolution/<id>/reels-staging/` and copy the Short thumbnail there. Write `caption.txt`: title line, a two-sentence summary that includes the decision reason, the YouTube full-episode link, the proposal link, the author, then hashtags. **Do not write `@handle`.** Instagram turns it into a mention of an unrelated Instagram account. Write `GitHub: handle` instead. Run `npx tsx scripts/lint-korean.ts /Volumes/medias/Videos/SwiftEvolution/<id>/reels-staging/caption.txt`.
2. Open `https://www.instagram.com/oozoofrog/reels/` in Chrome (`com.google.Chrome` in mac-cu). Confirm the account, note the post count and check that this episode is not posted yet. If 2FA appears, stop and wait for the creator.
3. Click **+** (create) → **컴퓨터에서 선택**. In the file panel press ⌘⇧G. Background keys can be ignored; retry in the foreground with the receipt. Set the full path of the staged video and press Return until the file is selected, then click **열기**.
4. Crop is 1:1 by default. Click the crop button, read the new tree, then pick **9:16**. Do it in two separate calls. → **다음**.
5. Cover: **컴퓨터에서 선택** → select the staged `-short-thumb.png` → **열기**. → **다음**.
6. Caption: `LANG=ko_KR.UTF-8 pbcopy < caption.txt`, click the caption box, then menu **수정 → 붙여넣기**. To replace the text, use **수정 → 모두 선택** first. Check the counter (`n/2200`) and the text in the tree, then clear the clipboard.
7. Keep **Facebook** sharing off and **콘텐츠 예약** off. The narration is a cloned voice, so ask the creator about **AI 레이블 추가** for each post. On 2026-11-30 the switch did not respond to automated clicks. If it must be on, ask the creator to turn it on.
8. Click **공유하기**. Trust the accessibility tree over screenshots: screenshots can be stale for minutes. After an automated click, the tree must show the dialog "공유 중". If it still shows "새 릴스", the click did not land. Retry once in the foreground and do not click repeatedly. A 30 MB Reel can stay in "공유 중" for several minutes while Chrome is in the background.
9. When the share finishes, reload the profile. Confirm the new Reel and the post count + 1. Open the Reel and record its shortcode.
10. Add the Reel to `data/instagram-reels-receipt.json` with the same fields as the earlier entries. Delete `/Volumes/medias/Videos/SwiftEvolution/<id>/reels-staging/`.

## 4. Record

- Wiki: add a dated source in `.wiki/sources/` with the YouTube IDs and URLs, the Reel URL, what was verified and anything left for the creator. Update the index, the log and `_context/wiki/50 지식/전체 공개 영상과 릴스 목록.md`.
- Report public links separately from local checks. Name anything you did not verify, such as the AI label state or caption display on the live Reel.
