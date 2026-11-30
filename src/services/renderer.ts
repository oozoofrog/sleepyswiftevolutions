import { execFile } from "node:child_process";
import { randomUUID } from "node:crypto";
import { promisify } from "node:util";
import fs from "node:fs/promises";
import path from "node:path";
import { bundle } from "@remotion/bundler";
import {
  ensureBrowser,
  renderMedia,
  renderStill,
  selectComposition,
} from "@remotion/renderer";
import { getConfig } from "../config/env";
import { ensureMediaDir, getEpisodePaths, REMOTION_ENTRY, type VideoFormat } from "../lib/paths";
import { linkBackgroundMusic, listMusicLibrary } from "../lib/music";
import { maxStage, updateEpisodeState, writeJsonAtomic } from "../lib/state";
import { buildSceneTimeline } from "../lib/timeline";
import {
  type AudioManifest,
  AudioManifestSchema,
  type EpisodeScript,
  type RenderInputProps,
} from "../schema/script";
import { loadAndValidateScript } from "./script-generator";

import { checkEndings, checkRenderedFile } from "./ending-check";

const MACOS_CHROME_FALLBACK = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

async function loadOptionalManifest(
  proposalId: string,
  format: VideoFormat,
): Promise<AudioManifest | undefined> {
  const paths = getEpisodePaths(proposalId);
  const manifestFile = paths.manifestPath(format);
  try {
    const raw = await fs.readFile(manifestFile, "utf8");
    return AudioManifestSchema.parse(JSON.parse(raw));
  } catch (error) {
    if ((error as NodeJS.ErrnoException)?.code === "ENOENT") {
      return undefined;
    }
    throw error;
  }
}

const run = promisify(execFile);

async function prepareNarration(script: EpisodeScript, format: VideoFormat, allowSilentPreview = false) {
  const manifest = await loadOptionalManifest(script.proposalId, format);
  if (!manifest && allowSilentPreview) return undefined;
  await checkEndings(script, format, manifest);
  if (!manifest || script.narrationMix !== "soft") return manifest;
  const { audioDir } = getEpisodePaths(script.proposalId);
  for (const scene of manifest.scenes) {
    const target = scene.audioFile.replace(/\.[^./]+$/, ".soft.m4a");
    const temporary = path.join(audioDir, target + "." + randomUUID() + ".m4a");
    try {
      // Keep the original take and cue times. Only the render copy receives EQ.
      await run("ffmpeg", ["-v", "error", "-i", path.join(audioDir, scene.audioFile),
        "-af", "highpass=f=65,equalizer=f=215:t=q:w=1.3:g=-3.5,equalizer=f=520:t=q:w=1.1:g=-2,treble=f=5600:g=-1.8,lowpass=f=10500,volume=1.12",
        "-c:a", "aac", "-b:a", "144k", temporary]);
      await fs.rename(temporary, path.join(audioDir, target));
      scene.audioFile = target;
    } finally {
      await fs.rm(temporary, { force: true });
    }
  }
  return manifest;
}

async function resolveBrowserExecutable(): Promise<string | undefined> {
  const config = getConfig();
  if (config.remotion.browserExecutable) {
    return config.remotion.browserExecutable;
  }
  try {
    await ensureBrowser();
    return undefined;
  } catch {
    try {
      await fs.access(MACOS_CHROME_FALLBACK);
      return MACOS_CHROME_FALLBACK;
    } catch {
      throw new Error(
        "Remotion 브라우저를 준비하지 못했습니다. Google Chrome을 설치하거나 .env에 REMOTION_BROWSER_EXECUTABLE 경로를 지정하세요.",
      );
    }
  }
}

/**
 * Writes episodes/SE-XXXX/render-props.json for Remotion Studio preview.
 */
export async function prepareStudioProps(
  proposalId: string,
  format: VideoFormat = "long",
): Promise<{
  script: EpisodeScript;
  propsPath: string;
  audioDir: string;
  compositionId: string;
  hasManifest: boolean;
}> {
  const script = await loadAndValidateScript(proposalId);
  const manifest = await prepareNarration(script, format, true);
  const paths = getEpisodePaths(script.proposalId);

  await fs.mkdir(paths.audioDir, { recursive: true });
  const props: RenderInputProps = {
    script,
    format,
    manifest,
  };
  await writeJsonAtomic(paths.renderPropsJson, props);

  return {
    script,
    propsPath: paths.renderPropsJson,
    audioDir: paths.audioDir,
    compositionId: format === "long" ? "SwiftEvolutionLong" : "SwiftEvolutionShort",
    hasManifest: Boolean(manifest),
  };
}

