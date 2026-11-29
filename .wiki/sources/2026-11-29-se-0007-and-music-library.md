---
type: chronicle
date: "2026-11-29"
---

# SE-0007 production and the shared music library

The creator asked for the SE-0007 episode from an earlier Orca research session. The forum record was then read directly through the Discourse JSON of topics 31, 255, 259, 469 and 512. Gregor's acceptance post (512/1), Owens's timings (255/17), Thorsten's withdrawal (255/23) and Gribenko's `continue` concern (259/1) are quoted from the original posts. [Research notebook](../../episodes/SE-0007/research.md) · [Storyboard](../../episodes/SE-0007/storyboard.md) · [Script](../../episodes/SE-0007/script.json)

Spoken Korean text MUST spell code words, numbers and dates in Hangul, as in SE-0005 and SE-0006. The first SE-0007 draft left `continue`, `stride`, `zip`, `while`, `defer`, `C` and dates in Latin script. Fifteen readings were corrected and the affected scenes were synthesized again. Code highlight times come from the project forced aligner on the final audio.

The creator asked to keep background music in one place and to choose it by ear before rendering. Tracks live in `assets/music/`. `pnpm evo music <id>` mixes each track under the episode's real narration with production ducking. `--pick` records the choice. `render` stops until a track is chosen. [Music library](../../assets/music/catalog.json)

The creator supplied six synth-pop loops with their generators. A rendered loop at 40.85 seconds showed an 82 ms dropout at the seam. AAC encoder padding caused it. The library now encodes loops as FLAC, and no dropout was measured at three seams. `evening-keys-2` and `quiet-pulse-2` remake the two older tracks, whose sources were lost. Their chords and rhythm were measured from the originals. The creator kept the originals for SE-0001 to SE-0006 and chose `lunar-concurrency` for SE-0007.

Later the same day the creator found `lunar-concurrency` a poor fit and asked for an addictive repeating kick that stays out of the narration. Measurement showed its kick at 2.5 dB above the offbeat and its 1–4 kHz band at −38 dB. Three kick-forward house loops were added: `deep-commit`, `low-tide-loop` and `warm-compile`. Each one measures 12–17 dB of on-beat kick emphasis and −50 dB or lower in the speech band. The engine gained an optional sidechain pump (`pump_db`). Tracks without it render byte-identically. The creator chose `warm-compile` for SE-0007.

The creator then asked to show the printed values and to bounce on-screen content when the narrator mentions it. SE-0007 gained an output panel (`consoleOutput`) and a shared spring bump for output values, the endless-loop counter, timeline dates and repeated code fragments.
