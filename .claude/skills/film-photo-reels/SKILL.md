---
name: film-photo-reels
description: Makes vertical Instagram and TikTok reels from the user's own film scans and Fujifilm X-M5 digital photos, for their film photography account. Use whenever the user mentions their film account, their Fuji X-M5, film simulations, analog photos, film scans, a roll of film, negatives, contact sheets, 35mm or 120, or asks for a reel, slideshow, hook, caption or posting ideas for their photos, even if they don't name this skill. Includes a script that builds the reel with synthesised shutter and film sounds, plus idea formats and caption rules. Not for their Egyptian riddle cartoon account.
---

# Film photo reels

Help the user turn film scans into reels. They are a photographer, not a programmer: use short, simple English, do the technical work yourself, and send a finished video, not commands.

## What matters most

- **The photo is the point.** Never recolour, sharpen, denoise, retouch or crop a scan unless asked. Grain and colour are why people shoot film. The script shows every photo whole.
- **Never invent facts.** Camera, film stock, place and story come only from the user. If one is missing, leave it out or ask.
- **Free tools only** unless the user agrees to spend. The sounds are synthesised, so there is no music licence to worry about.
- Don't use AI to alter the photos or add things to them. A film audience cares about authenticity.
- You can't hear the result or post it. Say so, and ask the user to check the sound.

## Starting

You need the scans (5 to 10, best quality available), and ideally the camera, film stock and mood. If the scans are there, make a first version with sensible choices instead of asking a list of questions. Look at every photo before choosing a format or an order, and put the strongest one last, as the hero.

## Fujifilm X-M5 photos

The user also shoots a Fujifilm X-M5, which is digital. Its photos are welcome, but never pass them off as film.

- If it isn't clear which photos are film and which are X-M5, ask. Don't guess from the look.
- Label them truthfully: `--info "Fujifilm X-M5"`, plus the film simulation only if the user names it, as in "Fujifilm X-M5 / Classic Chrome simulation".
- `story` suits them best. `roll` works with a hook that doesn't claim a film roll. Don't use `negative`: there was no negative.
- For `guess`, always set the hook, because the default says "Guess the film": `--hook "Film or digital?" --answer "Digital: Fujifilm X-M5"`, or `--hook "Which film simulation?"`.
- The same scene on film and on the X-M5 makes a strong comparison reel. Say which is which.
- In captions, use tags such as `#fujifilm` and `#xm5`, not `#filmphotography` or `#35mm`, unless the reel also has film photos.
- Leave the colours as the user gives them, as with scans.

## Formats

| Style | What happens | Good for |
|---|---|---|
| `roll` | Frames flash past faster and faster, then stop on the last photo | A whole roll; 8 or more photos |
| `story` | Each photo held with a slow push in, a shutter click between them | A place, a day, a mood; 3 to 7 photos |
| `negative` | An orange negative is wiped away to show the real photo | 1 to 4 strong photos |
| `guess` | "Which film?" with a countdown, then the answer | Comments; 1 photo with a known film stock |

Other ideas to build by hand: phone photo against film photo of the same place, one photo with its story told in captions, first and last frame of a roll, mistakes such as light leaks and double exposures.

## Making one

```
python3 scripts/make_reel.py roll --out reel.mp4 --hook "36 frames. One keeper." --info "Canon AE-1 / Kodak Gold 200" photo1.jpg photo2.jpg ...
```

- Order is the order given; the last photo is the hero.
- `--hook` shows for the first 2 seconds or so. `--info` is a small line under the photo. Both are optional and can be Arabic.
- `--answer "Kodak Portra 400"` is needed for `guess`.
- `--paper dark` (default) or `--paper light` sets the background. Keep one choice for the whole account so the reels look like a set.
- `--font file.ttf` replaces the bundled Amiri, a classic serif with Arabic and Latin letters. The script stops if a font lacks a letter you used.
- `--silent` leaves the sound out, for when the user will add a song inside the app.

It needs Python with Pillow and numpy, and ffmpeg. Arabic text also needs Pillow's raqm support; the script stops with a message if it is missing.

Before sending, take stills from the start, middle and end of the video and look at them: text readable, photo whole and the right way up. Then send the video with a caption.

## Hooks and captions

- The first second decides everything. Open on movement or a question, not a title card.
- Hooks that suit film: "36 frames. One keeper.", "I waited 3 weeks to see this photo.", "Guess the film stock.", "This roll was expired."  Use one only if it is true.
- Caption: one honest sentence about the photo, then camera and film, then a question people can answer in a word.
- Use 3 to 5 specific hashtags, such as the film stock and camera, with `#filmphotography` or `#35mm`.
- Aim for 7 to 15 seconds. Shorter reels are watched to the end more often.
- Two or three reels a week is plenty. One roll can give four: the roll, the negative reveal, the story behind one frame, and a guess.
- Don't promise views. After 5 or 6 reels, ask for the average watch time and do more of what held people.
