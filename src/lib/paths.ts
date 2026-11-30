import path from "node:path";
import { fileURLToPath } from "node:url";

const CURRENT_DIR = path.dirname(fileURLToPath(import.meta.url));

export const PROJECT_ROOT = path.resolve(CURRENT_DIR, "../..");
export const DATA_DIR = path.join(PROJECT_ROOT, "data");
export const EVOLUTION_JSON_PATH = path.join(DATA_DIR, "evolution.json");
export const STATE_JSON_PATH = path.join(DATA_DIR, "state.json");
export const PROPOSALS_CACHE_DIR = path.join(DATA_DIR, "proposals");
export const EPISODES_DIR = path.join(PROJECT_ROOT, "episodes");
export const SECRETS_DIR = path.join(PROJECT_ROOT, "secrets");
export const REMOTION_ENTRY = path.join(PROJECT_ROOT, "src/remotion/index.ts");
/** Rendered and published video files live on the media volume, one folder per episode. */
export const MEDIA_VIDEOS_DIR = process.env.MEDIA_VIDEOS_DIR?.trim() || "/Volumes/medias/Videos/SwiftEvolution";

export type VideoFormat = "long" | "short";

/**
 * Normalizes proposal identifiers like "1", "0001", "se-1", "SE-0001" into "SE-0001".
 */
export function normalizeProposalId(input: string): string {
  const cleaned = input.trim().toUpperCase();
  const match = /^(?:SE-?)?(\d+)$/.exec(cleaned);
  if (!match) {
    throw new Error(`올바르지 않은 Proposal ID 형식입니다: "${input}" (예: SE-0001 또는 1)`);
  }
  const num = Number.parseInt(match[1], 10);
  if (num <= 0) {
    throw new Error(`Proposal 번호는 1 이상이어야 합니다: "${input}"`);
  }
  return `SE-${String(num).padStart(4, "0")}`;
}

/**
 * Extracts numeric SE number from a proposal ID like "SE-0001" -> 1.
 */
export function parseProposalNumber(id: string): number {
  const normalized = normalizeProposalId(id);
  return Number.parseInt(normalized.slice(3), 10);
}

export interface EpisodePaths {
  id: string;
  dir: string;
  proposalMd: string;
  promptMd: string;
  scriptJson: string;
  renderPropsJson: string;
  audioDir: string;
  audioLongDir: string;
  audioShortDir: string;
  audioCustomDir: string;
  outDir: string;
  /** Episode folder for video files on the media volume. */
  mediaDir: string;
  formatAudioDir: (format: VideoFormat) => string;
  manifestPath: (format: VideoFormat) => string;
  subtitlesPath: (format: VideoFormat) => string;
  videoPath: (format: VideoFormat) => string;
  /** Korean burned-in copy used for Reels and review. */
  koVideoPath: (format: VideoFormat) => string;
  /** Ending-check receipt kept in the repository next to the other outputs. */
  endingsReceiptPath: (format: VideoFormat) => string;
  thumbPath: (format: VideoFormat) => string;
}

/**
 * Returns all canonical file and directory paths for a given episode ID.
 */
export function getEpisodePaths(id: string): EpisodePaths {
  const normalized = normalizeProposalId(id);
  const dir = path.join(EPISODES_DIR, normalized);
  const audioDir = path.join(dir, "audio");
  const audioLongDir = path.join(audioDir, "long");
  const audioShortDir = path.join(audioDir, "short");
  const audioCustomDir = path.join(audioDir, "custom");
  const outDir = path.join(dir, "out");
  const mediaDir = path.join(MEDIA_VIDEOS_DIR, normalized);
  const videoName = (format: VideoFormat) => `${normalized}-${format === "long" ? "16x9" : "9x16"}`;

  const formatAudioDir = (format: VideoFormat) => (format === "long" ? audioLongDir : audioShortDir);

  return {
    id: normalized,
    dir,
    proposalMd: path.join(dir, "proposal.md"),
    promptMd: path.join(dir, "prompt.md"),
    scriptJson: path.join(dir, "script.json"),
    renderPropsJson: path.join(dir, "render-props.json"),
    audioDir,
    audioLongDir,
    audioShortDir,
    audioCustomDir,
    outDir,
    mediaDir,
    formatAudioDir,
    manifestPath: (format) => path.join(formatAudioDir(format), "manifest.json"),
    subtitlesPath: (format) => path.join(formatAudioDir(format), "subtitles.srt"),
    videoPath: (format) => path.join(mediaDir, `${videoName(format)}.mp4`),
    koVideoPath: (format) => path.join(mediaDir, `${videoName(format)}-ko.mp4`),
    endingsReceiptPath: (format) => path.join(outDir, `${videoName(format)}.mp4.endings.json`),
    thumbPath: (format) =>
      path.join(outDir, format === "long" ? `${normalized}-thumb.png` : `${normalized}-short-thumb.png`),
  };
}

/**
 * Fails unless the media volume that holds MEDIA_VIDEOS_DIR is mounted and writable.
 * Video files must never fall back to the internal disk.
 */
export async function ensureMediaDir(dir: string): Promise<void> {
  const { access, mkdir, constants } = await import("node:fs/promises");
  const volume = dir.startsWith("/Volumes/") ? dir.split("/").slice(0, 3).join("/") : undefined;
  if (volume) {
    try { await access(volume, constants.W_OK); }
    catch { throw new Error(`미디어 디스크 ${volume}가 연결되어 있지 않습니다. 영상을 내장 디스크에 쓰지 않으므로 연결한 뒤 다시 실행하세요.`); }
  }
  await mkdir(dir, { recursive: true });
}

