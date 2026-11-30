/**
 * Reads back what YouTube holds for an episode's uploads: privacy, processing,
 * caption languages and playlist membership. Usage: tsx scripts/verify-youtube.ts SE-0007
 */
import { getAuthorizedYouTubeClient } from "../src/services/youtube/auth";
import { loadWorkspaceState } from "../src/lib/state";

const id = process.argv[2];
if (!id) throw new Error("Usage: tsx scripts/verify-youtube.ts SE-XXXX");
const state = await loadWorkspaceState();
const episode = state.episodes[id];
if (!episode) throw new Error(`${id} has no state entry`);
const youtube = await getAuthorizedYouTubeClient();
for (const [format, data] of Object.entries(episode.formats ?? {})) {
  const upload = (data as { upload?: { videoId: string; playlists?: string[] } }).upload;
  if (!upload) { console.log(`${format}: not uploaded`); continue; }
  const video = (await youtube.videos.list({ part: ["status", "snippet", "processingDetails"], id: [upload.videoId] })).data.items?.[0];
  const captions = (await youtube.captions.list({ part: ["snippet"], videoId: upload.videoId })).data.items ?? [];
  console.log(`${format}: ${upload.videoId} privacy=${video?.status?.privacyStatus} upload=${video?.status?.uploadStatus}` +
    ` processing=${video?.processingDetails?.processingStatus ?? "n/a"} title="${video?.snippet?.title}"`);
  console.log(`  captions: ${captions.map(c => c.snippet?.language).sort().join(", ") || "none"}`);
  const playlists = (await youtube.playlists.list({ part: ["snippet"], mine: true, maxResults: 50 })).data.items ?? [];
  for (const name of upload.playlists ?? []) {
    const playlist = playlists.find(p => p.snippet?.title === name);
    const items = playlist ? (await youtube.playlistItems.list({ part: ["snippet"], playlistId: playlist.id!, videoId: upload.videoId })).data.items ?? [] : [];
    console.log(`  playlist "${name}": ${items.length ? "contains video" : "MISSING"}`);
  }
}