export interface RenderEpisodeOptions {
  format?: VideoFormat | "both";
  thumbsOnly?: boolean;
  includeThumbs?: boolean;
  concurrency?: number;
  /** Render without background music when the script names none. */
  allowNoMusic?: boolean;
  onProgress?: (label: string, progress01: number) => void;
}

export interface RenderedFormatResult {
  format: VideoFormat;
  videoPath?: string;
  thumbPath?: string;
  durationSec: number;
  totalFrames: number;
  usedAudioManifest: boolean;
}

/**
 * Bundles Remotion project once per episode and renders 16:9 / 9:16 videos and thumbnails.
 */
export async function renderEpisode(
  proposalId: string,
  options: RenderEpisodeOptions = {},
): Promise<RenderedFormatResult[]> {
  const config = getConfig();
  const script = await loadAndValidateScript(proposalId);
  const paths = getEpisodePaths(script.proposalId);

  const formats: VideoFormat[] =
    options.format === "both" || !options.format ? ["long", "short"] : [options.format];
  const includeThumbs = options.includeThumbs ?? true;
  const thumbsOnly = options.thumbsOnly ?? false;
  const concurrency = options.concurrency ?? config.remotion.concurrency;
  if (!thumbsOnly && !script.backgroundMusic && !options.allowNoMusic) {
    throw new Error(
      `배경 음악을 아직 고르지 않았습니다. \`pnpm evo music ${script.proposalId}\`로 미리듣기를 만들어 들어 본 뒤 ` +
      `\`pnpm evo music ${script.proposalId} --pick <곡>\`으로 고르세요. 음악 없이 렌더링하려면 --no-music을 붙이세요.`,
    );
  }

  await fs.mkdir(paths.audioDir, { recursive: true });
  await fs.mkdir(paths.outDir, { recursive: true });
  if (!options.thumbsOnly) await ensureMediaDir(paths.mediaDir);

  const manifests = new Map<VideoFormat, AudioManifest | undefined>();
  for (const format of formats) {
    manifests.set(format, thumbsOnly
      ? await loadOptionalManifest(script.proposalId, format)
      : await prepareNarration(script, format));
  }
  const browserExecutable = await resolveBrowserExecutable();
  const unlinkMusic = await linkBackgroundMusic(script, paths.audioDir);
  let serveUrl: string;
  try {
    serveUrl = await bundle({
      entryPoint: REMOTION_ENTRY,
      publicDir: paths.audioDir,
    });
  } finally {
    await unlinkMusic();
  }

  const results: RenderedFormatResult[] = [];

  try {
    for (const format of formats) {
      const manifest = manifests.get(format);
      const timeline = buildSceneTimeline(script, format, manifest);
      const inputProps: RenderInputProps = {
        script,
        format,
        manifest,
      };

      let renderedVideoPath: string | undefined;
      let renderedThumbPath: string | undefined;

      if (!thumbsOnly) {
        const compId = format === "long" ? "SwiftEvolutionLong" : "SwiftEvolutionShort";
        const composition = await selectComposition({
          serveUrl,
          id: compId,
          inputProps: inputProps as unknown as Record<string, unknown>,
          browserExecutable,
        });

        const outputLocation = paths.videoPath(format);
        let lastReportedPct = -1;
        await renderMedia({
          composition,
          serveUrl,
          codec: "h264",
          outputLocation,
          inputProps: inputProps as unknown as Record<string, unknown>,
          concurrency,
          browserExecutable,
          overwrite: true,
          onProgress: ({ progress }) => {
            const pct = Math.floor(progress * 100);
            if (pct >= lastReportedPct + 10 || pct === 100) {
              lastReportedPct = pct;
              options.onProgress?.(`${script.proposalId} ${format} video`, progress);
            }
          },
        });
        if (manifest?.scenes.some(s => s.endingDigest)) await checkRenderedFile(outputLocation, paths.endingsReceiptPath(format), manifest, true);
        renderedVideoPath = outputLocation;
      }

      if (includeThumbs || thumbsOnly) {
        const thumbCompId = format === "long" ? "ThumbnailLong" : "ThumbnailShort";
        const thumbProps = { script, variant: format };
        const thumbComposition = await selectComposition({
          serveUrl,
          id: thumbCompId,
          inputProps: thumbProps,
          browserExecutable,
        });
        const thumbOutput = paths.thumbPath(format);
        await renderStill({
          composition: thumbComposition,
          serveUrl,
          output: thumbOutput,
          inputProps: thumbProps,
          imageFormat: "png",
          browserExecutable,
          overwrite: true,
        });
        renderedThumbPath = thumbOutput;
      }

      if (renderedVideoPath) {
        await updateEpisodeState(script.proposalId, (prev) => {
          const formatsState = { ...(prev?.formats ?? {}) };
          formatsState[format] = {
            ...(formatsState[format] ?? {}),
            renderedAt: new Date().toISOString(),
            durationSec: timeline.totalDurationSec,
          };
          return {
            id: script.proposalId,
            episodeNumber: script.episodeNumber,
            title: script.proposalTitle,
            proposalState: script.proposalState,
            swiftVersion: script.swiftVersion,
            stage: maxStage(prev?.stage ?? "pending", "rendered"),
            updatedAt: new Date().toISOString(),
            formats: formatsState,
          };
        });
      }

      results.push({
        format,
        videoPath: renderedVideoPath,
        thumbPath: renderedThumbPath,
        durationSec: timeline.totalDurationSec,
        totalFrames: timeline.totalFrames,
        usedAudioManifest: Boolean(manifest),
      });
    }
  } finally {
    // Clean up temporary bundler directory created by @remotion/bundler
    if (path.isAbsolute(serveUrl) && serveUrl.includes("remotion")) {
      await fs.rm(serveUrl, { recursive: true, force: true }).catch(() => undefined);
    }
  }

  return results;
}

