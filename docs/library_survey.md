# Survey of Free, High-Quality Orchestral Sample Libraries (BBC SO Discover Class)

Survey date: 2026-11-28. Target project: `/Volumes/Logitec1TB-SSD/Music/Jerusalem_Orchestra`

## 0. Premises and How to Read This

* I did **only reading and searching**. I did not download, install, buy, sign in, register or change any licence.
  I did not log in to Native Access or Muse Hub. For HALion / VST Sound content (it may be protected), I looked only at file names and did not extract the contents.
* Environment: Intel iMac (x86_64), macOS 26 (Darwin 25.6), Kontakt 7/8 in the **Player edition**, rendering with DawDreamer (VST3) and sfizz (SFZ).
* Meaning of the tags: **[Verified on this Mac]** checked on this Mac, **[Web]** stated on an official page or in an article, **[Unverified]** could not be read or could not be confirmed.
* **Limits of the quality assessments**: I found no independent review that compared these libraries with BBC SO Discover under the same conditions (VI-Control has a thread comparing Berlin Free Orchestra and BBCSO Discover, but it returned 403 and I could not read it).
  The "quality assessment" below rests on the specifications (dynamic layers, round-robins, microphones) and on the wording of introductory articles and reviews. **The final judgement is to play the same phrase on each library and compare by ear.**

---

## 1. Conclusions (Read This Part First)

### 1.1 First step: authorise the SSO Discover that is already on the SSD

