import { spring } from "remotion";

const config = { damping: 9, stiffness: 170, mass: 0.6 };

/** 0 at rest, rises past 1 with a springy overshoot, then wobbles back to 0. */
export function springBump(ageSec: number, fps: number): number {
  if (ageSec < 0) return 0;
  const rise = spring({ frame: ageSec * fps, fps, config });
  const fall = spring({ frame: (ageSec - 0.22) * fps, fps, config });
  return rise - fall;
}

/** 0 before the cue, springs to 1 with a small overshoot. */
export function springIn(ageSec: number, fps: number): number {
  return ageSec < 0 ? 0 : spring({ frame: ageSec * fps, fps, config: { damping: 11, stiffness: 190, mass: 0.7 } });
}