export interface MusicPreviewResult {
  track: string;
  file: string;
}

/**
 * Renders audio-only previews of the episode's narration mixed with each shared track.
 * The previews use the production BackgroundMusic component and ducking, so they match
 * the final mix. Narration audio MUST exist first (`pnpm evo voice`).
 */
export async function renderMusicPreviews(
  proposalId: string,
  options: { format?: VideoFormat; seconds?: number; tracks?: string[] } = {},
): Promise<MusicPreviewResult[]> {
  const format = options.format ?? "long";
  const seconds = options.seconds ?? 45;
  const script = await loadAndValidateScript(proposalId);
  const paths = getEpisodePaths(script.proposalId);
  const manifest = await prepareNarration(script, format);
  if (!manifest) throw new Error("음성이 없습니다. 먼저 `pnpm evo voice`를 실행해 주세요.");

  const library = await listMusicLibrary();
  const tracks = options.tracks?.length ? options.tracks : library;
  const missing = tracks.filter(track => !library.includes(track));
  if (missing.length) throw new Error(`공용 음악 폴더에 없는 곡: ${missing.join(", ")}`);
  if (!tracks.length) throw new Error("assets/music/에 곡이 없습니다.");

  const outDir = path.join(paths.outDir, "music-preview");
  await fs.mkdir(outDir, { recursive: true });
  const unlinks = [];
  for (const track of tracks) unlinks.push(await linkBackgroundMusic({ backgroundMusic: track }, paths.audioDir));
  let serveUrl: string;
  try {
    serveUrl = await bundle({ entryPoint: REMOTION_ENTRY, publicDir: paths.audioDir });
  } finally {
    for (const unlink of unlinks) await unlink();
  }

  const browserExecutable = await resolveBrowserExecutable();
  const compId = format === "long" ? "SwiftEvolutionLong" : "SwiftEvolutionShort";
  const results: MusicPreviewResult[] = [];
  for (const track of tracks) {
    const inputProps = {
      script: { ...script, backgroundMusic: { file: track, duckUnderNarration: true as const } },
      format,
      manifest,
    } as unknown as Record<string, unknown>;
    const composition = await selectComposition({ serveUrl, id: compId, inputProps, browserExecutable });
    const lastFrame = Math.min(composition.durationInFrames, Math.round(seconds * composition.fps)) - 1;
    const file = path.join(outDir, `${format}-${track.replace(/\.[^.]+$/, "")}.m4a`);
    await renderMedia({
      composition, serveUrl, codec: "aac", outputLocation: file, inputProps,
      frameRange: [0, lastFrame], browserExecutable, overwrite: true,
    });
    results.push({ track, file });
  }
  return results;
}

/** Writes the chosen shared track into the episode script. */
export async function pickBackgroundMusic(proposalId: string, track: string): Promise<string> {
  const library = await listMusicLibrary();
  if (!library.includes(track)) throw new Error(`공용 음악 폴더에 없는 곡입니다: ${track}`);
  const script = await loadAndValidateScript(proposalId);
  const scriptPath = getEpisodePaths(script.proposalId).scriptJson;
  const raw = JSON.parse(await fs.readFile(scriptPath, "utf8"));
  raw.backgroundMusic = { file: track, duckUnderNarration: true };
  await fs.writeFile(scriptPath, `${JSON.stringify(raw, null, 2)}\n`);
  return scriptPath;
}
