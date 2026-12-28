---
name: film-photo-reels
description: Makes vertical Instagram and TikTok reels from the user's own film scans and Fujifilm X-M5 digital photos, for their film photography account. Use whenever the user mentions their film account, their Fuji X-M5, film simulations, analog photos, film scans, a roll of film, negatives, contact sheets, 35mm or 120, or asks for a reel, slideshow, hook, caption or posting ideas for their photos, even if they don't name this skill. Also use it to find a photo's colour palette. Includes scripts that build the reel, above all a photography ASMR style with real shutter clicks, plus idea formats and caption rules. Not for their Egyptian riddle cartoon account.
---

# Film photo reels

Help the user turn film scans into reels. They are a photographer, not a programmer: use short, simple English, do the technical work yourself, and send a finished video, not commands.

## What matters most

- **The photo is the point.** Never recolour, sharpen, denoise, retouch or crop a scan unless asked. Grain and colour are why people shoot film. The script shows every photo whole.
- **Never invent facts.** Camera, film stock, place and story come only from the user. If one is missing, leave it out or ask.
- **Free tools only** unless the user agrees to spend. There is no music, so no music licence to worry about; the ASMR style only needs its shutter credit.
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

## Main style: photography ASMR

The user tried many looks and loves this one, so **use it by default** unless they ask for something else. Each scene fills the screen out of focus, comes into focus, the shutter clicks and the screen goes black for a moment, then the whole photo appears over its own dark, blurred background with a short title and one small line of text. The sound is close camera clicks, with no music.

```
python3 scripts/make_asmr_reel.py story.json --out reel.mp4 --cover cover.png
```

```json
{"hook": "GEM on X-M5", "subtitle": "Grand Egyptian Museum", "shots": [
  {"photo": "mask.jpg", "text": "Framing", "center": [0.5, 0.5], "zoom": 1.16, "seconds": 3.7},
  {"photo": "pyramid.jpg", "text": "Scale", "note": "People show how big a place is.", "seconds": 4.5, "clicks": 3}]}
```

- Only `photo` is required. Paths are relative to the JSON file. `center` (0 to 1) and `zoom` choose the full-screen view before the click: put the subject there, and keep strangers' faces out of close-ups.
- The cover is the first scene with `hook` on one line and a small `subtitle` under it, such as the full name of the place. The user doesn't want the title larger, or the cover without a subtitle. Send `--cover` too, for the user to upload as the cover. Each photo is numbered automatically (1/6, 2/6...). `info` is a small line under the last photo.
- Order: the strongest photo first, the second strongest last, and quick ones in between. Give the strong ones 3 to 4.5 seconds and 2 or 3 clicks, the others about 2.7 seconds. Aim for 6 photos and under 20 seconds.
- Drop near-duplicates only, and tell the user which one you left out.
- **The words follow one professional topic.** Under each photo goes only a one-word `text` title. Give a `note`, one short sentence, to the last photo alone: the user removed the others. No jokes. Name the topic in the caption, not on the cover. Composition is the first topic; light, architecture, materials or how the photo was taken also fit. Use a new topic for each reel, and only say what the photo really shows.
- The shutter recording needs credit. Put this in the caption: `Shutter sound: horsthorstensen (Freesound), CC BY-SA 3.0, edited`.

### Settings

The defaults are the user's final version, so change one only when asked, by adding `"style": {...}` at the top level of the story file:

| Setting | Default | Choices |
|---|---|---|
| `frame` | `"thin"` | `"none"`; `"thin"` white border like a print; `"polaroid"` with title and number on the white part |
| `numbers` | `true` | `false` hides 1/6, 2/6... |
| `cover_size`, `subtitle_size` | 136, 54 | cover title and the small line under it |
| `title_size`, `note_size`, `number_size` | 76, 40, 34 | text under each photo |
| `font`, `font_weight` | Cormorant Garamond, 500 | any .ttf path; weight 300 to 700 for the bundled font |
| `arabic_font` | Amiri Bold | any Arabic .ttf path; used by itself for Arabic text |

Both fonts are in `assets/` with their licences, so nothing needs installing. Text lines up on its visible left edge, and hyphens in names like X-M5 are drawn short and straight. In Arabic, titles start on the right; keep the cover title and subtitle in one language.

Tall phones show a reel zoomed in about 23%, hiding some 51 px on each side, so the script keeps everything 100 px in. Don't place anything closer to the edge. Instagram also softens fine grain; have the user turn on "Upload at highest quality" before uploading the original file.

`--preview pages.png` saves one picture of the cover and all pages in seconds: check it before making the video. `--silent` leaves the sound out. After a render, compare small differences on the full-size cover: letters shouldn't touch a bright edge in the photo; move `center` slightly if they do.

### Colour palette

```
python3 scripts/palette.py photo1.jpg photo2.jpg --chart palette.png
```

It lists each photo's main colours (hex, name, share of the photo) and a readable text colour. The reel uses that text colour by itself. To choose another from the list, set `"color": "#becbd8"` on that shot; pick a light one. Send the chart when the user asks about a photo's colours, but don't put swatches or colour names in the reel: they asked for those to go.

### Song

The default is no music. If the user wants a calm song, suggest two or three real, slow, instrumental ones, and have them add it inside Instagram or TikTok, where it is licensed: song at about 10 to 15%, original sound at 100%, so the clicks stay in front. Don't put a commercial song into the file.

### Caption, hashtags and time

- Caption: simple, lower case, like a person. A short first line that makes people look ("look closely at 5/6"), one line with the place and camera, a tiny question, then the shutter credit. No advert tone and no invented story.
- Hashtags: at most 5, which is Instagram's limit: place, camera brand, camera model, style, country. They help search more than reach, so put the place and camera in the caption too.
- Time: ask which day, then look up that day with a connected scheduling tool (Metricool has a best time tool) in Africa/Cairo time. Say if the data isn't from this account; the riddle account is a different one. The user's own Instagram Insights beat any general advice.

### Rejected

What the user rejected, so don't bring it back: colour swatches in the reel (they look machine-made), jokes on the photos, a very large cover title, a sentence under every photo, film burns, flying zooms, sliding pieces, small photos on plain pages, very fast slideshows of similar photos, background music mixed into the file, and computer-made shutter sounds.

## Other formats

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
