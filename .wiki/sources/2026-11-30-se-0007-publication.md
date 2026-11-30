---
type: chronicle
date: "2026-11-30"
---

# SE-0007 publication

The creator asked to publish SE-0007 to YouTube and Instagram Reels and to turn the procedure into a skill (`"upload youtube and reels, create skill for this too."`).

- YouTube full episode: [AeTdLqWaZPY](https://youtu.be/AeTdLqWaZPY), Short: [NKjG2JEi25Y](https://www.youtube.com/shorts/NKjG2JEi25Y). Both are public. A read-back through the API (`scripts/verify-youtube.ts`) reported `processed`, captions `en, ja, ko, zh-Hans` and membership of "Swift Evolution 처음부터 끝까지" and "Swift Evolution Shorts".
- Instagram Reel on @oozoofrog: [DgV_thkhFgd](https://www.instagram.com/reel/DgV_thkhFgd/). It uses the burned Korean Short with a 9:16 crop and the Short thumbnail as cover. The profile went from 37 to 38 posts. Receipt: [instagram-reels-receipt.json](../../data/instagram-reels-receipt.json).

Lessons now in the [publish-episode skill](../../.agents/skills/publish-episode/SKILL.md):

- `@handle` in a caption becomes an Instagram mention of an unrelated account. Write `GitHub: handle`.
- The creator chose to label the cloned narration with Instagram's AI label. The switch did not respond to automated clicks, so the creator then chose to post without it. The live Reel shows no AI-info marker.
- Chrome screenshots from mac-cu stayed stale for minutes. The accessibility tree showed the real state ("공유 중", then "릴스가 공유되었습니다"). The 30 MB Reel took about five minutes to finish sharing.
