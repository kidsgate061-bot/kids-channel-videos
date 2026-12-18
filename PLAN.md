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
- Channels are phone-verified: every Sunday (11:23 UTC) each channel gets a 2-6 minute compilation
  of the week with a custom thumbnail (tools/make_compilation.py). Long videos also build watch hours.
- vidIQ AI video credits are used up (2 left); everything is rendered here for free instead.

## Getting better every week (the user's ask: better animation, 3D and cartoons)
Every new story adds at least one visual upgrade to tools/story3d.py, then keeps it for all later stories:
1. Softer, richer light: a real sky texture, warm bounce light, and soft shadows.
   ✅ (story 003) night scenes with street lamps, glowing windows, car headlights and lightning.
2. Better characters: rounder bodies, bendy knees and elbows, hands, blinking, and mouths that move with feelings.
3. Camera like a film: depth of field (blurry background), slow push-ins, and over-the-shoulder shots.
   ✅ (story 003) depth of field (DOF) and cameras that follow a walking character (cam(follow=...)).
4. Living sets: grass, flowers, birds, moving clouds, and rain or leaves when the story needs them.
   ✅ (story 003) real falling rain (rain()), a wet shiny road, and a street set (street()).
5. More sets: a home, a school, a street, a shop, and a beach.
   ✅ (story 004) a home: snowy house front with porch, opening door, porch lamp that flickers, fence gate, and a cosy dining room
   with a decorated tree and candle light; falling snow (snow()); a granny character (Person(granny=True)).
6. Smoother motion: 30 fps renders and higher sample counts as soon as render time allows.

## Focus change (the user, 2026-12-18): 3D Loop first
- 3D Loop: 5 uploads a day (08:41, 11:41, 14:41, 17:41, 20:41 UTC); each run makes a new story or Underestimated Short plus a quick satisfying loop.
- Kids gate: still 3 uploads a day from its ready Pip episodes; it renders a new one only when fewer than 2 are waiting, and never while a 3D Loop render runs.
