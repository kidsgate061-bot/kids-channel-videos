# Kids Gate channel: standing rules (read before any work)

Claude runs this YouTube channel as manager. The owner's standing instructions are below and apply to every video.

## Quality bar (never lower it)
- **"Best of best":** top graphics and cinematic scenes, aiming at the look of the top cozy-story channels
  (Cozy Village Tales "The Little Tree Hut That Protected Their Farm" 203.9M; Ghiblivillagestorytime "Hubby's Luv During Pregnancy Part 2" 164.2M).
- **Retention target: at least 60% average view percentage** on every video. Check it every morning (Windsor field `average_view_percentage`).
- Original stories and characters only: never copy another channel's story, characters or footage.

## Quality gate: 9/10 minimum for every video (owner's rule, updated 2026-12-30)
Score every video and Short before it ships, against the reference channels (each 9-10):
| Area | What 9.5 means |
|---|---|
| Story | Emotional hook in 3 s, one open question, payoff in the last 20 s, Part 2 set up |
| Look | Rich, detailed, warmly lit sets; expressive faces; smooth, natural movement; no empty frames |
| Voice | Warm, human-sounding, emotional narration and character voices |
| Sound | Score that follows the emotion, ambience (wind, fire, birds), sound effects on actions |
| Packaging | Feeling-plus-reveal title, thumbnail with a clear face and emotion, hook description |
| Shorts | Native 9:16, 30-45 s, hook text on frame 1, end card to the next part |
**Hold lifted by the owner (2026-12-30 14:45 UTC, "finish fast and upload"):** post the upgraded Part 2 at about 9 and its Shorts. Free tools only. Write the score in the episode's script_plan.md. **3 videos a day AND minimum 9/10 for every video** (owner, 2026-12-30: "3 a day with all minimum 9"). Free tools only. Score honestly against the two reference channels and never inflate. Put every free improvement into each video (painterly finish in finish_long, voice polish, expressive faces, fuller sets, film camera, strong thumbnails). Tell the owner the honest score of each video, and which area keeps it under 9. Report honestly when a fix needs credits or the owner.

## The 7-step script chart: every video and Short goes through it before writing
Inputs for this channel:
1. Niche: cozy, heart-warming animated animal stories (3D)
2. Audience: families; kids 5-15 watching with parents; adults 18-35 who watch cozy animation to unwind
3. Topic: one simple emotional story per video
4. Goal: subscribers (each Short feeds the full video and the next part)
5. Tone: simple, warm English narration (Hindi/Spanish only as dubs on separate channels)

Steps:
1. **Audience insight:** problems, frustrations, desires, questions, mistakes, objections, emotions, their exact words (10 each). Pick the ONE strongest feeling for this story.
2. **Content angle:** main problem; current belief; belief after watching; main insight; why they stop scrolling; emotional angle. Write 3 angles and pick the strongest.
3. **Hooks:** 5 text hooks and 5 verbal hooks, with no clickbait. Pick the best of each. The text hook is the first on-screen line; the verbal hook is the first narration line (within 3 s).
4. **Script:** HOOK, VALUE (story tension), SOLUTION (payoff), CTA. Spoken, short sentences, no filler, no intro, small open loops.
5. **Retention pass:** where viewers drop off (cut it), the strongest curiosity line (put it early), an open loop paid off at the end, what to shorten, and one earned pattern interrupt (e.g. switching from narrator to dialogue).
6. **CTA:** 5 options matching the goal. Pick one.
7. **Output** (save as `episodes/<ep>/short_script.md` or `script_plan.md`): audience insight, angle, text hook, verbal hook, final script, retention fixes, 5 CTAs, final CTA, on-screen text and keywords.

Worked example: `episodes/cozy02-foxden/short_script.md`.

## Format rules learned from data
- Long videos: 2-2.5 min cozy stories; open on the most emotional moment, title card after.
- A new shot every 2-4 s; no dead pauses; one open question answered in the last 20 s.
- Every long video gets a 30-45 s vertical Short cut using the chart, with an end card for the next part.
- Make series (Part 2, Part 3): continuations of hits do best.
- Titles for everyone (feeling + reveal), no "for kids" wording. New cozy videos are **not made for kids**; the older Tiko kids episodes stay made for kids.
- Description: first line = hook or open loop, then the story tease, then the CTA ("Part 2 is next, subscribe"), then 5-7 trending hashtags (see `analytics/hashtags.json`).

