# The original: what is known about ZUN's "Native Faith"

Research done 2026-12-07 from text sources only (no audio was downloaded). Each point has a confidence: **high** (a primary source or a calculation from the game's data), **medium** (several secondary sources agree), **low** (identified by ear by fans, or a single source).

## The piece

- "ネイティブフェイス" (Native Faith) is the theme of Suwako Moriya, the Extra-stage boss of *東方風神録 ~ Mountain of Faith* (Team Shanghai Alice, 2007-08-17). It appears only in the full game (the trial has no Extra stage). It was not re-recorded on any of ZUN's music CDs, and there is no official MIDI. **High.**
- The official soundtrack (download release, 2021-08-28) has it as track 15, 6:00 long. **High.**
- ZUN's Music Room comment, in short: a cheerful, driving piece whose melody is deliberately Japanese-sounding and childlike, which suits Suwako. Though it sounds bright, it is really a hellishly hard piano piece, and with its very fast piano it is even more playful than Kanako's theme. **High** (read in the game's text as published by thpatch).

## Tempo, length and form

The game's BGM file (thbgm.dat, 44.1 kHz 16-bit stereo PCM) has, for this track: intro 4.995 s, loop 167.561 s, total 172.557 s. **High** (two independent decodings of thbgm.fmt agree).

- 167.561 s at **164 bpm** is 458.0006 beats; at 165 bpm (the fan MIDI's tempo) it would be 460.8. 458 beats is 114 bars of 4/4 and one bar of 2/4: exactly bars 2-116 of the fan MIDI, whose bar 83 is 2/4. So the MIDI's bar structure is right and its tempo 0.6 % fast. **High.**
- The soundtrack's 6:00 is the intro, the loop twice and a fade of about 20 s (4.995 + 2 × 167.561 = 340.1 s). Other tracks on the same album fit the same rule. **High.**
- The loop point, 4.995 s in, is where bar 5 starts if the file begins 0.6 s before bar 2 (bars 2-4 last 4.390 s at 164 bpm). The loop then runs from bar 5 to the end of bar 116 and through bars 2-4 again: the opening chords come back every time round. **Medium** (it rests on the length of the silence before bar 2, which is not known).
- Key: D minor, with a passage in B major (bars 60-65). **Medium.**

## Instruments

From a fan spreadsheet that identifies the sounds of ZUN's music by ear (Touhou + Fangame Sound Sources, tab "Windows Era 2", entry "15. ネイティブフェイス"; its pre-2019 data come from the 2008-2011 "reproducing ZUN's sound sources" threads):

| Instrument | Sound | Confidence |
|---|---|---|
| Piano | Edirol HQ Super Quartet "St.Concert": a stereo concert grand, harder and more cutting than the Roland SD pianos | instrument high, sound medium |
| Strings | Edirol SD-90 "St.Strings": ROM strings with a quick attack | medium |
| Saw lead | SD-90 "Oct.JP Saw": a JP-8000-style supersaw doubled an octave up | low-medium |
| Marimba | SD-90 "St.Marimba" | low-medium |
| Bass | Super Quartet "Jazz Bass" and "Rock Bass": electric, fingered and picked | medium |
| Drums | Steinberg LM-4 Mark II, a processed acoustic studio kit ("Gator Kit"); not a GS kit | kit type medium, name low |

- No trumpet (the "ZUN trumpet" of most of the game's other themes), choir, guitar, pads, bells or orchestra hits are listed for this piece. **Medium.**
- Which part plays what is not written anywhere. The fan MIDI's channel 4 (no program; the melody an octave lower, and arpeggios) could be the saw, the marimba or a second piano; its channel 5 (bars 60-65) is most likely the marimba; its square lead in bars 2-3 is most likely the saw. **Low.**
- ZUN's equipment at the time: Cubase (his own words, 2005), the Edirol SD-90 (bought 2001, seen in a 2010 TV report), Super Quartet and LM-4 (fan identification). **High / medium.**
- Mixing habits seen by fans in this era: open hi-hats hard left and closed ones left of centre, cymbals right. **Low-medium** (about ZUN's mixes in general, not this track).

## How the fan MIDI differs

1. Tempo 165 bpm instead of 164.
2. The bass is GS program 32 (acoustic bass); the original's is electric. Three notes, MIDI 13 and 14 (17-18 Hz), are a sub-octave doubling or a transcription error (at bar 5 a C#0 sounds with A1).
3. The intro's top line is a square lead; the original's lead is a saw.
4. No part is marked as marimba.
5. The drums are mapped to a GS kit; the original's kit is a processed acoustic one.

## Sources

- Music Room text: srv.thpatch.net/lang_ja/th10/musiccmt.js and lang_en (entry 15).
- THBWiki "Native Faith" (GitHub mirror): github.com/Delsin-Yu/THBWiki-Markdown, sources/Native_Faith.md.
- BGM loop data: github.com/IgNit3R/TouhouBGMPlayers, docs/tracklist.csv.
- Touhou + Fangame Sound Sources: docs.google.com/spreadsheets/d/1S6LNDa2HR0OioQpbNQ6yR28Nl-d9WbSNaWq7mSRI_1g.
- "ZUNの音源を再現するスレ" archives: jbbs.shitaraba.net/bbs/read_archive.cgi/computer/41116/ (1228827155, 1247834287, 1272790862).
- MusicBrainz release bd2dfc72-54e4-4d8b-a249-0bd6f0416823 (soundtrack track lengths).
- Wikipedia, "ZUN (video game developer)" (Cubase; *Bohemian Archive in Japanese Red*, 2005, p. 166).
- dic.nicovideo.jp/a/ネイティブフェイス; remywiki.com/ネイティブフェイス; automaton-media.com/articles/newsjp/20210708-168125/; roland.com/global/products/hq_super_quartet/.
