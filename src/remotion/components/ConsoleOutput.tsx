import React from "react";
import { useVideoConfig } from "remotion";
import { springBump, springIn } from "../springBump";
import type { Scene } from "../../schema/script";
import type { ResolvedSceneTiming } from "../../lib/timeline";
import { FONT_MONO, FONT_SANS, THEME } from "../theme";

type Output = NonNullable<Scene["consoleOutput"]>;

/** Program output under the code panel. Lines appear when the narrator says them. */
export function ConsoleOutput({ output, timing, now, portrait }: {
  output: Output; timing: ResolvedSceneTiming; now: number; portrait: boolean;
}) {
  const age = (cue?: string, offsetSec = 0) => {
    if (!cue) return Infinity;
    const anchor = timing.cues.find(item => item.text === cue);
    return anchor ? now - anchor.startSec - offsetSec : -1;
  };
  const { fps } = useVideoConfig();
  const bump = (target: string) => Math.max(0, ...(output.mentions ?? [])
    .filter(item => item.target === target).map(item => springBump(age(item.cue, item.offsetSec), fps)));
  const spinAge = output.spin ? age(output.spin.cue, output.spin.offsetSec) : -1;
  // Iterations accelerate so the count reads as "never ends" within a few seconds.
  const count = spinAge > 0 ? Math.floor(12 * spinAge + 900 * spinAge ** 3) : 0;
  const size = portrait ? 34 : 30;
  return <div data-layout-part="console" data-layout-id={`console-${output.lines.map(l => l.text).join("-")}${output.spin ? "-spin" : ""}`}
    style={{ borderRadius: 10, border: `1px solid ${THEME.borderSubtle}`, background: "rgba(14, 13, 11, 0.55)",
      padding: "14px 22px", display: "grid", gap: 8, minHeight: size * 1.6 }}>
    <div style={{ font: `600 ${size * 0.62}px ${FONT_SANS}`, color: THEME.textSecondary, letterSpacing: "0.04em" }}>출력</div>
    <div style={{ display: "flex", gap: 34, alignItems: "baseline", minHeight: size * 1.3 }}>
      {output.lines.map((line, i) => {
        const shown = line.cue ? springIn(age(line.cue, line.offsetSec), fps) : 1;
        if (shown === 0) return null; // unspoken values take no room, so the spin row starts at the left
        const b = bump(line.text);
        return <span key={i} style={{ display: "inline-block", font: `600 ${size * 1.25}px ${FONT_MONO}`,
          color: b > 0.05 ? THEME.swiftAmber : THEME.textPrimary, opacity: Math.min(1, shown * 1.6),
          transform: `translateY(${(1 - shown) * 14}px) scale(${0.55 + 0.45 * shown + 0.28 * b})` }}>{line.text}</span>;
      })}
      {output.spin && (!output.spin.until || age(output.spin.until.cue, output.spin.until.offsetSec) < 0) && <>
        <span style={{ display: "inline-block", font: `600 ${size}px ${FONT_MONO}`, color: THEME.textPrimary,
          transform: `scale(${1 + 0.28 * bump("watch")})` }}>{output.spin.watch}</span>
        <span style={{ display: "inline-block", font: `500 ${size * 0.9}px ${FONT_MONO}`, color: spinAge > 0 ? THEME.swiftAmber : THEME.textSecondary,
          fontVariantNumeric: "tabular-nums", transformOrigin: "left center", transform: `scale(${1 + 0.22 * bump("count")})` }}>반복 {count.toLocaleString("en-US")}회</span>
      </>}
    </div>
  </div>;
}
