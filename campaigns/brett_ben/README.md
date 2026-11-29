# BrettLiftsXP + BenDaDonnn x Puffco (Content Rewards)

32 upload-ready GTA 6 clips, 16 per streamer, for two Content Rewards campaigns. Each clip sits in its tool's `shorts/` folder (`brett_*` and `ben_*`) with a matching `.txt` caption.

| Campaign | Pay | Paid once a clip earns | Platforms | Source |
|---|---|---|---|---|
| [BrettLiftsXP GTA VI Clipping](https://contentrewards.com/c/campaigns/954cf1f2-1a69-4f0f-b46c-18a9dfddb219) | $0.50 to $2 per 1K views | $2 (cap $100) | IG, TikTok, YT | Twitch VOD [2942868012](https://www.twitch.tv/videos/2942868012), 28 Nov 2026, 2:42:06 (rules: recent streams only) |
| [BenDaDonnn x Puffco GTA 6](https://contentrewards.com/c/campaigns/bb66f9eb-b90e-4dd0-8cee-9f3cd566c9a0) | $1 per 1K views | $2 (cap $400) | IG, TikTok, YT, X, FB | Kick VOD "IM IN GTA 6", 19 Nov 2026, 2:35:25 (rules: Ben using Puffco while playing GTA 6) |

## No duplicates: one quarter per tool

| Tool | Brett range | Ben range |
|---|---|---|
| autoclip | 0:00 to 40:31 | 0:00 to 38:51 |
| openshorts | 40:31 to 1:21:03 | 38:51 to 1:17:42 |
| supoclip | 1:21:03 to 2:01:34 | 1:17:42 to 1:56:34 |
| viralcutter | 2:01:34 to 2:42:06 | 1:56:34 to 2:35:25 |

(`ben_04_this_my_fourth_one` starts at 1:56:04 and runs 40s past the supoclip boundary. No other tool uses that moment.)

## Format

- 1080x1920, 30 fps, H.264 + AAC 48 kHz, loudness normalised to -14 LUFS, metadata stripped.
- 3-second hook title, then word-by-word burned-in captions. Each tool keeps its own caption colour (autoclip yellow, openshorts blue, supoclip green, viralcutter red). Swear words are masked in the burned captions.
- Brett: facecam on top, gameplay below, with Twitch chat cropped out.
- Ben: the layout switches automatically. Facecam over gameplay during GTA, and an enlarged room camera when the stream cuts to the room (where the Puffco moments happen).
- Brett: his Twitch banner (from the campaign's asset folder) sits on every clip, as his rules require. Captions include `@brettliftsxp` and his Twitch link.
- Ben: every clip has Puffco in it (device, hits or shoutouts), plus a small "BenDaDonnn x Puffco GTA 6" tag, because the brief rejects clips with no Puffco. Captions include `W @puffco` and `#BenDaDonnn #Puffco`.

## Before posting (campaign rules)

- Brett: join https://whop.com/clips-by-jai (required for approval), put his Twitch and YouTube links in the bio, and when a clip hits the minimum, send the analytics screen recording he asks for.
- Ben: no gambling clips and nothing highly offensive.

## Posting

`posting_order.json` lists all 32 clips with the two streamers interleaved, strongest first. Every clip goes to both YouTube Shorts (@LeonidaMomentsGTA) and the shared Instagram account. After each post goes live, submit its link on the campaign page.

## Rebuild

`pipeline/transcribe.py` (faster-whisper small.en, word timestamps) produces `words.json`. Then run `pipeline/render.py <vod.mp4> <words.json> pipeline/<streamer>_<tool>.json <out_dir> <tool>`.