## Production notes
- Pipeline: `tools/narrate.py`, then `tools/tiko3d.py` (scenes in `tools/tiko_cozy.py`), then `tools/oidn_frames.py` (GRADE=cozy), then `tools/finish_long.py`.
- The cloud container restarts when idle and kills background renders: stay in the turn while rendering, or schedule check-ins that relaunch `render_cozy.sh`.
- Upload limits: the shared Uplika YouTube cap and Windsor's 1 upload a day both reset at 08:00 UTC.
- **Best viewing time (owner: "schedule as per best time"):** go public between 19:00 and 21:30 India time (13:30-16:00 UTC), before the UK evening and the US after-school hours. Upload at 08:0x UTC as private with options.youtube.publishAt (Uplika) or publish_at (Windsor) at the public time. Spread the day's videos about 30-60 min apart; the long video goes at 15:00 UTC. Switch to YouTube Studio's "When your viewers are on YouTube" times once it shows them.
- **Posting slots (learned 2026-12-30, only 1 video went out that day):** Uplika's cap is shared with every Uplika user and runs out during the day, so schedule Shorts for 08:02-08:30 UTC, right after the reset. Use Windsor's 1 daily upload for the long video. Have the next day's videos rendered and scheduled the evening before; never leave a day's posts depending on a same-day render.
- Never handle the owner's Google password. Spending credits (vidIQ, Keyframe, Meshy) needs the owner's yes; the owner chose free tools only.
- **Voice: free only (owner, 2026-12-30: "stick to free").** Use Kokoro (tools/narrate.py); spend no vidIQ credits on voice. Raise the voice score with free means: the best-fitting Kokoro voices per character, slower and warmer pacing, pauses before emotional lines, and gentle room reverb.
- Keep old Shorts public (owner, 2026-12-31): never hide or delete the old learning and gag Shorts.
- Commit straight to main.

## Daily output (owner rule, 2026-12-30)
**3 videos every day** (the owner's day is India time, UTC+5:30): normally 1 long video through Windsor plus 2 story Shorts through Uplika, all scheduled from 08:02 UTC. Keep the next day's 3 rendered and scheduled the evening before. After posting, analyse that day's numbers, name the problem and fix it in the next video.

## Analyse before every new video (owner, 2026-12-31: "analyse every time and fix when you generate new videos")
Before writing or rendering ANY new video or Short:
1. Pull the latest numbers (Windsor get_data, youtube, account 219075): views, average % watched, likes, comments and traffic source per video, plus the retention curve of the newest long video. Data lags 2-3 days.
2. Read analytics/content_review.md and the newest analytics/channel_analytics_*.md.
3. Write 3 lines into the new episode's script_plan.md under "What the data says": what worked, what failed, and the fix this video carries.
4. Apply the fix in the script, title, thumbnail or Short before rendering. After posting, check it again.

## New-video checklist (from the 2026-12-31 analysis)
- Story only: story videos hold viewers (Chick Best Friend Short 102%, Treehouse 99.5%); gag, counting and learning Shorts got 0 views. Keep the old ones public, make no new ones.
- Open on the emotional moment in the first second. (2027-01-01: fox Part 1 is only 2.9% watched, so viewers leave in about 4 s. The first 3 seconds must show a character in trouble, in close-up, with their own voice; never a wide establishing shot first.) The old kids long videos lost viewers in seconds (6% watched).
- Every long video gets a story Short that links to it, and the next part is promised at the end.
- Post a question comment on every new video right after it goes up (the channel has 0 comments, so YouTube has no sign that people like it).
- Same fox family, numbered parts, the same title style, so suggested videos (85% of our views) can chain Part 1 → 2 → 3.
- Check every finished video before posting: per-second brightness (no black or too-dark shot), contact sheet, audio level. Parts 3 and 4 each had a broken shot caught this way.

## Daily content review (every morning, and on every new post)
For every video posted in the last 7 days, write a row in `analytics/content_review.md`:
1. **Did the fix happen?** Check it against the chart: hook in the first 3 s, title is feeling plus reveal, thumbnail matches the hook, description hook and CTA, made-for-kids setting, length, a Short cut exists, the Part 2 promise.
2. **Is it working?** Views at 24 h, 48 h and 7 d; average view % against the 60% target; likes, comments and subs gained; traffic source (Shorts feed, browse, search, suggested).
3. **Where are we lacking?** Name the weakest metric and the likely cause (packaging = low views, hook = early drop, story = mid drop, ending = no subs).
4. **Next change:** one concrete fix, applied that day (title, thumbnail or description through Windsor), or carried into the next script.
If a fixed thing still doesn't work after 3 posts, change approach: a new format test, not the same again.

## Shorts title rule (data, 2027-01-02)
"\"Bramble? You Came?\" 🥹🦊 #shorts" got 163 views in under 24 h; the same story with a question title got 0. Title every story Short with the most emotional spoken line in quotes, then 🥹 and one emoji; open on that moment. Avoid question or teaser titles for Shorts.

## Upload limits learned (2027-01-02)
- Windsor's free plan allows only **5 YouTube uploads a week** (resets Monday 00:00 Pacific). Post long videos and Shorts through Uplika; keep Windsor for thumbnails, title and description edits, and analytics.
- Uplika scheduledAt must be 10+ min ahead when the call runs; approval waits can eat that, so set it 30+ min ahead.