`/Volumes/Logitec1TB-SSD/Spitfire/Spitfire Symphony Orchestra - Discover` (5.3 GB, for Kontakt Player) is **already downloaded and not yet registered**.
No further download is needed. Once the user does **Add Serial → Add Product** in Native Access, it becomes usable (procedure in `research/kontakt_sso/REPORT.md` §1).
BBC SO Discover has two weaknesses: the samples do not change with playing strength, and the attack is slow. SSO Discover addresses these with **dynamics as a crossfade of recorded dynamic layers** (CC1, up to 4 layers; this is from the official manual and Spitfire's comparison table, and I have not yet measured it on this Mac), and it provides strings, brass, woodwinds, timpani and harp in a single library.
Weaknesses: the section strings have no legato, there is no Violins 2, and the Horns are a2.

### 1.2 Top three per section (in the order to try them)

| Section | 1st | 2nd | 3rd | Notes |
|---|---|---|---|---|
| **Strings** | **SSO Discover** (installed, needs authorisation). Vn a16 / Va a12 / Vc a10 / Cb a8, Solo Violin legato | **Berlin Free Orchestra** (Orchestral Tools, SINE Player, about 3 GB). Strings as ensemble and solo, up to 2 dynamic layers | **LUX Orchestral Strings Elements** (Sonuscore, Kontakt Player). 5 sections, 4 articulations, the same recordings as the full product | The current BBC SO Discover strings and VPO3 can continue to be used. Muse Strings is not installed and works only in MuseScore, so it comes later |
| **Woodwinds** | The solo woodwinds of **SSO Discover** (Flute / Oboe / Clarinet / Bassoon / Piccolo / Bass Clarinet, Cor Anglais legato). Parry's score has two of each, so setting up two solos gives the "actual number of players" | The solos of **Berlin Free Orchestra** (including Bass Clarinet and Contrabassoon; individual instrument names unverified) | The woodwinds of **The Orchestra Elements** (Sonuscore, about 4 GB), 8 to 12 articulations | Muse Woodwinds (rendered through MuseScore) and BBC SO a3 have already been tried as prototypes (production notes, section 13) |
| **Brass** | **SSO Discover** (Horns a2, Trumpets a2, Tenor Trombones a2, Bass Trombone / Tuba solos, Horn Solo legato) | The brass of **Berlin Free Orchestra** (ensemble and solo; up to 2 dynamic layers) | The brass of **The Orchestra Elements**, 8 to 9 articulations | The current BBC SO Discover brass (Horns a4) has the advantage over SSO in the number of players |
| **Percussion, timpani, harp** | **SSO Discover** (Timpani, Harp, Celeste, Glockenspiel, Tubular Bells and others) | **VCSL / VSCO 2 CE** (CC0, SFZ). VCSL has two timpani sets and a Concert Harp. Fully headless with sfizz | **BBC SO Discover** (installed. Timpani is Short Hits only, so no rolls; Harp, Celeste) | **Whether timpani rolls exist is unverified for SSO, VCSL and VSCO.** This piece uses rolls, so check this first |

For choir and organ, the current VPO3 choir, VCSL Pipe Organ and Burea Church are sufficient. If anything is added, it would be the Choir / Harp of The Orchestra Elements (not yet listened to).

### 1.3 What to pass over (reasons in §4)

* **Muse Strings / Muse Choir**: Muse Sounds can **be played only inside MuseScore Studio** (official FAQ). Muse Strings is not installed on this Mac (only an empty folder). Signing in to Muse Hub has failed in the past.
* **Vienna's free bundle**: small collections such as Big Bang Orchestra Free Basics, and they require an iLok account and a newsletter registration.
* **ProjectSAM The Free Orchestra**: centred on cinematic clusters and staccatos, and unsuited to a hymn arrangement.
* **NI Symphony Essentials Collection**: paid ($399). It is not considered a candidate here.

---

## 2. What This Mac Already Has

### 2.1 Plug-ins

| Plug-in | Location and format | Contents and use |
|---|---|---|
| **BBC Symphony Orchestra** | `/Library/Audio/Plug-Ins/{VST3,Components,VST}`. Universal x86_64 and arm64 [Verified on this Mac] | **BBC SO Discover**. The samples are in `/Volumes/Logitec1TB-SSD/Spitfire/Spitfire Audio - BBC Symphony Orchestra` (229 MB). `bbc.py` plays it from the NKS state without a GUI (proven in use). On 2026-11-28 it was updated from 1.10.0 to **1.15.0** (Repair in Spitfire App 3.4.17). I re-rendered all 29 parts and confirmed they match the old version's rendering (correlation 1.0000, difference below -150 dB), so the latest version is used from now on. A backup of 1.10.0 is in `~/Music/Plugin rollback/` |
| **Kontakt 7 / Kontakt 8** (and the older Kontakt) | VST3 / AU. **Player edition** (KP7 / KP8) [Verified on this Mac, kontakt_sso survey] | The only orchestral library is **SSO Discover** (registered in Native Access on 2026-11-28. Kontakt 8 is 8.14.1, Native Access is 3.26.0) |
| **LABS** | VST3 / AU / VST2, `LABS.app` | LABS Strings, Strings 2, Frozen Strings, Scary Strings, Choir, Amplified Cello Quartet, pianos (3.3 GB on the SSD). For atmosphere; not a substitute for a full orchestra |
| **sforzando** | VST3 / AU / VST2, `sforzando.app` | SFZ player. This project uses `sfizz_render` |
| **UVI Workstation** | AU / VST, `UVIWorkstation.app` | The only thing in `/Library/Application Support/UVISoundBanks` is `Falcon Preset Tour.ufs` (no orchestral content; I did not look for banks elsewhere) |
| **RomPlay 2** (Maize Sampler family, `com.maizesoft.MSP`) | VST3 / AU / VST2 | For the old Maize format. In `~/Library` there are Sketch Piccolo and Sketch Chromatic Perc. The Sketching Orchestra and VSCO2 Orchestra in the SSD's `VST/` are **corrupted** (finding of the ssd-plugins session) and cannot be relied on |
| **HALion Sonic SE / Groove Agent SE** | `/Library/Application Support/Steinberg/Components/*.vst3` (not `/Library/Audio/Plug-Ins/VST3`) | The built-in content is GM-style: HS Strings 01, HS Brass 01, HS Winds 01, HS Choir 01, HS Pipe Organ 01, HS Trumpet / Trombone and others [Verified on this Mac, file names only]. I judge it not to be BBC SO class (I have not listened) |
| Padshop, Retrologue, Reaktor, Piapro Studio, VOCALOID5, Synthesizer V and others | — | Synths and singing-voice synthesis. Not used for the orchestra |

### 2.2 Content

| Location | Contents |
|---|---|
| `/Volumes/Logitec1TB-SSD/Spitfire/` | BBC SO (229 MB), LABS (3.3 GB), **Spitfire Symphony Orchestra - Discover (5.3 GB, registered on 2026-11-28)** |
| NI libraries in `/Users/Shared/` | Kontakt Factory Selection (Band / Synth / Urban Beats / Vintage / World. **No Orchestral category**), Play Series Selection (Analog Dreams, Ethereal Earth, Hybrid Keys), Expansions Selection, Kinetic Treats and others. No orchestral content |
| Muse Hub (`~/Library/Application Support/Muse Hub/Downloads/Instruments`) | Muse Woodwinds (17 kinds, 4.4 GB), Muse Harp (158 MB), Free Vienna Bass Trombones a9 (40 MB). **Muse Strings is an empty folder only and is not installed** [Verified on this Mac] |
| `Jerusalem_Orchestra/libraries/` | VPO3 (698 MB), VCSL_PipeOrgan, Burea_Church (Grand Orgue format, 1.5 GB), GeneralUser GS, `BBCSO_states/` |
| `/Library/Application Support/Steinberg/Content/` | HALion / Groove Agent / VST Sound (about 24 GB in total). Mostly drums, loops and synths |

### 2.3 Current state by section

| Section | Usable libraries (this Mac) | State and weaknesses |
|---|---|---|
| Strings | BBC SO Discover (5 sections), VPO3, HS Strings | Discover does not change timbre with dynamics and has a slow attack (production notes, section 12). SSO Discover was registered on 2026-11-28 (measurement is in the kontakt-sso-check session) |
| Woodwinds | VPO3, BBC SO Discover a3, Muse Woodwinds | VPO3 is the current one. Muse goes through MuseScore, so CC and humanisation have no effect |
| Brass | BBC SO Discover, VPO3, VSL Bass Trombones a9 (Muse) | Discover does not change timbre with dynamics |
| Timpani, percussion | VPO3 timpani (roll layer), BBC SO Discover (Timpani **Short Hits only**, Marimba / Xylophone / Glockenspiel / Tubular Bells) | BBC has no rolls. Spitfire's comparison table does not list percussion for Discover, but it is in the NKS on hand [Verified on this Mac] |
| Harp | BBC SO Discover (Harp and Celeste, Short Sustained), Muse Harp | — |
| Choir, organ | VPO3 choir, LABS Choir, VCSL Pipe Organ, Burea Church | — |

---

## 3. List of Candidates

### 3.1 Contents, licence, size, quality

| Name | Contents | Licence (personal music production) | Size | Quality assessment (sources in §4) |
|---|---|---|---|---|
| **SSO Discover** (installed) | 44 instruments, 74 articulations. Strings, woodwinds, brass, percussion, harp, piano. 11 solos, 3 legatos | Free (for email subscribers). Installation on up to 2 machines at once. The wording on commercial use could not be read [Unverified] | 5.68 GB (5.3 GB on the actual machine) | ○ First-impression articles are favourable. Up to 4 dynamic layers and up to 2 RR (BBC has 1 layer). No independent listening comparison |
| **BBC SO Discover** (current) | 5 string sections, woodwinds a3, brass, timpani, harp, keyboard percussion, piano | Free (instant download since 2022-07) | About 0.2 to 0.36 GB | ◎ Sound On Sound: "knocked it out of the park". 1 layer, no RR, 1 microphone |
| **Berlin Free Orchestra** | 20 solos, 13 ensembles, 67 articulations, 4 legato solos. Strings, woodwinds, brass, percussion (harp and choir not mentioned) | Orchestral Tools' standard EULA. It reads as not hindering the production of works. Terms specific to the free edition could not be read [Unverified] | 6.4 GB uncompressed, about 3 GB after installation | ○ Promising specifications (OT's Berlin line). 2 layers, 2 RR, but a forum post says it "just plays the same sound". No independent review |
| **LUX Orchestral Strings Elements** | Strings in 5 sections. sustain, spiccato, tremolo, sul pont. tremolo | Usable for commercial film, TV and games (Sonuscore's FAQ) | Not stated [Unverified] | ○ The same recording and mix as the full LUX (Production Expert). Only 4 articulations, no legato |
| **The Orchestra Elements** | Strings, brass, woodwinds, harp, choir, percussion. 30 presets | Same as above | About 4 GB | ○ "One of the most complete free orchestral libraries" (Bedroom Producers Blog). Many presets are centred on arpeggiators and patterns |
| **VSCO 2 CE** | Strings, woodwinds, brass, percussion, keyboards (whether harp and timpani are included could not be read) | **CC0** | 2.3 to 3 GB | △ The author himself describes it as "suited to calm pieces, somewhat loose". Partly incorporated into VPO3 already |
| **VCSL** | Percussion (2 timpani sets, Glockenspiel, Marimba, Xylophone, Tubular Bells), Concert Harp, pipe organ and others. No string, brass or woodwind sections | **CC0** | About 5 GB (20 to 75 MB of wav per instrument) | △ Emphasises pitch accuracy and consistency. Mostly RR 1, 2 to 3 velocity layers |
| **Sonatina Symphonic Orchestra** | Strings, brass, woodwinds, timpani, keyboard percussion, harp, choir, pipe organ | CC Sampling Plus 1.0 | 1.39 GB | △ 16 bit / 44.1 kHz from 2011. Already incorporated into VPO3 |
| **Philharmonia / Iowa MIS** | Single-note recordings (all instruments) | Free to use. Redistribution as stand-alone samples is not allowed (Philharmonia) / no restriction (Iowa) | — | △ VPO3 has already incorporated them. Little benefit in using them alone |
| Muse Strings / Muse Choir | Shown as "free" on Muse Hub (summary from a web search). Contents and terms could not be read [Unverified] | **Only inside MuseScore Studio** (official FAQ) | Not stated | △ No independent assessment of quality |
| VSL free bundle | Big Bang Orchestra Free Basics, Celestial Strings, Angelic Choir, Harp Glissandos and other small items | Not stated [Unverified] | 3.4 GB | × Partial collections of material |
| ProjectSAM The Free Orchestra | Cinematic string staccatos, brass clusters, percussion. 14 to 16 patches | "Comes with a Kontakt Player licence". Wording on personal / commercial use could not be read | About 1 GB | × Different purpose |
| LABS (installed) | Atmospheric strings, choir, pianos | Free. Terms could not be read [Unverified] | 3.3 GB on the SSD | × Does not substitute for a full orchestra |
| Kontakt Factory Selection 2 (Komplete Start) | Has Orchestral and Choir categories. Instrument names could not be read [Unverified] | Free | 17 GB for Komplete Start as a whole | △ The installed Factory Selection (v1) has no Orchestral |

### 3.2 Technical aspects (headless rendering from Python, accounts)

Headless tags: **◎** proven in this environment, **○** likely, but needs one GUI session or a check, **△** untested.

| Name | Format / player | Headless rendering | Account / user's work |
|---|---|---|---|
| SSO Discover | Kontakt 7.5.2 to 8.x Player (VST3 / AU). For Intel, macOS 11 to 15 is stated (this Mac is 26) | **○** Kontakt 8 runs under DawDreamer without a GUI [Verified on this Mac]. However, SSO is encrypted, so **after authorisation, the state must be saved once from Kontakt itself**. Whether the saved state can be reloaded without a GUI is untested | In Native Access (Native ID), Add Serial → Add Product. **User's work** |
| BBC SO Discover | Spitfire's own plug-in (VST3 / AU) | **◎** `bbc.py` | Installed |
| Berlin Free Orchestra | SINE Player (VST3 / AU / VST / AAX). macOS 10.15 or later, Intel i5 or later, ARM supported. No mention of macOS 26 | **△** Instrument selection is in the GUI. Whether the state can be saved and reloaded, and whether launching needs a network connection, is not stated. A forum post reports "crash on exit in Dorico" | Create an Orchestral Tools account and obtain it from SINE under My Licenses. **User's work** |
| LUX Elements / Orchestra Elements | Kontakt Player (LUX needs 7.10.9 or later, Orchestra Elements 6.7.1 or later, macOS 12 or later) | **○** Same method as SSO (likely encrypted, so one GUI session is needed to save the state) | A Sonuscore account (order at $0) plus Native Access. **User's work** |
| VSCO 2 CE / VCSL / Sonatina | SFZ (the authors state they were tested with sforzando and sfizz) | **◎** `sfizz_render` (same approach as VPO3) | None. Download only (needs permission) |
| Muse Strings / Choir | MuseSampler (proprietary format). MuseScore Studio only | **△** Only `mscore -o out.wav` (proven with woodwinds). CC and humanisation have no effect; it plays according to the notated dynamics | Muse Hub sign-in (certificate error in the past). **User's work** |
| VSL free bundle | Vienna Synchron Player. macOS 12 or later | **△** iLok licence authorisation (iLok Cloud needs a constant connection) | VSL login, newsletter, iLok. **User's work** |

---

## 4. Notes on Each Library

### 4.1 Spitfire Symphony Orchestra: Discover (SSO Discover)

* **Contents**: 44 instruments, 74 articulations (GearNews says 73), 11 solos (Violin, Piccolo, Flute, Clarinet, Oboe, Cor Anglais, Bassoon, Bass Clarinet, Horn, Trombone, Tuba), 3 legatos. An excerpt of the full SSO (101 instruments, over 600 articulations, 367 GB) recorded at AIR Lyndhurst.
  In the files on hand: Symphonic Strings (Violins / Violas / Celli / Basses), Symphonic Brass, Symphonic Woodwinds, Symphonic Percussion (Timpani, Harp, Celeste, Glockenspiel, Marimba, Tubular Bells, Vibraphone, Xylophone, Drums High / Low, Metal, Toys, Grand Piano), Mixed Ensembles [Verified on this Mac].
* **Differences from BBC SO Discover** (Spitfire's comparison table): up to 4 dynamic layers (BBC has 1), up to 2 round-robins (BBC has 1), 3 legatos (BBC has none), 11 solos, size about 5.68 GB (BBC is about 0.36 GB).
* **Licence**: free (for email subscribers), up to 2 machines at once per person. The wording on personal / commercial use could not be read (the product page returned HTTP 429).
* **Sign-in**: obtain it with the Spitfire App → install Kontakt 8 Player via Native Access, then Add Serial / Add Product.
* **Cautions for this piece** (`research/kontakt_sso/REPORT.md` §4 to 5): the string sections are Long / Pizz / Spicc / Trem with no legato, and there is no Violins 2. Horns are a2. CC1 is a crossfade of dynamic layers (manual). Tightness, attack and determinism are to be **measured after authorisation**.
* **Quality assessment**: Bedroom Producers Blog listened and wrote "sounds incredible", and GearNews gave 4.5 / 5, both favourable. Both are first impressions with no comparison with BBC SO Discover.
* Sources: [FAQ](https://support.spitfireaudio.com/en/articles/12808705-spitfire-symphony-orchestra-discover-faq), [Installation steps](https://support.spitfireaudio.com/en/articles/12769367-how-do-i-install-spitfire-symphony-orchestra-discover), [Differences from BBC SO](https://support.spitfireaudio.com/en/articles/12808999-what-s-the-difference-between-bbc-symphony-orchestra-and-spitfire-symphony-orchestra-discover), [Bedroom Producers Blog](https://bedroomproducersblog.com/2025/11/11/spitfire-symphony-orchestra-discover/), [GearNews](https://www.gearnews.com/spitfire-symphony-orchestra-sounds-presets-synths/)

### 4.2 BBC Symphony Orchestra Discover (current)

* Free with instant download since 2022-07 ([Sound On Sound](https://www.soundonsound.com/news/spitfires-bbcso-discover-now-instantly-free)). Core and Professional are paid and are not covered here.
* Specifications: 1 layer, no RR, mixed 1-microphone, no legato, no solos ([Spitfire's comparison table](https://www.spitfireaudio.com/pages/product-comparison), [Sound On Sound review](https://www.soundonsound.com/reviews/spitfire-audio-bbc-symphony-orchestra-discover)).
* Assessment: Sound On Sound says "knocked it out of the park". It also writes that the subtlety of Core and Pro is absent and that the low strings have bow noise. [SoundGirls](https://soundgirls.org/review-of-bbc-symphony-orchestra-discover/) is also favourable.
* Percussion as seen from the NKS on hand: Timpani is only "Short Hits Discover", and the harp is "Short Sustained" [Verified on this Mac].

### 4.3 Berlin Free Orchestra (Orchestral Tools, SINE Player)

* **Contents**: a "complete symphony orchestra". 20 solos, 13 ensembles, 67 articulations, 4 legato solos, up to 2 dynamic layers and 2 RR (strings and brass), percussion (pitched and unpitched), and auxiliary instruments including Bass Clarinet, Contrabassoon, Tubular Bells and Vibraphone. Mixed 1 microphone. No mention of harp or choir.
  Bedroom Producers Blog writes "34 instruments", which does not match 20 + 13 = 33 ([KVR](https://www.kvraudio.com/product/berlin-free-orchestra-by-orchestral-tools), [BPB](https://bedroomproducersblog.com/2025/03/20/orchestral-tools-berlin-orchestra/)).
* **Size**: 6.4 GB uncompressed, about 3 GB after installation.
* **Licence**: terms specific to the free edition could not be read. The standard EULA ([full text](https://www.orchestraltools.com/legal/license-agreement)) says that commercial use of the software itself is not allowed but that this "does not apply to the work product" (§3(2)). §4 prohibits using the instruments for AI training.
* **SINE Player**: VST3 / AU / VST / AAX, macOS 10.15 or later, Intel Core i5 or later, ARM supported ([get-sine](https://www.orchestraltools.com/store/get-sine), v1.4.5). No mention of macOS 26.
* **Sign-in**: create an Orchestral Tools account and obtain it from My Licenses in SINE ([guide to the free instruments](https://www.orchestraltools.com/free-virtual-instruments)).
* **Headless**: untested. Instrument and timbre selection is in the GUI. No page stated whether the host can save and restore the state, or whether a network connection is needed at launch. First, **the user has to open SINE once in the GUI and try restoring the state with DawDreamer**.
* **Quality assessment**: I found no independent review. A Steinberg forum post says that "the free version's 'Up to 2' just plays the same sound at every dynamic" ([thread](https://forums.steinberg.net/t/orchestral-tools-berlin-free-orchestra/979636)). The VI-Control comparison thread [returned 403 and could not be read](https://vi-control.net/community/threads/new-berlin-free-orchestra-vs-bbcso-discover.161666/).
* Other free items on the same SINE: Helix (string ensemble), Lucent (flute), Layers (chord generation) and others ([list](https://www.orchestraltools.com/free-virtual-instruments)). Contents unverified.

### 4.4 Sonuscore's Free Editions (LUX Orchestral Strings Elements, The Orchestra Elements)

* **LUX Orchestral Strings Elements**: 1st / 2nd Violins, Violas, Celli, Basses. 4 articulations: sustain, spiccato, tremolo and sul ponticello tremolo. The same recording and mix as the full product. Kontakt Player 7.10.9 or later, 8 GB RAM.
* **The Orchestra Elements**: a reduced version of the full The Orchestra Complete. Strings 23 to 25, brass 8 to 9, woodwinds 8 to 12 articulations (the number differs by article), harp, choir, percussion. About 4 GB, Kontakt / Player 6.7.1 or later, macOS 12 or later.
* **Licence**: "Audio made with Sonuscore instruments can be used royalty-free in commercial film, TV, games and advertising" (FAQ on the official page). Registration goes through Native Access.
* **Quality assessment**: Bedroom Producers Blog calls it "one of the most complete orchestral freebies". However, the presets have many arpeggiators and patterns, and the quality of the plain articulations for manual playing cannot be known without listening. There is no article comparing it with BBC SO Discover.
* Sources: [Sonuscore free instruments page](https://www.sonuscore.com/?p=284114), [Production Expert](https://www.production-expert.com/production-expert-1/sonuscores-free-kontakt-instruments-are-well-worth-installing), [Sound On Sound](https://www.soundonsound.com/news/sonuscore-introduce-free-orchestra-elements), [Bedroom Producers Blog](https://bedroomproducersblog.com/2024/07/12/sonuscore-orchestra-elements/)

### 4.5 VSCO 2 Community Edition / VCSL / Sonatina (SFZ, renderable directly with sfizz)

* **VSCO 2 CE**: CC0 ([GitHub](https://github.com/sgossner/VSCO-2-CE), [Versilian](https://versilian-studios.com/vsco-community/)). The folders are Brass, Keys, Percussion, Strings, Woodwinds and others. The SFZ is release 1.1.0, about 2.3 GB. The author writes that it "suits calm orchestral music, but is somewhat loose".
* **VCSL**: CC0 ([GitHub](https://github.com/sgossner/VCSL), [Versilian](https://versilian-studios.com/vcsl/)). **2 timpani sets, Concert Harp, Glockenspiel, Vibraphone, Marimba, Xylophone, Tubular Bells**, bass drum, snare and others. Mostly RR 1, 2 to 3 velocity layers. No orchestral string, brass or woodwind sections.
* **Sonatina Symphonic Orchestra**: CC Sampling Plus 1.0 ([GitHub](https://github.com/peastman/sso)). Includes Timpani, Concert Harp, mixed choir and pipe organ. Stereo, 16 bit, 44.1 kHz. Uses CC1 and CC21.
* The key points of the licence are the same as the VPO3 description in section 4 of the production notes (no restriction on the music made). There are conditions on redistributing the samples.
* **Timpani rolls**: which SFZ contains them is to be checked by opening the SFZ after downloading (I could not read this time).
* List: [Orchestra on sfzinstruments](https://sfzinstruments.github.io/orchestra/) (Sonatina 1.39 GB, VPO 618 MB, VSCO 2 CE 2.3 GB. The Garritan line is paid).

### 4.6 Muse Sounds (Muse Hub)

* **Licence**: official FAQ: "They are not compatible with DAWs, plugins or other playback technologies. You cannot load MuseSounds in other programs." ([What are MuseSounds?](https://support.musehub.com/en/articles/15070615-what-are-musesounds)). The Pro FAQ says commercial use is allowed, but I could not find the terms for the free edition ([Pro FAQ](https://support.musehub.com/en/articles/15070610-musesounds-pro-frequently-asked-questions)).
* The free Muse Strings and Muse Choir appear in a summary (search result) of Muse Hub's product page. The page itself returned 403 and could not be read, so the contents, size and macOS and Intel requirements are unverified.
* The Muse Hub on this Mac has only Muse Woodwinds, Muse Harp and Vienna Bass Trombones, and Muse Strings is an empty folder [Verified on this Mac]. The method of rendering through the MuseScore Studio command line has been used for woodwinds (production notes, section 13). For strings it takes the same effort as the BBC strings with even less control, so it is low priority.

### 4.7 Passed Over

* **VSL free bundle** ([official](https://www.vsl.co.at/products/free/bundle)): the contents are Big Bang Orchestra Free Basics, Space Organ, Angelic Choir, Fujara Flute, Violin Runs, Celestial Strings, Harp Glissandos, Small Percussion and others. It needs Vienna Assistant, a newsletter and iLok (Cloud needs a constant connection).
* **ProjectSAM The Free Orchestra** ([KVR](https://www.kvraudio.com/product/the-free-orchestra-by-projectsam), [bestservice](https://www.bestservice.com/en/the_free_orchestra.html)): Kontakt Player 6.2.1 or later, about 1 GB. Cinematic material.
* **NI Symphony Essentials Collection**: paid ($399) ([NI](https://www.native-instruments.com/products/symphony-essentials-collection)).
* **Kontakt Factory Selection 2 in NI Komplete Start**: it has Orchestral / Choir categories, but I could not read the contents of the instruments ([NI support](https://support.native-instruments.com/support/solutions/articles/69000880011-native-instruments-what-is-komplete-start-)).
* **UVI Workstation** (free player): the only free strings are VirHarmonic's Violin / Cello (2016, solo) ([Bedroom Producers Blog](https://bedroomproducersblog.com/2016/04/27/virharmonic-cello-freebie/)).
* **8Dio**: needs the full version of Kontakt (the Player is in demo mode for 15 minutes) ([FAQ](https://8dio.com/a/faqs)). I found no free strings, brass or woodwinds from Heavyocity or Soundiron.
* Alpine Project (free strings, brass and woodwinds, with the brass rated good), Sketching Chamber Orchestra (Big Cat, VSCO2 CE based, for the full Kontakt), Sonokinetic Vivace Legacy and Strezov's minimalist violin, which appear in NI's articles: **I have not read the pages themselves** ([NI list](https://www.native-instruments.com/blogs/blog/free-cinematic-sound-libraries), [NI's 5 picks](https://www.native-instruments.com/blogs/blog/5-free-orchestral-scoring-libraries-for-kontakt)).

---

## 5. Approach to Headless Rendering

1. **SFZ (VCSL, VSCO 2 CE, Sonatina)**: just add presets to the existing sfizz path in `render.py`. Deterministic, and no GUI is needed.
2. **Kontakt Player libraries (SSO Discover, Sonuscore)**: use the results of `research/kontakt_sso/`. Kontakt 8 runs under DawDreamer without a GUI, and with unencrypted instruments the rendering matched bit for bit on both runs.
   - After authorisation, the user loads the instrument **once in the GUI**, fixes the articulations and saves the state (`krun.sh ksso.py capture …`).
   - Whether the saved state can be reloaded without a GUI is the first thing to check.
   - Kontakt 8 raises SIGSEGV on exit, so leave with `os._exit(0)`. Do not put it in a ProcessPool; use one process per job (finding of crash_check).
3. **SINE (Berlin Free Orchestra)**: untested. After downloading, first try saving and restoring the state, and the network connection at launch. If that does not work, drop this library from the candidates.
4. **MuseScore CLI (Muse)**: the existing `muse.py`.

---

## 6. Next Steps

| Order | Task | Who |
|---|---|---|
| 1 | In Native Access, Add Serial / Add Product for SSO Discover (no additional download) | **User** |
| 2 | After authorisation, save the state with `ksso.py capture` and measure the rolls, the timbre change with CC1, the attack and the determinism (continuation of the kontakt_sso session) | One GUI session by the user plus scripts |
| 3 | If needed, allow the next downloads. **Nothing is fetched until permission is given** | **User** |
| 3a | Berlin Free Orchestra: SINE Player 1.4.5 (.pkg) and the instruments, about 3 GB. Needs an Orchestral Tools account | User (sign-in) |
| 3b | LUX Orchestral Strings Elements and The Orchestra Elements: about 4 GB or more. Need a Sonuscore account and Native Access | User (sign-in) |
| 3c | VCSL and VSCO 2 CE (SFZ, about 2.3 GB and about 5 GB). If the aim is the timpani rolls and harp, only the relevant VCSL instruments will do | Fetched by script if permitted |
| 4 | Play the same phrase, such as the first 3 bars, on each library and compare by ear with BBC SO Discover | Script plus the user's ears |

## 7. What Could Not Be Confirmed, and Cautions

* **Pages that could not be read**: Spitfire's SSO Discover product page (HTTP 429), musehub.com (403), the MuseScore forum (403), VI-Control (403), NI's Symphony Essentials and Komplete Start (429). The Orchestral Tools product pages for Berlin Free Orchestra and Helix were JavaScript only, with no content.
* **Unconfirmed facts**: the individual instrument names of Berlin Free Orchestra, and whether it has harp and choir. The timpani rolls in SSO Discover, VCSL and VSCO 2 CE. The contents and free terms of Muse Strings and Muse Choir. The wording on commercial use of SSO Discover. The LABS licence. Pianobook's orchestral libraries.
* **Discrepancies in numbers**: the size of BBC SO Discover is 0.24 GB (Spitfire's comparison table), about 0.36 GB (support article), about 200 MB (2022 article), and 229 MB on the actual machine (including 57 MB of piano). SSO Discover's articulations are 74 and 73.
* **Compatibility with macOS 26**: SSO Discover's official requirement for Intel goes only up to macOS 11 to 15. SINE says only 10.15 or later. That Kontakt 8 actually runs has been confirmed in `kontakt_sso`, but SINE is unconfirmed.
* **SSD corruption**: the ssd-plugins session has reported silent corruption of many files in `/Volumes/Logitec1TB-SSD/VST/`. When placing new large sample sets, I recommend checking them against the download source (by hash).
* The dates are those of the survey. The terms of free distribution may change.
