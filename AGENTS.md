# Project knowledge

Read [_context/editorial-direction.md](_context/editorial-direction.md) for the current production guidance. Consult [_context/production-journal.md](_context/production-journal.md) for the reasoning and earlier trials.

When a conversation changes a production preference, record the feedback and the resulting decision in the dated journal. Add the artifact or check that supports the result. Distinguish creator feedback from a production choice and from an untested idea. When the lesson applies across episodes, update the editorial guide and the relevant authoring prompt. Preserve earlier decisions and mark a later change in the journal. Keep recordings and credentials out of these notes.

Use the [project wiki](.wiki/index.md) for cross-episode guidance. For a new source, save a dated snapshot in `.wiki/sources/`, update the relevant page, and record the change in the index and log. Link to the original source. Check that every wiki link resolves. When a decision changes, keep the earlier journal entry and mark the new guidance on the topic page.

Keep the [project work journal](_context/wiki/홈.md) under Git version control. Include new wiki notes and their supporting settings in project commits.

For Korean voice production, apply the sentence-ending checks in the [series skill](.agents/skills/oozoofrog-mode/SKILL.md) during synthesis, rendering and manual publication.

When the creator asks to publish an episode, follow the [publish-episode skill](.agents/skills/publish-episode/SKILL.md) for YouTube, read-back verification and the Instagram Reel.

Video files (renders, Korean burned-in copies, previews, study clips) MUST live on the media volume under `/Volumes/medias/Videos/SwiftEvolution/<episode>/`, never in this repository or on the internal disk. `src/lib/paths.ts` resolves them (`MEDIA_VIDEOS_DIR` overrides the root). If the media volume is not mounted, stop and report; do not fall back. Thumbnails and `*.endings.json` receipts stay in `episodes/<episode>/out/`.
