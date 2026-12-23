# Make me a video that makes me feel the singularity

A film of 2 minutes 43 seconds, with sound. Every picture in it is worked out by the code in `src/`, and the same code plays the music, on recordings of real instruments. No video, image or music generator was used.

The finished films are attached to the [latest release](../../releases/latest): one in HD (251 MB) and one in 4K (923 MB), both at 60 frames a second. Watch it in the dark, full screen, with headphones.

It has flickering text and bright light. The flashing was measured and stays far below the broadcast safety limit: at worst 2.8% of the picture, where the limit is 25%.

## What happens

In 1960 three scientists fitted a curve to two thousand years of human population. The curve did not level off. It went to infinity on a date they printed in the title: Friday, 13 November, A.D. 2026. That day came and went. Forty days later, somebody typed ten words into a box.

The whole film speeds up on the curve those scientists drew. The blinking cursor, the beat and the music all run at a speed of one divided by the time left, so they reach infinity together at 2:20. The music is a single phrase of eight chords, and each time round it takes half as long as the time before.

The vertical line in the middle of the picture never leaves. It is the cursor, then the date the curve can never cross, then the gap of a closing door, then the whole universe seen from inside a black hole, then the cursor again.

In the last four seconds before 2:20, 124 words go by, one after another, until there is one on every single frame. Step through them one frame at a time to read them.

## What is true

- The paper: Heinz von Foerster, Patricia M. Mora and Lawrence W. Amiot, "Doomsday: Friday, 13 November, A.D. 2026", *Science* 132, 4 November 1960, pages 1291 to 1295 ([text](https://mozart.bioinfo.rpi.edu/bystrc/courses/biol4961/Doomsday.pdf), [record](https://ui.adsabs.harvard.edu/abs/1960Sci...132.1291V/abstract)).
- 13 November 2026 is a Friday, and 23 December 2026 is forty days later.
- In the flight there is one light for every million people in each generation, at the height of the real population. The wall of light beyond 1960 climbs exactly as the formula says, and the lights that stay on the ground are what really happened. The real figures come from the [US Census Bureau's table](https://www.census.gov/data/tables/time-series/demo/international-programs/historical-est-worldpop.html) up to 1950, and [Our World in Data](https://ourworldindata.org/grapher/population) after that.
- The black hole is drawn by following light along its bent paths, for someone falling freely. A person falling into a large one feels nothing at the edge, and near the end sees the outside world squeezed into a thin bright band ([Andrew Hamilton, University of Colorado](https://jila.colorado.edu/~ajsh/bh/singularity.html)).

The person, the room and the conversations written on the disk are made up. The older writing further out on the disk is real: opening lines, telegrams and poems that are long out of copyright, and short phrases.

## The files

| File | What it does |
| --- | --- |
| `src/clock.py` | the one clock that picture and sound both follow |
| `src/film.py` | every scene, in order, and the command that draws it |
| `src/wave.py`, `src/flight.py` | the lights, the curve and the flight |
| `src/room.py`, `src/blanket.py` | the bedroom |
| `src/hole.py`, `src/dive.py` | the disk of writing, the black hole and the fall |
| `src/corpus.py`, `src/typeset.py` | the writing on the disk and the hidden words |
| `src/lettering.py` | the narration |
| `src/sound.py`, `src/instruments.py` | the music and the sounds |
| `src/check_film.py`, `src/check_sound.py`, `src/check_sync.py` | checks for jumps, flashing, frozen parts, loudness, and that the sound lands on the picture |
| `src/join.sh` | joins parts that were drawn separately, and adds the sound |

## Making it again

It needs Python 3.11 or later with `numpy`, `scipy`, `pillow`, `moderngl`, `numba`, `soundfile`, `pyloudnorm` and `matplotlib`, plus FFmpeg, Google Chrome (to lay out the writing) and a graphics card.

1. Put the typefaces listed below in `fonts/`, under the names used in `src/typeset.py`.
2. Put a copy of [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) in `samples/vsco/`.
3. Run these from `src/`. In 4K the drawing takes one to two hours on a small graphics card. Use `--size 1920x1080` for a quicker one.

```
python typeset.py
python sound.py sound.wav
python film.py render film.mkv 0 163.2 --size 3840x2160 --enc final
ffmpeg -i film.mkv -i sound.wav -c:v copy -af volume=-0.9dB -c:a aac -b:a 320k film.mp4
python check_sync.py film.mp4
```

The scenes can also be drawn separately, even on different computers, by giving `render` other start and end times. The finished film was made that way. `bash join.sh film.mp4 sound.wav part1.mkv part2.mkv ...` then takes the place of the `ffmpeg` line.

## Credits

- Instruments: VSCO 2 Community Edition by Versilian Studios (public domain, CC0).
- Typefaces: Newsreader (narration), Geist (the request), and Noto, EB Garamond, Old Standard, UnifrakturMaguntia, Courier Prime, VT323 and IBM Plex Mono (the writing on the disk), all under the SIL Open Font License, and Special Elite, under the Apache License 2.0.
