# What gets views (checked 2026-12-18 17:00 UTC)

## 3D Loop
| Video | Views | Note |
|---|---|---|
| Sandwich on the bench (narrated kindness story) | 1234 | WINNER: 13 likes, 6 comments |
| Aakhri Laddoo (Hindi funny cartoon) | 347 | second |
| Sorter, last cube, trees, umbrella, Hindi others | 0-4 | posted within ~3 h of each other |

What it tells us:
1. **Emotional "kindness comes back" story with a clear hook in the first line = the format that works.** Make more of these: same voice style, a hook title "He did X every day…", a twist ending.
2. **Too many uploads close together kills each one.** Six videos inside 3 hours split the test audience; most got 0 views. From now on space 3D Loop uploads at least 2-3 hours apart (max 4-5 a day), which also stays under YouTube's daily upload cap.
3. Satisfying loops got almost nothing, so they stay dropped (matches the user's "I want stories").
4. Hindi funny cartoons did OK (347). Worth an occasional Hindi narration of our best stories later.
5. Comments ask for more stories: always answer and ask "what story next?".

## Update 2026-12-19 08:45 UTC
Sandwich 1265 (still the winner), Aakhri Laddoo 476, sorter 12, Golu-Mini love 8, tree kid 4, ghost 3, umbrella 0.
Nothing posted in the 3 h bunch took off. Tomorrow's six are spaced 2 h apart (08:20-18:20) to test spacing properly.
Next: more kindness-comes-back stories with a hook title "He/She did X every day…". Porch story (same style) went out 08:20; check it next run.

## Kids gate
Made for kids, so comments are off. Pip episodes go out 3 a day.

## Every run
- list_channel_posts for both channels, get_insights on the last 10, note winners here.
- list_replies on every recent 3D Loop video, reply to any comment we have not answered (one warm line + a question).

## Render tip
Before finish_narrated, if frames look grainy run `tools/denoise_frames.sh WORK_DIR` (strong per-frame denoise, originals kept in WORK_DIR/orig). The airport Short went from 54 MB of grain to a clean 3 MB.

## 2026-12-19 YouTube upload limit
- 3D Loop hit YouTube's daily upload limit ("exceeded the number of videos they may upload") after 9 videos on 12-19 (one was the foreign puppy upload). Keep to 4-5 a day; schedule the rest for the next day.
