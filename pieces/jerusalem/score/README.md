# Full score

The arranged full score of Parry's "Jerusalem" — exactly what the recording plays, in concert pitch.

| File | |
|---|---|
| [Jerusalem_full_score.pdf](Jerusalem_full_score.pdf) | The score to read or print (8 pages, A3) |
| [Jerusalem_full_score.musicxml](Jerusalem_full_score.musicxml) | MusicXML, for any notation program |
| [Jerusalem_full_score.mscz](Jerusalem_full_score.mscz) | MuseScore Studio 4 file |
| [score_style.mss](score_style.mss) | The MuseScore style used for the engraving |

- **Source**: Parry's own orchestration (1918; J. Curwen & Sons full score, IMSLP #153807, public domain), transcribed in [`../transcription/`](../transcription/).
- **Added for this recording**:
  - the tune in trumpet 1 and horn 1;
  - woodwind and horn 3 doublings in "And did the Countenance Divine";
  - piccolo, tuba, organ, harp and percussion (cymbals, bass drum, triangle, tam-tam, tubular bells).
- **Layout**: five bars to a page (six on the last), empty staves hidden. The choir (the voice part in Parry's score) is not in the recording, so it is not in this score.
- **Notation**: everything is in concert pitch. Piccolo and double basses use their usual octave transposition.
- **How it is made**: [`scripts/arranged_score.py`](../scripts/arranged_score.py) writes the MusicXML from the same data the recording is rendered from, and MuseScore Studio 4 engraves it from the command line (run from the repository root):

```bash
_env.nosync/venv/bin/python pieces/jerusalem/scripts/arranged_score.py
```
