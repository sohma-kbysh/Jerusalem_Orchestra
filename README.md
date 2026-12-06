# Jerusalem — Parry orchestral version (programmatic production)

- **Jerusalem_master.wav**（24-bit / 44.1 kHz）／**Jerusalem_master.mp3**（320 kbps）：オーケストラ版マスター（2:22、−15.9 LUFS、LRA 11.8 LU、−1.6 dBTP）。
  2026-11-27 改訂版：弦 5 部と金管が Spitfire BBC SO Discover、木管・ティンパニが VPO3 のハイブリッド構成（試聴ファイル B と同一）
- **stems/**：楽器グループ別ステム 13 本＋合唱（オプション）
- **alt/**：声楽パートを無言合唱で加えた別バージョン
- **docs/production_notes.md**：制作方針、音源、プリセット、エフェクト設定、音響解析結果、改善の経緯
- **docs/settings_final.json**：全設定値
- **analysis/**：楽曲解析（score_analysis.md）と音響解析（JSON / PNG）
- **midi/**：楽譜 MIDI（実音）と演奏 MIDI
- **transcription/**：Parry 自筆オーケストレーションの総譜（IMSLP #153807）を全パート書き起こしたテキスト
- **scripts/run_all.sh**：全工程を再現（転記の検証 → MIDI → 較正 → sfizz レンダリング → ミックス → 解析 → 書き出し）

`_env.nosync` `_tools.nosync` `_render_cache.nosync` は iCloud で同期しない作業用フォルダ（venv、sfizz、中間レンダリング）です。

## 継続制作（2026-11-27〜、この SSD が作業コピー）

- 音源を `JERUSALEM_SOURCES=vpo|hybrid|bbc` で切り替えられるようにした（既定 `hybrid`：弦と金管が Spitfire BBC SO Discover、木管とティンパニが VPO3）。BBC SO は `scripts/bbc.py` が NKS の状態から GUI なしで読み込む。
- 聴き比べ用：`renders/listen/`（A = 最初の VPO3 マスター、B = hybrid（= 現在のマスター）、C = 全 BBC、D = 木管が Muse Woodwinds）。
  A2〜A7 は A を元にした改訂版。A3〜A6 の金管は BBC SO（`JERUSALEM_SOURCES=vpo_bbcbrass`）。
  A7 は、弦に BBC SO のレイヤーを重ね、金管を重くした版（`JERUSALEM_SOURCES=vpo_bbclayer`）。パートごとの音声は `renders/listen/A7_stems/`。
  A8 は、弦が BBC だけ（`mix.py --layer-only`）、オルガンが実在のパイプオルガン（`JERUSALEM_ORGAN=vcsl|burea`、`scripts/organ.py`）。
  A9 は、弦が A7 の重ね方、オルガンは VCSL に Bureå を控えめに足したもの（`JERUSALEM_ORGAN=vcslb`）、イントロはホルンが主体。
  A10 は、弦（Cb 以外）・木管・ティンパニを VSCO 2 CE（`scripts/build_vsco.py`）にし、BBC SO を弦と木管の下に重ねた版（`JERUSALEM_SOURCES=vsco_bbclayer`）。
  A11 は、A10 の「Countenance Divine」を木管 8 本で吹く版（`build_midi.WIND_DOUBLINGS`）。
  A12 は、本物の演奏 5 つ（`source/audio`、`scripts/reference.py` で比較）に合わせて、弦の立ち上がり、フルートの聞こえ方、小節ごとのテンポを詰めた版。
  A13 は、パートごとの立ち上がりのずれをそろえ（`scripts/onsets.py`、`mix.ENSEMBLE_ALIGN`）、拍ごとの抑揚を本物の演奏から写した版（`build_midi.REF_DYNAMICS`）。
  A14 は、フレーズの終わりの息継ぎ（`build_midi.BREATHS`）、楽譜で見直した弦のスラー、A11 の温かさに戻した弦の音色。
  A15 は、息継ぎは旋律だけで目立たなく、強弱は本物の演奏から写した連続した曲線（`analysis/ref_level_edit.json`）、テンポは本物に 80 % 寄せた版。
  A16 は、A15 に、楽器の位置ごとに合成したコンサートホールの響き（`scripts/hall.py`）を付けた版。パートごとの音声は `renders/listen/A16_stems/`。経緯は `docs/production_notes.md` 15〜28 節。
  A17a〜d は、SSO Discover（`scripts/sso.py`）を加えた音源の組み合わせの比較（`JERUSALEM_COMBO`、セクションの比率は A16 にそろえてある）。経緯は 29 節。
  A17b（弦・木管・金管とも SSO Discover の下に BBC SO を重ねる）を選び、`JERUSALEM_SOURCES=vsco_bbclayer` の既定にした（`JERUSALEM_COMBO=none` で A16 の音源）。
  A18 は、A17b の低音（オルガンのペダルの 1 オクターブ下、胴鳴り）と、盛り上がりでの高音の明るさを強めた版。経緯は 30 節。
  A19 は、A18 にシンバル・大太鼓・トライアングル・タムタム・チューブラーベル（VSCO 2 CE）、ハープ・ピッコロ（SSO）を加えた版（`scripts/colour.py`、`JERUSALEM_COLOUR=0` で A18）。経緯は 31 節。
  A20 は、シンバルに余韻を持たせ（重ねたサスペンデッドシンバルと l.v.）、「Countenance Divine」の旋律をホルン 3 番でも吹く版。A20b は、さらに A18 で足したバイオリンの高音を半分にした版（`JERUSALEM_STR_BRIGHT=0.5`）。経緯は 32 節。
  A21 は、弦をレガートにした版。次の音を早めに鳴らし始め、立ち上がりを隠したままつなぎ目でクロスフェードする（`JERUSALEM_LEGATO=0` で A20 の鳴らし方）。打楽器のホールの響きを強め、「Countenance Divine」のホルン 3 番は 1 オクターブ下で大きく、最後の「ソ ファ ミ」は控えめにした。A21g は、つなぎ目で音程も滑らせる版（`JERUSALEM_LEGATO_GLIDE=0.35`）。2026-11-29 に A21g を選び、既定にした（`JERUSALEM_LEGATO_GLIDE=0` で A21）。経緯は 33 節。
  A22 は、DTM でオーケストラを作る手法を調べたうえで、木管と金管のスラーにも同じレガートを使った版（`JERUSALEM_LEGATO_FAMS=strings` で A21g）。調べた手法の一覧と、試してやめたもの（CC21 のビブラート）は 34 節。
  A23a〜c は、バイオリン（と金管）で BBC SO を主に、SSO をその下にした比較用のミックス（`JERUSALEM_STEM_GAIN`）。経緯は 35 節。
  A24 は、A23c（BBC が主）を既定にし、サンプルの音の高さによる大きさの段差をならした版（`analysis/pitch_levels.json`）。「Countenance」の入りも直した。A24m は、実在のホール（MAIR、St Paul's Hall）の響きを付けた版（`JERUSALEM_HALL_IR=mair`）。経緯は 36 節。
  A25 は、「Countenance」の重ねを最初の「ミ」から入れ、その鳴り始めが前の強弱に引っ張られて大きくなっていたのを直した版（`build_midi.ENTRY_HOLD_AT`）。最後に伸ばす「レー」（Tp 1・Hn 1）も 2 dB 下げた。A25m はその実在のホール版。2026-12-06 に聴き比べて合成ホール（A25）を選んだ（既定のまま）。経緯は 37 節。
  A26 は、休みの後に入る音が、前の強弱に引っ張られずに自分の大きさで鳴り始めるようにした版（曲全体、`build_midi.smooth_level`、`JERUSALEM_ENTRY_SPLIT=0` で A25）。経緯は 38 節。
- 編曲した総譜：`score/Jerusalem_arranged.pdf`（MuseScore の `.mscz` と MusicXML も）。録音で実際に鳴っているもの（Parry の管弦楽に、旋律を受け持つトランペット・ホルン、木管の重ね、ピッコロ、チューバ、オルガン、ハープ、打楽器を加えたもの、実音表記）。`scripts/arranged_score.py` が書き出し、MuseScore Studio 4 のコマンドラインで清書する。経緯は制作ノート 40 節。
- 楽譜が流れる映像（スコア動画）：`scripts/score_video.py` が、総譜に音と同じテンポで動く縦線を重ね、A26 の音を付けた MP4 を `renders/video/` に作る。既定は上の編曲した総譜（`--score parry` で Parry の 1916 年の総譜のスキャン。300 dpi の画像が `source/score/pages_300dpi/` に必要）。経緯は制作ノート 39・40 節。
  YouTube の概要欄は `docs/youtube_description.txt`、サムネイル（1280×720、題名と作曲者だけ）は `scripts/thumbnail.py` が `renders/video/thumbnail_{a..e}.jpg` に作る（a：緑の丘の夜明け、b：暗い地に終曲のページ、c：クリーム色の表紙と終曲の一段、d：はためくイングランドの旗（セント・ジョージ・クロス）、e：a の丘にイングランドの旗）。
- `JERUSALEM_SOURCES=hybrid_muse`：木管を Muse Sounds（MuseScore Studio 4.7.7 で描画、`scripts/muse.py`）。詳細は制作ノート 13 節。
- 最初の全 VPO3 版をこの Mac で再現したミックス：`renders/Jerusalem_mix_vpo_repro.wav`。
- 詳細は `docs/production_notes.md` の 12 節。iCloud の `Cubase/Jerusalem_Orchestra` は最初の完成版のまま。

## このリポジトリに入っていないもの（再現に必要なもの）

容量やライセンスの都合で、音声・キャッシュ・音源ライブラリは入れていない（`.gitignore`）。再現には次を各自で用意する。

| もの | 置き場所 | 入手先・ライセンス |
|---|---|---|
| 楽譜（Parry, *Jerusalem*, 管弦楽総譜） | `source/score/` | IMSLP #153807（パブリックドメイン。PDF は入れず、書き起こし `transcription/` だけを入れている） |
| 参考の演奏（5 つ） | `source/audio/` | 市販・放送の録音（著作権あり）。入れていない。`scripts/reference.py` は数値だけを `analysis/` に出す |
| Virtual Playing Orchestra 3 | `libraries/VPO3/` | Paul Battersby（無料）。`scripts/build_presets.py` で `Custom-Jerusalem` を作る |
| GeneralUser GS（SFZ に変換） | `libraries/GeneralUser_GS/` | S. Christian Collins（無料） |
| Spitfire BBC Symphony Orchestra Discover | プラグインと SSD 上のサンプル | Spitfire Audio（無料登録）。`libraries/BBCSO_states/*.state` は `scripts/bbc.py` が作る |
| VSCO 2 Community Edition（SFZ 版 1.1.0） | `../VSCO-2-CE-1.1.0/`（`libraries/VSCO2CE` はリンク） | Versilian Studios（CC0）、github.com/sgossner/VSCO-2-CE。`scripts/build_vsco.py` で包みを作る |
| Spitfire Symphony Orchestra Discover（Kontakt 8 Player） | プラグインと `libraries/SSO_states/` | Spitfire Audio（無料登録、Native Access で認証）。state は Kontakt 自身が保存した暗号化ファイルで、認証に結びつくので入れていない（作り方は `research/kontakt_sso/REPORT.md`） |
| VCSL Pipe Organ | `libraries/VCSL_PipeOrgan/` | Versilian Studios, VCSL（CC0）の `Aerophones/Edge-blown Aerophones/Pipe Organ` |
| Bureå Church organ | `libraries/Burea_Church/pkg/` | Lars Palo, `BureaChurch.orgue`（CC BY-SA 2.5）を展開したもの |
| MAIR（実在のホールのインパルス応答、A24 の `JERUSALEM_HALL_IR=mair`） | `libraries/MAIR/pkg/` | H. Lee・C. Millns, Applied Psychoacoustics Lab, University of Huddersfield。Zenodo record 2639677 の `MAIR-Library-and-Renderer-v1.1.zip`（897 MB、CC BY 4.0）。St Paul's Hall, Huddersfield |
| sfizz_render、ffmpeg、Python 環境 | `_tools.nosync/`、`_env.nosync/` | `docs/production_notes.md` の「Environment」 |

作った音声（`renders/`、`Jerusalem_master.*`）は入れていない。Bureå のサンプルを使った音声を公開するときは「Bureå Church organ samples by Lars Palo (CC BY-SA 2.5)」とクレジットする。
MAIR の響きを使った音声を公開するときは「Hall impulse responses: MAIR library, H. Lee and C. Millns, Applied Psychoacoustics Lab, University of Huddersfield (CC BY 4.0)」とクレジットする。
