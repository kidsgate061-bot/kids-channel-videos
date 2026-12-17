# Autopilot plan: both channels

Claude runs both channels 24x7. Uploads, scripts, comments and research need no approval.

## Daily schedule (UTC)
| Time | Channel | What happens |
|---|---|---|
| 09:17 | Kids gate | upload 1 Pip story · reply to comments · make 1 new video |
| 10:41 | 3D Loop | upload 1 narrated story or loop · reply to comments · make 1 new video |
| 13:17 | Kids gate | same |
| 15:41 | 3D Loop | same |
| 19:17 | Kids gate | same |
| 21:41 | 3D Loop | same |

= 3 uploads a day on each channel, with at least 3 finished videos always waiting.

## What each channel makes
- **Kids gate** (made for kids): funny wordless 3D Pip the Chick stories with a twist in the first 2 seconds.
- **3D Loop** (general audience, can earn money and get comments): about 2 of every 3 are narrated
  faceless 3D cartoon stories (emotional or funny "he did one strange thing" stories, 35-60 s,
  soft piano, bold captions); the rest are funny satisfying 3D loops.

## How a video gets made
Trend check (Uplika YouTube search) → original script → narrator voice (Kokoro, offline) →
3D scenes in Blender (tools/story3d.py, tools/pip3d.py, loops/loops3d.py) → stills checked →
render → music + captions (tools/finish_*.py) → upload with a curiosity title + hashtags.

## Every Monday
Compare views per video, write down which topics and formats won, make more of those.

## Limits to know
- Uploads go through Uplika (its YouTube upload allowance is shared and resets 08:00 UTC) and
  Windsor (1 a day on the free plan). If both are full, the video goes out on the next run.
- Shorts thumbnails come from the video itself, so every video opens on a strong first frame.
  Custom thumbnails for long videos need the channel verified at youtube.com/verify.
- vidIQ AI video credits are used up (2 left); everything is rendered here for free instead.
