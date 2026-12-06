# Jerusalem (And did those feet in ancient time) — 制作ノート

C. H. H. Parry 作曲・**Parry 自身による管弦楽版（1918 年、Curwen 版総譜）**を、GUI の DAW を使わずに
Python + sfizz + Pedalboard + DawDreamer + FFmpeg で制作した記録です。数値はすべて実測値です
（`analysis/` の JSON と図、`docs/settings_final.json` に生データがあります）。

> **2026-11-27 改訂**：現在の `Jerusalem_master.*`・`stems/`・`alt/` は、弦 5 部と金管を **Spitfire BBC SO Discover**、
> 木管・ティンパニ・合唱を VPO3 で鳴らした「ハイブリッド」構成（`JERUSALEM_SOURCES=hybrid`）です。経緯と数値は 12 節。
> 1〜11 節は最初の全 VPO3 版の記録で、その版は `JERUSALEM_SOURCES=vpo` で再現できます
> （この Mac での再現ミックス：`renders/Jerusalem_mix_vpo_repro.wav`）。

---

## 1. 成果物

| ファイル | 内容 |
|---|---|
| `Jerusalem_master.wav` | マスター、24-bit PCM / 44.1 kHz、2:21.7、**オーケストラのみ** |
| `Jerusalem_master.mp3` | 同、MP3 320 kbps CBR（LAME）、ID3 タグ付き |
| `stems/01..13_*.wav` | 楽器グループ別ステム 13 本（24-bit。ドライ＋各自のリバーブ成分、マスターバス前、マスターと同じラウドネストリム）。全ステムの和とマスターの相関は 0.966、レベル差は 0.9 dB（差はマスターバスの EQ とコンプ） |
| `stems/14_Choir_optional.wav` | 声楽パート（斉唱）を無言合唱（"Ah"）で鳴らしたオプションのステム |
| `alt/Jerusalem_with_choir_master.wav/.mp3` | 声楽パートを合唱として加えた別バージョン |
| `midi/Jerusalem_score_concert.mid` | 総譜から起こした楽譜 MIDI（実音、GM 音色、テンポマップ付き） |
| `midi/Jerusalem_performance.mid` | 実際にレンダリングした演奏 MIDI（ヒューマナイズ、CC1 ダイナミクス入り） |
| `transcription/page_2..9.txt` | 総譜の全 41 小節・16 段を書き起こしたテキスト（書いてある通りの音高、強弱、アーティキュレーション） |
| `scripts/` | 再現可能な制作スクリプト一式（`run_all.sh` で全工程を実行） |
| `analysis/` | 楽曲解析（`score_analysis.md`）と音響解析（JSON / PNG） |
| `renders/Jerusalem_GM_baseline.wav/.mp3` | 比較用：同じ楽譜を単純に General MIDI 化したもの（FluidSynth + GeneralUser GS） |
| `docs/settings_final.json` | 音源、プリセット、演奏、エフェクトの全設定値 |

## 2. 入力：オーケストラ版 MIDI の作成

* ネット上に **Jerusalem のオーケストラ版 MIDI は公開されていなかった**ため（IMSLP、CPDL、mfiles などはピアノ版や合唱版のみ）、
  IMSLP にある **Parry 自身のオーケストラ版総譜**（#153807、パブリックドメイン、9 ページ）を 300 dpi で画像化し、全パートを書き起こした。
* 編成：Fl 2、Ob 2、Cl 2（A 管）、Fg 2、Hn 4（F 管）、Tp 2（F 管）、Tenor Tb 2、Bass Tb、Timp、声楽（斉唱）、弦 5 部。
* ページごとに 8 体のエージェントで並行して書き起こした。書式は `score_text.py` で定義し、各小節の拍数（3/4 で 3 拍）を検証済み。
* 品質確認
  * 書いてある音高で記録し、移調楽器は `build_midi.py` で実音に変換した：Cl in A −3、Hn in F −7、Tp in F +5、Cb −12（半音）。
  * 拍ごとの和声を自動判定したところ（`analysis/score_analysis.md`）、1 番（6〜19 小節）と 2 番（25〜38 小節）が同じ和声進行で対応した。
  * 長く伸ばした音どうしの半音衝突を検査し、検出された 3 箇所はすべて Parry 特有の Gmaj7（IV7）などで正当な和声だった。
  * **編集上の修正 1 件**：37 小節 Hn 1 の 3 つ目の 8 分音符は、印刷では C5（実音 F♮）だが C#5（実音 F#）とした。
    Cl 2 と Vn 2 の下行音階 A–G–F#–E をユニゾンで重ねている箇所で、♯ の刻み漏れと判断した（ファイル内に注記）。
  * ページをまたぐ同音のスラーはタイとして扱った（各ページを別々に書き起こしたため）。
* 全 41 小節（最終ページだけ 6 小節）、ニ長調、3/4 拍子、"Slow but with animation"。

## 3. 楽曲解析（要約、詳細は `analysis/score_analysis.md`）

| 区分 | 小節 | 内容 |
|---|---|---|
| 序奏（オーケストラ） | 1–3 | f → ff。Fl と Vn I が有名な導入旋律 A.–A–G–F# / B.–B–C#–E / E–D–C#–B–A–G を奏する |
| 1 番 "And did those feet" | 4–19 | mf → p →（cresc.）→ f。18 小節 poco rit. |
| 間奏（オーケストラ） | 20–21 | Tempo I、f〜ff |
| 2 番 "Bring me my bow" | 22–40 | mf → f → ff。35 小節 Allargando、38 小節 Ritenuto、39 小節 Tempo I、40 小節 Ritenuto |
| 終止 | 41 | ff、フェルマータ（D 長三和音） |

* 和声：I、IV、vi、ii、V が中心。IVmaj7（旋律の F# に低音 G）、Em と Am（v）の旋法的な色合い、D7（C♮）→ G など。
* 旋律（声楽パート）：音域 B3〜E5、133 音。順次進行（2 度）が 62 回と最多で、3 度が 31 回。
* 各パートの役割：Vn I が旋律の 77%、Ob が 65%、Cl が 61% を重ねている。どの楽器も重ねていない旋律は全体の **1.2%** だけ
  → **オーケストラだけで旋律が成立する**ため、マスターはオーケストラのみとし、合唱は別バージョンにした。
* 低音は Cb（最低音 E1）、Vc、Bass Tb、Fg 2。内声は Va、Hn、Cl 2、Vn II。Timp は D（主音）の保続とクライマックスのロール。

## 4. 音源の調査と選定

| 候補 | 判断 |
|---|---|
| Spitfire BBC SO Discover（無料、インストール済み） | プラグインはあるが**サンプル本体が未インストール**。再取得には Spitfire App の GUI ログインが必要で、楽器の読み込みもプラグイン GUI 経由になる → 自動化と再現性の点で不採用 |
| Spitfire LABS（インストール済み） | サンプル未導入。編成もオーケストラ全体をカバーしない |
| **Virtual Playing Orchestra 3**（Paul Battersby、無料、SFZ） | **採用**。セクションとソロの弦、木管、金管、Timp、合唱が揃う。SSO、VSCO2-CE、Univ. of Iowa、No Budget Orchestra、Mattias Westlund の音源から良いものを選んだ構成。CC1 によるダイナミクス、ベロシティで切り替わる sustain / accent / staccato がある。wav 3.2（603 MB）＋ SFZ スクリプト 3.3 |
| GeneralUser GS 2.0.3 | 比較用の GM 基準レンダリングにのみ使用 |

ライセンス：VPO3 は内包する各音源のライセンス（CC0、CC BY-SA、CC Sampling+、Iowa は無制限）に従う（`libraries/VPO3/.../Documentation/license.htm`）。

## 5. 制作環境

* Homebrew：ffmpeg 9.1、fluidsynth 2.6.3、cmake 4.5.1
* **sfizz**（f5c6e29、2025-03-17）をソースからビルドし、`sfizz_render` を使用。
  標準では **16-bit で書き出す**ため、小さな音量の多数のステムで量子化ノイズが累積する。
  そこで **32-bit float WAV で書き出すパッチ**を当てた（`_tools.nosync/sfizz_render_float32.patch`）。
* Python 3.13 venv：dawdreamer 0.9.0、pedalboard 0.9.26、mido 1.3.3、pretty_midi、numpy、scipy、soundfile、pyloudnorm 0.2.0、matplotlib
  （`scripts/requirements.lock.txt`）
* iCloud 内に置きつつ、同期させないフォルダは名前を `.nosync` で終えた：`_env.nosync`（venv）、`_tools.nosync`（sfizz）、
  `_render_cache.nosync`（中間ファイル、約 3 GB）。

## 6. 音色の割り当てとプリセット

| パート | プリセット（`Custom-Jerusalem/*.sfz`） | 元の VPO3 パッチ（主な音源） |
|---|---|---|
| Fl 1/2 | flute_solo (+_stacc) | flute-SOLO-PERF（VSCO2-CE） |
| Ob 1/2 | oboe_solo | oboe-SOLO-PERF（SSO） |
| Cl 1/2 | clarinet_solo | clarinet-SOLO-PERF（No Budget Orch.） |
| Fg 1/2 | bassoon_solo | bassoon-SOLO-PERF（SSO + Iowa） |
| Hn 1–4 | horn_solo | french-horn-SOLO-PERF（Iowa） |
| Tp 1/2 | trumpet_solo | trumpet-SOLO-PERF（Iowa） |
| Tb 1/2 | trombone_solo | trombone-SOLO-PERF（Iowa） |
| Bass Tb | basstrombone_solo | bass-trombone-SOLO-PERF（SSO） |
| Timp | timpani | timpani-hit-n-roll（NBO + Other）。トリルはロール層（+24 半音）で鳴らす |
| Vn I / Vn II | violin1_sec / violin2_sec | 1st/2nd-violin-SEC-PERF（SSO） |
| Va | viola_sec | viola-SEC-PERF（Mattias Westlund + VSCO2-CE） |
| Vc | cello_sec | cello-SEC-PERF（NBO + VSCO2-CE） |
| Cb | bass_sec | bass-SEC-PERF（SSO） |
| 声楽（alt 版のみ） | choir_mixed | choir-MIXED-PERF（SSO Chorus） |

木管と金管は 1 パート＝1 奏者としてソロのパッチを使い（実際の編成と同じ人数）、弦はセクションのパッチを使った。

**プリセットの改変（`build_presets.py`）**：VPO3 の PERF パッチには、CC1 が大きいほどサステイン層が 0.05〜0.20 秒遅れる設定（`delay_cc1`）がある。
これは強奏で音が拍から遅れる原因になるため 0 にした。ベロシティは発音の立ち上がりの速さと
アーティキュレーション（64 以上でスタッカート層がクロスフェードで加わる）だけを制御するようにし（`amp_veltrack` 25%）、
音量は CC1 で制御する。リリースは、最初は和声の濁りを避けるため 0.38〜0.8 秒に短縮したが、**sfizz のリリース時間は −78 dB（e^−9）まで減衰する時間**で、0.55 秒では −20 dB まで 0.14 秒しかかからない。そのため、試聴で「フレーズの終わりの音が打ち切られる」と指摘を受けた（10 節）。最終的には、−78 dB までの時間を弦 1.6 秒（Cb 2.0 秒）、木管 0.9 秒、金管 1.0 秒、合唱 1.3 秒とした。スタッカート層は 0.7〜1.2 秒で、木管と金管の減衰（decay）は 0.9 秒以上。Timp のロール層は 0.6 秒から 3 秒に延ばし、打撃音と同じく余韻を残すようにした。

**ラウドネスの較正（`calibrate.py`）**：同じ mf で各プリセットを 5 音ずつ鳴らし、モーメンタリーラウドネスを測った。
最初の試験では、VPO3 のソロ木管が弦セクションより 10 dB 前後大きく、Fg が全エネルギーの 31%、Cl が 23%、弦全体で 17% だった。
そこで、Vn I セクションを基準にした目標比（弦 0〜−2.5 dB、木管 1 人 −6〜−7 dB、金管 1 人 −3.5 dB）に合わせて補正量を決めた。
例：Fg −11.9 dB、Ob −8.1 dB、Fl −7.3 dB、Cl −6.7 dB、Tp −3.8 dB、Hn −2.4 dB。

## 7. 演奏表現（`build_midi.py`）

* **テンポ**：楽譜の表記（poco rit.、Tempo I、Allargando、Ritenuto、フェルマータ）を BPM の基準点にし、その間を線形につないだ。
  基本は ♩≒57。各フレーズの終わりで −2 程度の息継ぎを入れ、Allargando で 47、最後のフェルマータは約 2.3 倍に伸ばす。
* **ダイナミクス**：楽譜の pp〜ff、cresc./dim.、ヘアピンから、各パートの音量カーブ（dB）を作る
  （pp −17.5、p −13.5、mf −7、f −3.5、ff 0）。これを各プリセットの gain_cc1 の傾きに合わせて CC1 に変換する。
  金管は CC1 で弱音サンプルと強音サンプルがクロスフェードするため、強弱で音色も変わる。
  スラーの中では最高音に向けて最大 +1.2 dB 膨らませ、スラーの最後の音は最大 −1.8 dB 収める。0.21 Hz のごく小さな揺らぎも加える。
* **アーティキュレーション**
  * スラー：音の長さを弦は +70 ms、管は +45 ms 重ね、つながる音は立ち上がりを遅くする（ベロシティで制御）。
  * アクセント：ベロシティ 92 以上（スタッカート層で鋭い頭）。
  * テヌート：音価いっぱいの長さ。
  * スタッカート：専用の `*_stacc` プリセットで鳴らす。長さは 0.2〜0.45 秒で、サンプル自体の減衰に任せる。
  * スラーの終わりやスラーなしで次の音が直後に続く場合：弦は 35 ms（弓の返し）、管は 60 ms（タンギング）だけ短くする。休符の前の音は音価いっぱい（+60 ms）。各パートの最後の音は、カットオフの 0.25 秒後まで伸ばし、最後の 0.6 秒で −5 dB 収める（弓を離す自然な減衰）。
  * divisi の和音：鳴っている音の数に応じて CC1 を下げる（−6·log10(n) dB）。
* **ヒューマナイズ**（乱数シード 1916 で再現可能）
  * タイミングのずれ（標準偏差）：弦 7 ms、木管 8 ms、金管 8 ms。セクションごとの平均的なずれ：木管 +4 ms、金管 +8 ms。
  * ベロシティのずれ：標準偏差 3。
  * 和音の各音は 0〜8 ms ずらして発音する。
  * 2 番奏者は +9 ms 遅らせ、±4 cent のピッチベンドを加える（同じサンプルが重なることによる位相干渉を防ぐ）。
  * sfizz の pitch_random（弦 7 cent）も併用。

## 8. ミキシングとマスタリング（`mix.py`、全設定は `docs/settings_final.json`）

1. **配置**：サンプルのステレオ像を mid（等パワーでパン）と side（量を調整）に分けて組み直した。サンプルは Iowa の完全モノラルから、
   SSO のバイオリンの相関 −0.14 の不自然な広がりまでばらばらだったため。
   配置：Vn I −0.56、Vn II −0.26、Va +0.20、Vc +0.36、Cb +0.40、Hn −0.40〜−0.20、Tp +0.12〜0.20、Tb +0.24〜0.36、木管は中央付近。
2. **ステムごとの処理**：Butterworth HPF / LPF（scipy）→ Pedalboard の EQ（ピーク、シェルフ）→ Compressor（弦 1.6〜1.8:1、金管 1.5:1）。
   さらに**エキサイター**（2〜3 kHz より上を tanh で歪ませた倍音を、元の帯域の 1.6 倍より上だけ並列に加える）で、
   サンプルに欠けている高域を、ノイズを持ち上げずに補った。トロンボーンは高域が最も強いため例外とし、4.5 kHz で −4 dB のシェルフと 10 kHz の LPF をかけた。
3. **空間**：**Zita-Rev1**（Faust 版、**DawDreamer** 上で実行）を奥行き 3 ゾーン（前・中・後）に分けて使用。
   プリディレイは 26、18、12 ms、残響時間 T60 は中域 2.5〜2.6 s・低域 3.1〜3.2 s、高域の減衰開始は 7〜8 kHz。
   これに初期反射用のルーム（T60 0.55 s）を加え、リバーブの戻りには 180 Hz の HPF と 12 kHz の LPF をかけた。
   ウェット/ドライ比：弦 −6.7〜−8.0 dB、木管 −6.0〜−6.9 dB、金管 −4.8〜−5.6 dB、低音域 −10〜−14 dB。
4. **オートメーション**：CC1 によるダイナミクス（全パート）、テンポのゆらぎ、最後の和音でホールへの送りを +5 dB 膨らませる（終止の余韻）。
   alt 版では合唱のレベルを 1 番 −1.5 dB、2 番 0 dB にする。
5. **マスターバス**：**部分的な自動マッチ EQ**（目標カーブとの差の 75% を補正。リニアフェイズ FIR で、補正量は −6〜+4 dB（低域）/ +9 dB（高域）に制限）
   → 400 Hz −1.5 dB → グルーコンプ（−18 dB、1.5:1、30/300 ms）→ −16 LUFS に正規化
   → **自作の先読みトゥルーピークリミッター**（4 倍オーバーサンプリング、120 ms の先読みとリリース窓、上限 −1.3 dBTP）。
   Pedalboard の Limiter（JUCE）は、内部の −10 dB・4:1 の前段コンプとメイクアップゲインで音圧を約 4 dB 上げ、ダイナミクスを潰してしまったため採用しなかった。

## 9. 音響解析の結果

### 最終マスター（`Jerusalem_master.wav`）

| 指標 | 値 | 目安 |
|---|---|---|
| 統合ラウドネス | **−16.0 LUFS** | ストリーミング（−14）より控えめにし、オーケストラの強弱を残す |
| トゥルーピーク | **−1.6 dBTP**（MP3 でも −1.6） | ≤ −1 dBTP |
| クリッピング | 0 サンプル | 0 |
| LRA | **12.7 LU** | 管弦楽の商用盤の一般的な範囲（10〜15） |
| PLR / クレストファクター | 14.4 dB / 17.5 dB | 潰れていない |
| ショートターム（3 秒）の範囲 | −24.8（下位 10%）〜 −12.1（上位 5%）、最大 −11.0 LUFS | p〜ff |
| リミッターのゲインリダクション | 0 dB（最終版） | 透明 |
| L/R バランス / 相関 / Side/Mid | −1.2 dB（右がわずかに大）/ 0.71 / −7.6 dB | 自然なステレオ像。モノラルでも成立 |
| 静かな部分の 8 kHz 以上のノイズフロア | −69〜−80 dB | 高域ブーストでもヒスが目立たない |

### 1/3 オクターブ帯域のスペクトル（1 kHz を 0 dB とする）

| | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k | 12.5k | 16k |
|---|---|---|---|---|---|---|---|---|---|---|
| 目標カーブ | −1.5 | +1.5 | +2.5 | +1.5 | 0 | −3.5 | −8.0 | −13.0 | −18.5 | −23.0 |
| **最終マスター** | −5.8 | +2.7 | +3.6 | +1.7 | 0 | −1.3 | −7.7 | −15.2 | −23.2 | −29.8 |
| GM 基準 | −18.0 | −7.3 | −3.1 | −0.4 | 0 | −5.8 | −11.5 | −17.6 | −30.9 | −41.2 |

GM 基準と比べ、低域（63〜250 Hz）は +6〜12 dB、高域（12.5〜16 kHz）は +8〜11 dB 伸びた。
ステレオの相関は 0.96 から 0.73 になり、包まれるような広がりが出た。
帯域ごとに最も大きいステムは、2〜4 kHz と 8〜10 kHz が Vn I（旋律）、5 kHz が Tb（ff の金管）、250〜630 Hz は Hn と Cl が拮抗。

### 改善の経緯

| 試験 | 小節 | 主な問題（測定値） | 対策 |
|---|---|---|---|
| trial1 | 6–10, 31–35 | 極端に暗い（2〜4 kHz 1.8%、6 kHz 以上 0.02%）、Fg 31% と Cl 23% が支配的、弦は計 17% | プリセットのラウドネス較正、ステム EQ |
| trial2 | 同上 | 弦は計 43% に改善。Hn 25%、4 kHz −13.6 dB、63 Hz −16 dB | Hn −3 dB、エキサイター、マッチ EQ 導入 |
| trial3 | 同上 | 4 kHz −10.1、8 kHz −18.6 に改善、12.5 kHz 以上は 8〜10 dB 不足 | マッチ EQ を強化（0.75）、エキサイターの量を増やす |
| trial4 | 全 41 小節 | L/R −1.9 dB、クリックの疑い 7 箇所（調べた結果、Tb の金管らしい波形による誤検出） | 定位の見直し |
| trial5 | 全曲 | **ウェット/ドライが −13〜−22 dB でほぼ無響**、右側が重い（Vc、Cb、Tb の低域エネルギー） | センドを約 2.8 倍、低音楽器を中央寄りに |
| trial6 | 全曲 | ウェット/ドライ −6〜−11 dB、L/R −1.0 dB。LRA 13.4（1 番が −29 LUFS まで沈む） | 強弱と dB の対応を狭める、400 Hz を整理 |
| final | 全曲 | Tb が 4〜10 kHz で 5〜6 dB 突出、Hn が 250〜630 Hz を占有 | Tb の高域を抑えてエキサイターを外す、Hn の 300 Hz を −2 dB |
| v2（試聴後の指摘） | 全曲 | 「弦が最後の音を打ち切りすぎ」→ `check_release.py` で全セクションを測定。音が切れてから 0.1 / 0.4 秒後のレベルは、木管 −19.5 / −80 dB、金管 −16 / −68 dB、弦 −11 dB。最後の和音も 1 秒で −31.5 dB 落ちていた | リリースを自然な長さに（6 節）、音の長さの規則を修正（7 節）、最後の音を自然に収める、ホールの T60 を +0.2 s、終止でホールへの送り +5 dB |
| v2 の結果 | 全曲 | +0.1 / +0.4 秒後のレベル：木管 −7.4 / −22.5 dB、金管 −6.4 / −17.8 dB、弦 −3.1 / −7.4 dB。最後の和音は余韻が約 23 dB/s（T60 ≈ 2.6 s）で自然に減衰 | — |

## 10. 制約と今後の改善案

* VPO3 の弦（SSO）は本物のレガートサンプルを持たないため、音の重ね合わせと立ち上がりの制御でレガートを再現した。
  BBC SO Discover のサンプルを Spitfire App から再取得すれば、DawDreamer で VST3 として読み込む構成に差し替えられる（ただし最初に GUI での楽器選択が 1 回必要）。
* 声楽パートは歌詞のない合唱になる（alt 版）。歌詞付きの合唱には歌声合成（例：Synthesizer V、インストール済み）が必要。
* 私（制作者）は音を耳で聴けないため、判断は測定（ラウドネス、スペクトル、帯域の支配、ウェット/ドライ、L/R、クリック検出）に基づく。
  最終的な好み（リバーブ量、合唱の有無、テンポ感）は、試聴の上で `mix.py` と `build_midi.py` の数値を変えて調整できる。

## 11. 再現方法

```bash
cd "~/Library/Mobile Documents/com~apple~CloudDocs/Cubase/Jerusalem_Orchestra"
./scripts/run_all.sh final
```
転記の検証 → プリセットの生成 → MIDI の生成 → 楽曲解析 → 較正 → レンダリング → ミックス（本編と合唱版）→ GM 基準 → 音響解析 → 書き出し、の順に全工程を実行する（約 2 分 20 秒）。

---

## 12. 継続制作：BBC SO Discover の導入（2026-11-27、iMac / Logitec SSD）

### 12.1 作業場所と環境

* 作業コピーは **`/Volumes/Logitec1TB-SSD/Music/Jerusalem_Orchestra`**（APFS、BBC SO のサンプルと同じ SSD）。
  iCloud 側（`Cubase/Jerusalem_Orchestra`）は最初の完成版として残す。`.nosync` のフォルダは iCloud で同期されないため、
  venv と sfizz はこの Mac で作り直した。
* sfizz f5c6e29 を Xcode 26.5 の clang でビルド。新しい clang の `-Wmissing-template-arg-list-after-template-kw` エラーを
  警告に下げ、32-bit float WAV パッチは作り直した（`_tools.nosync/sfizz_render_float32.patch`）。
* Homebrew はこの macOS（26, Intel）では Command Line Tools が必要で使えなかったため、ffmpeg は PyPI の
  `imageio-ffmpeg`（ffmpeg 9.0.2、libmp3lame と ebur128 を含む）を `_tools.nosync/bin/ffmpeg` にリンクした。
  fluidsynth は無いので GM 基準（`renders/Jerusalem_GM_baseline.wav`）は既存のものを使う。
* **再現確認**：VPO3 のみの構成（`JERUSALEM_SOURCES=vpo`）で全工程を再実行すると、演奏 MIDI と全ジョブ MIDI は元と
  バイト単位で一致した。マスターは −16.00 LUFS で一致し、相関は 0.998、残差は −24 dB。この Mac の中では描画は毎回
  完全に同じになる。元との差は CPU とコンパイラの違いによる数値誤差。

### 12.2 BBC SO Discover を GUI なしで鳴らす（`scripts/bbc.py`）

ライブラリに付属する NKS ファイル（`NKS/BBCSO_Discover_*.nksf`）の PCHK チャンクには、プラグインの状態
（JUCE の "VC2!" と Spitfire の XML）がそのまま入っている。これを

1. XML の `a_active` を書き換えて、使う奏法（Long または Short）だけを有効にし、
2. JUCE の VST3 ホストが保存する形式（`VstW` → `CcnK/FBCh` の fxBank → `<VST3PluginState><IComponent>`、JUCE 独自の base64）に包み、
3. DawDreamer の `load_state` で VST3 に読み込む。

この方法で、Spitfire App も GUI も使わずに、毎回同じ状態で描画できる（同じ入力なら出力はビット単位で一致）。
状態ファイルは `libraries/BBCSO_states/*.state` に置く（`python bbc.py states` で再生成できる）。

### 12.3 BBC SO Discover の挙動（実測）

| 項目 | 結果 | 対応 |
|---|---|---|
| CC1（Dynamics） | 音量だけが変わる。スペクトル重心は CC1 = 5〜127 で同一。幅は約 13.5 dB の S 字カーブ | CC1 は 127 に固定 |
| CC11（Expression） | 正確に 20·log10(値/127) dB | **ダイナミクスは CC11**。ff = 80（+4 dB の余裕） |
| ベロシティ | ロング奏法には効かない（立ち上がりも同じ）。ショート奏法では音量だけ（20→127 で約 23 dB） | ショートは 100 で固定（アクセントは 112）、音量は CC11 |
| ピッチベンド | 無視される | 2 番奏者のずらし（±4 cent）は「Global Tune」（パラメータ 11、±36 半音）で行う。実測 +4 cent → 394.25 Hz（393.31 Hz から） |
| Tightness | ホストからは変更できない（プラグイン設定でホストのオートメーションが無効） | 描画後に音声を前にずらす（下記） |
| 立ち上がり（ロング） | −10 dB まで：Vn I 219 ms、Vn II 182、Va 198、Vc 321、Cb 58、Hn 75、Tp 39、Tb 51 ms など | −10 dB の時点ぶん音声を前にずらす（上限 150 ms、`timing.json`） |
| 音の抜け | 全 1,276 ノートで抜けなし | — |

* Discover のパッチはセクション（弦 5 部、木管 a3、Horns a4、Trumpets a3、Tenor Tb a3、Bass Tb a2）。
  同じパッチを使う 2 本の旋律がユニゾンになると、同じサンプルが 2 回鳴る（くし形フィルタ）。そこで
  **ユニゾンの音は後の声部から外し、先の声部を 10·log10(人数) dB（2 人なら +3 dB）持ち上げる**（`sources.merge_unisons`）。
  ハイブリッド構成では 107 音をまとめた（Hn 97、Tp 4、Tb 5、Vc 1）。

### 12.4 音源の選択（`scripts/sources.py`）

`JERUSALEM_SOURCES` で切り替える。

| 名前 | BBC SO Discover | VPO3 |
|---|---|---|
| `vpo` | なし | 全パート（最初の完成版） |
| `hybrid`（既定） | 弦 5 部、Hn、Tp、Tb、Bass Tb | Fl、Ob、Cl、Fg（ソロ＝実際の人数）、Timp（ロール層）、合唱 |
| `bbc` | 上記＋木管 4 種（a3） | Timp、合唱 |

較正（`calibrate.py`）は、BBC のプリセットも同じ方法（mf で 5 音、モーメンタリーラウドネス）で測り、
対応する VPO3 プリセットと同じ目標値（Vn I セクション基準）に合わせる。BBC の主な補正量：Hn −9.3、Tb −7.2、Tp −3.9、
Bass Tb −3.1、Cb −4.0、Vc −1.6、Vn I +1.6、Vn II +2.4、Va +7.8 dB。

### 12.5 ミックスの変更（`mix.py`）

BBC のサンプルには Maida Vale のホールの響きと座席の定位が入っており、VPO3 のように暗くもない。そこで BBC のステムには
VPO3 用の処理（モノラル化と再配置、高域の EQ、エキサイター）を当てず、リバーブの送りを減らした（ER ×0.35、ホール ×0.5）。

| 試験 | 主な結果（数値は実測） | 対策 |
|---|---|---|
| hybrid_t1 | サンプルの広がりをそのまま残したため、L/R 相関 0.26、Side/Mid −2.3 dB（VPO 版 0.71 / −7.6）。各セクション単体の相関は 0.1〜0.5（Vc は −0.18）。Vn I の重心 778 Hz（VPO 版 1,562 Hz）、6.3〜16 kHz が目標より 4〜10 dB 低い。50 Hz は目標どおり（VPO 版は −18 dB 不足） | 中央成分を VPO 版と同じ座席にパンし、サンプルの side を 0.35〜0.55 だけ残す。弦に 3 kHz と 7 kHz シェルフの EQ |
| hybrid_t2 | 相関 0.55、Side/Mid −5.3 dB。低弦と金管が VPO 版より 2〜3 LU 小さい | 高域シェルフを上げる、Vc / Cb / 金管を +1〜1.5 dB |
| hybrid_t3 | −15.9 LUFS、LRA 11.8 LU、−1.6 dBTP、相関 0.53。ステムの比率 Vc −9.8 / Cb −9.6 / Hn −9.5 / Tp −6.5 / Tb −6.7 LU（VPO 版 −8.9 / −8.7 / −8.0 / −4.6 / −5.3）。8 kHz は VPO 版より約 3 dB 暗い | 試聴して判断（明るさ、金管の量） |
| bbc_t1（全 BBC、初回） | −16.0 LUFS、LRA 11.9 LU、−1.3 dBTP、相関 0.49。木管がハイブリッド版より 2〜4 LU 小さい（Ob −12.1 / −8.5、Cl −12.4 / −8.8、Fg −13.6 / −11.4 LU）。ユニゾンを 256 音まとめた（Fl 44、Ob 71、Cl 25、Fg 9、Hn 97 など）。8 kHz は hybrid_t3 よりさらに 1.3 dB 暗い | 未調整。採用するなら木管の量と EQ を詰める |

* 最後の和音の残響は VPO 版とほぼ同じ（推定 T60 2.4 s、VPO 版 2.1 s）。送りを減らした分はサンプル内の響きで補われている。
* **制約**：Discover の金管は強弱でサンプルが切り替わらない（音量だけ）。VPO3 の金管のように ff で音色が明るくはならない。

### 12.6 聴き比べと実行方法

`renders/listen/`（すべて −16 LUFS 前後にそろえてある）

* `A_VPO3_original_master.mp3`：最初の完成版（全 VPO3）
* `B_hybrid_BBCstrings_brass_t3.mp3`：弦と金管が BBC SO、木管とティンパニが VPO3
* `C_allBBC_winds_a3_t1.mp3`：木管も BBC SO（a3）

```bash
cd /Volumes/Logitec1TB-SSD/Music/Jerusalem_Orchestra
JERUSALEM_SOURCES=hybrid ./scripts/run_all.sh final     # vpo | hybrid | bbc
```
BBC SO を使う構成では、Logitec SSD（サンプル）と `/Library/Audio/Plug-Ins/VST3/BBC Symphony Orchestra.vst3` が必要。
`run_all.sh` は `export.py` で `Jerusalem_master.*` と `stems/` を上書きするため、採用する構成が決まってから実行する。

## 13. Muse Sounds の導入（2026-11-27、`JERUSALEM_SOURCES=hybrid_muse`）

### 13.1 使える音源と鳴らし方

* この Mac の Muse Sounds は **Muse Woodwinds**（Flute 1 / Flute 2 / Oboe / Clarinet in B♭ / Bassoon など 17 種、4.4 GB）、Muse Harp、
  VSL Bass Trombones a9 のみ（Muse Hub の索引 `~/Library/Application Support/Muse Hub/Downloads/Instruments/.instruments`）。
  Muse Strings などを含む無料バンドル「MuseSounds Core」は、auth.musehub.com が汎用の Azure 証明書を返す
  （ERR_CERT_COMMON_NAME_INVALID）ためサインインできず、未導入。
* 音源ファイルは独自形式（.spx と "StaffPad Sample File" .sts）で、MuseScore の MuseSampler からしか鳴らせない。
  そこで **MuseScore Studio 4.7.7 のコマンドライン**（`mscore -o out.wav in.mscz`）で描画する。4.6.5 では MuseSampler の初期化に失敗した。
* `scripts/muse.py`：書き起こしから 1 パート 1 ファイルの MusicXML を作る（実音、3/4、ニ長調、音符・休符・タイ、スラー、
  スタッカート／テヌート／アクセント、強弱、ヘアピン、テンポマップを 8 分音符ごとの隠しテンポ記号で）。
  フェルマータは書かない（テンポマップが 41 小節を引き延ばしているため）。
  MusicXML → .mscz に変換し、中の `audiosettings.json` に Muse の音色（museUID：Flute 1 = 118、Flute 2 = 119、Oboe = 124、
  Clarinet in B♭ = 127、Bassoon = 133）とリバーブ送り 0 を書き込んでから WAV（32-bit float）に書き出す。
  同じ譜例を Oboe / Flute 1 / Flute 2 で描き分けて、音色が切り替わることを確認した（スペクトル重心 1053 / 756 / 589 Hz）。
* Muse は記譜を見て自分で演奏する（強弱、スラー、アーティキュレーション）。こちらの CC カーブやヒューマナイズは使われない。

### 13.2 タイミングとユニゾン

* テンポマップの再現：ob.1 で、曲の前半・中盤・後半の発音のずれが +30 / +40 / +40 ms と一定（テンポの累積誤差なし）。
* 発音の遅れ（単音、持続音量の −10 dB まで）：Fl 1 +77、Fl 2 +59、Ob +43、Fg +53 ms、Cl −18 ms
  → 楽器ごとにこの量だけ音声を動かす（`libraries/muse_timing.json`、`python muse.py timing` で再測定）。
  パートごとの相互相関での合わせ込みも試したが、柔らかい立ち上がりに引きずられて 0〜120 ms ばらついたため採用せず、確認用に残した。
* Muse には Ob / Cl / Fg が 1 種類ずつしかないため、2 番奏者のユニゾン（Ob 71 音、Cl 25 音、Fg 9 音）は 1 番にまとめて +3 dB
  （後処理のゲインカーブ）。フルートは Flute 1 / Flute 2 で別の音色。
* Muse の木管はドライ（音を止めてから 0.1 s で −24 dB、0.3 s で −50 dB 前後）で、左右の相関は 0.29。
  ミックスは VPO の木管と同じ配置とリバーブ送り。VPO 用の高域 EQ とエキサイターは外した。

### 13.3 バランス

| 試験 | 結果 | 対策 |
|---|---|---|
| muse_t1 | 較正に Muse のプリセットが入っていなかった（補正 0 dB）。位置合わせはパートごとの相互相関 | 較正に追加、位置合わせを楽器ごとの一定値に |
| muse_t2 | mf の単音で較正すると、曲中では B（ハイブリッド版マスター）と比べて Fg +5.1、Cl −4.2、Ob −2.6、Fl −2.4 LU。Muse は記譜の強弱を独自の幅で演奏するため | ステムごとに B の比率に戻す（`mix.MUSE_STEM_GAIN`：Fl +2.4、Ob +2.6、Cl +4.2、Fg −5.1 dB） |
| muse_t3 | −16.0 LUFS、LRA 12.5 LU（B は 11.8）、−1.6 dBTP、相関 0.52。木管の比率は B と 0.3〜0.7 LU 以内（Fl −7.4 / Ob −9.2 / Cl −9.5 / Fg −12.1 LU）。2〜8 kHz は B より 0.6〜1.3 dB 暗い | 試聴で判断（`renders/listen/D_hybrid_MuseWoodwinds_t3.mp3`） |

### 13.4 試聴後の修正（muse_t5 = D2）

試聴の指摘：「木管のリズムが全然合っていない」「弦の入りが小さく、途中で大きくなっていく違和感」。

* **木管のずれ（原因と修正）**：MusicXML のテンポ記号のうち音符の途中に置いたもの（`<offset>` 付き）を MuseScore が読み飛ばし、
  246 個中 127 個しか取り込まれていなかった。リタルダンドなどの減速が抜けたため、Muse の木管は曲が進むほど早くなった。
  VPO 版の同じパートと比べて、音高帯ごとの立ち上がりの相互相関（3 s 窓）で測ると、Cl 1 は −70 → −360 ms、Fl 1 は −130 → −510 ms。
  45 s 窓での最初の確認では、この累積を見落としていた。
  → 音符を 8 分音符の格子と記号の位置でタイ分割し、全テンポ記号を音符の頭に置いた（246/246 取り込み）。
  累積は消え、ずれは全曲で一定になった（Ob 1 −30〜−90 ms、Cl 1 −20〜−120 ms）。
* **弦の膨らみ（原因と修正）**：Discover のロング奏法は立ち上がりが遅い（−6 dB まで Vn I 408 ms、Vc 510 ms）。
  Tightness はパラメータ、奏法ごとの設定、CC18 のどれでも効果がなかった。
  → 各パッチの立ち上がりカーブを実測し（`bbc.py attack`、`libraries/BBCSO_states/attack.json`）、描画後に音の頭ごとに逆カーブ
  （最大 +8 dB、−1 dB に達したら終了）をかけて平らにした。前にずらす量は補正後の −10 dB 時点に変えた（Vn I 150 → 65 ms、Vc 110 ms など）。
  Violins I の新しい入り 50 か所で、+50/+100/+200/+300 ms の音量は持続部分に対して +0.1 / −1.7 / +0.2 / −0.6 dB になった
  （補正前は −10 dB 前後から膨らんでいた）。
* **合わせ直したタイミング**：Muse Ob 1 は BBC Vn I（旋律の重複）に対して +10 ms（中央の半分 0〜+30 ms）。Muse Fl 1 / Cl 1 / Fg 1 は
  BBC Va に対して −40 / +10 / −20 ms。参考までに、B の VPO Ob 1 は Vn I に対して +70 ms 遅れていた。
* **バランス**：弦が持続部分の音量まで届くようになり、動く部分で大きくなった（muse_t4：Va +2.9、Vc +2.8、Vn II +2.1、Vn I +1.4 LU）。
  `mix.BBC_ATTACK_TRIM` で元の比率に戻した。muse_t5 の全ステムは muse_t3 / B と 0.3 LU 以内。
  −15.9 LUFS、LRA 10.8 LU、−2.1 dBTP、相関 0.52。

（環境の追記）Command Line Tools を入れた後、Homebrew で ffmpeg 9.1 と fluidsynth 2.6.3 を入れた（最初の制作と同じ版）。
`run_all.sh` はこれらを使い、無いときだけ imageio-ffmpeg 版（`_tools.nosync/fallback/ffmpeg`）を使う。GM 基準のレンダリングも再び実行できる。

## 14. A に戻して「Countenance Divine」を調整（A2、2026-11-27）

試聴の結論：D2（BBC 弦の立ち上がり補正 + Muse 木管）は「頑張って制御したのは伝わるが、演奏としては厳しい」。
**演奏としては A（全 VPO3）が一番自然** → A（`JERUSALEM_SOURCES=vpo`）を土台に戻す。
もう一つの指摘：「And did the Countenance Divine で静かになりすぎ」。

* **原因**：1 番 5〜6 行目（12 小節 3 拍目後半〜16 小節）で、Parry は旋律を歌に任せ、重ねる楽器を **p のクラリネット 1 本**にしている。
  ほかの行では旋律を重ねている Vn I（100%）と Ob（94%）が抜け、Fl・金管・Timp も休み。歌のない本編では、旋律がほぼ消える。
  A の短時間ラウドネスは 11〜14 小節が −26.6〜−27.2 LUFS で曲中の最小。1 番のほかの行より 3〜5 dB 低い。
* **調整**（`build_midi.LEVEL_EDITS`、記譜の強弱カーブに加える。`JERUSALEM_LEVEL_EDITS=0` で A と同一の演奏 MIDI に戻ることを確認済み）：
  * 節全体 +3.5 dB（12 小節 3 拍目後半から。14 小節頭からのクレッシェンドに溶け込むよう、15 小節 3 拍目までになだらかに 0 dB へ）
  * クラリネット 1（旋律）をさらに +4.5 dB（16 小節頭まで）
* **結果**（A → A2）：12〜14 小節の落ち込みは、8〜10・16 小節に対して −4.6 → −2.5 dB。13〜14 小節は −27.2 / −26.1 → −24.2 / −24.1 LUFS。
  この節でのクラリネットのステムは全体に対して −5.2 → −3.6 LU。−16.0 LUFS、LRA 12.2 LU、−1.4 dBTP、相関 0.71（A と同等）。
  1 回目（+1.5 dB / +4.5 dB）では落ち込みが −3.5 dB までしか浅くならなかった。
* 試聴：`renders/listen/A2_VPO3_Countenance_lifted.mp3`。
* 参考（未測定）：実際の演奏の演奏時間は 2:24〜3:09（Parry 版の MusicaNova Orchestra は 2:58、Elgar 版の BBC Proms は 2:24）。この版は 2:21 で速い部類。

## 15. 金管を BBC SO に（A3、`JERUSALEM_SOURCES=vpo_bbcbrass`）

試聴：A2 は「音楽としては完璧だが音源が安っぽい」「金管が全体的に弱い」。要望「金管は BBC のものを使ってほしい」。
→ A2 の演奏（VPO3 用の強弱・タイミング、`LEVEL_EDITS` 込み）はそのまま、Hn ×4 / Tp ×2 / Tb ×2 / B.Tb を BBC SO Discover に。
BBC の処理は 12〜13 節と同じ（NKS から作った状態ファイル、CC11 の強弱、ユニゾンをまとめる、立ち上がり補正、Global Tune）。

| 試験 | 金管のステム（LU、ミックス全体に対して：Hn / Tp / Tb） | ff 区間（36〜41 小節）の金管 | 対策 |
|---|---|---|---|
| A2（VPO） | −7.9 / −4.4 / −5.1 | −4.2 LU、2 kHz 以上（200 Hz〜1 kHz に対して）−8.9 dB | — |
| a3t1 | −9.6 / −6.5 / −6.6（A より弱い） | — | A の音量へ戻す（`mix.SOURCE_STEM_GAIN`） |
| a3t2 | −6.6 / −3.0 / −4.4 | −3.6 LU、−17 dB（暗い） | f〜ff の上乗せ（`sources.BRASS_LOUD_DB`）、強さに応じた高域（`mix.BRASS_DYN_BRIGHT`） |
| a3t3 | −6.0 / −2.1 / −3.8 | −3.1 LU、−14.7 dB | ff の山で CC11 が 127 に張り付いていた（ホルンで最大 23 回）→ 金管の ff を CC11 = 48 に |
| a3t4 | −5.5 / +1.9 / −4.0 | −1.8 LU、−10.3 dB | トランペットが過大 → 音量 −3.1 dB、高域の上限 +7 dB |
| **a3t5** | **−4.9 / −2.4 / −3.3** | **−2.9 LU、−14.4 dB** | 試聴へ |

a3t5：金管の比率は、f（17〜21 小節）−2.4 LU（A −5.7）、2 番の f −4.6 LU（A −8.4）、ff −2.9 LU（A −4.2）。
1 番の弱い部分では −10.8 LU（A −8.5）。−16.0 LUFS、LRA 13.4 LU、−1.3 dBTP、相関 0.69。
「Countenance Divine」の落ち込みは −2.8 dB（A2 −2.5）。

* Discover の金管は強弱でサンプルが切り替わらない。強奏の「音量の伸び」と「明るさ」は、CC11 の上乗せと、強さに応じた高域の付加で補っている。
  ff での明るさは、VPO の金管（p と f のサンプルのクロスフェード）より約 5 dB 少ない。
* `BRASS_LOUD_DB` / `BRASS_FF_CC11` / `BRASS_DYN_BRIGHT` は、BBC の金管を使うすべての構成（hybrid、hybrid_muse を含む）に効く。
* 試聴：`renders/listen/A3_A2_with_BBC_brass.mp3`。

## 16. 金管に旋律を重ねる編曲（A4、`build_midi.ARRANGEMENT`）

試聴：A3 でも「金管があまり聞こえない。主旋律を全然吹いていない？」→ そのとおり。
Parry 版の金管は内声の和声：旋律の音を重ねる割合は Hn 1-2 32%、Hn 3-4 19%、Tp 13%、Tb 20%（`analysis/score_analysis.md`）。
Tp が旋律を吹くのは 35〜39 小節のクライマックス（Tp 1 82%）だけで、1 番（4〜19 小節）では Tp と Tb は休み。
要望「金管に主旋律を重ねる編曲を加える。Elgar 版を参考に」。

* **Elgar 版（1922、リーズ音楽祭）について分かったこと**：2 Fl + Picc、2 Ob + Ca、2 Cl + B.Cl、2 Fg + C.Fg / **4 Hn、3〜4 Tp、3 Tb、Tuba** / Timp、打楽器、
  2 Hp、オルガン、弦（Wise Music / J. Curwen の記載）。「より華やか（florid）」「より誇らしげ（vaunting）」と評される。
  自筆の総譜はボドリアン図書館にあり、オンラインでは非公開。現行の楽譜は販売・レンタル品のため、小節単位の書き方は確認できていない。
  → 「金管を厚く使い、旋律を歌わせる」という方向性だけを参考にし、具体的な書き方は私たちの編曲。
* **編曲**（実音。そのパートの元の音を区間内で置き換え、強弱記号はそのパートのものを残す。2 番奏者・Hn 3-4・Tb は Parry の和声のまま）：

| 区間 | パート | 内容 |
|---|---|---|
| 1〜4 小節（序奏） | Tp 1 | Vn I の旋律。E5 を超える音は 1 オクターブ下げる（A4–A4–G4–F#4 / B4–B4–C#5–E5 / E5–D5–C#5–B4–A4–G4 / A4） |
| 16〜19 小節「And was Jerusalem builded here…」 | Hn 1 | 歌の旋律（同じ高さ） |
| 20〜22 小節（間奏） | Tp 1 | Vn I の旋律（序奏と同じ規則） |
| 22 小節〜最後（2 番） | Hn 1 | 歌の旋律 |
| 26 小節〜最後「Bring me my spear…」 | Tp 1 | 歌の旋律 |

  最初は強弱記号も歌のパートから写したが、それだと Hn 1 が 12 小節の p のまま 22 小節まで続いてしまう（歌は 12 小節で p のあと、強弱記号の追加がない）。
  そのため、各パートが元々持っていた強弱（Hn 1 は 17 小節で f など）を使うように直した。
* `JERUSALEM_ARRANGEMENT=0` かつ `JERUSALEM_LEVEL_EDITS=0` で、演奏 MIDI は A とバイト単位で一致することを確認。総譜の MIDI（`Jerusalem_score_concert.mid`）は Parry のまま。
* a4t1：金管の比率（ミックス全体に対して）は、1 番の弱い部分 −11.1、f（17〜21 小節）−2.7、2 番の f −5.0、ff −2.9 LU。
  ステムは Hn −4.8、Tp −5.4、Tb −3.5 LU。−16.0 LUFS、LRA 13.4 LU、−2.2 dBTP、相関 0.70。
  ホルンのユニゾンで 68 音をまとめた（Hn 1 が旋律に回ったため 97 → 68）。
* 試聴：`renders/listen/A4_brass_melody_arrangement.mp3`。

## 17. オルガンとテューバで厚くする（A5）

試聴：A4 は「あまり変わらなかった」。理想として挙がったのは Royal Philharmonic Orchestra & Chorus / Carl Davis の録音
（『The Best Proms Album Ever』2009。Proms 系なので Elgar 版と思われるが、未確認）。次の方針は「オルガンなどで編成を厚くする」。

* **旋律の金管を持ち上げる**（`build_midi.ARRANGEMENT_LEVELS`、編曲を有効にしたときだけ効く）：旋律の区間で Tp 1 +5 dB、Hn 1 +4 dB。
  上乗せの余裕のため、金管の ff を CC11 = 40 にした（+10 dB の余裕）。
* **新しいパート**（`build_midi.EXTRA_PARTS`。Parry 自身の声部から写す）：
  * オルガン手鍵盤 `org.1`：Vn II・Va・Vc の和声を重ねる（381 音）。足鍵盤 `orgp.1`：Cb の低音を重ねる（88 音）。
    区間は序奏（1〜4 小節）と、1 番の終わりから曲の最後まで（16 小節 3 拍目後半〜）。
    強弱は Va（手鍵盤）と Cb（足鍵盤）に従う。
  * テューバ `tu.1`（BBC SO Discover の Tuba。BBC の金管を使う構成だけ）：Cb の低音を重ねる（80 音）。
    区間は序奏、16〜22 小節、26 小節〜最後。
* **オルガンの音源**：HALion Sonic SE は GUI なしで読み込めた（32 出力）が、プログラムが空。
  Pipe Organ の音源（`FCP_SMT_048_HS_Pipe_Organ_01.vstsound`）は Syncrosoft で保護されていて、取り出せないし、取り出すべきでもない。
  → GeneralUser GS の 019 Pipe Organ（SFZ を `libraries/GeneralUser_GS/sfz/` にコピー、sfizz）。CC1 がビブラートなので、強弱は描画後のゲインカーブ（mf で 0 dB）。
  HALion のオルガンに替えるには、一度 GUI でプリセットを選んで状態を保存する必要がある。
* **テューバ**：BBC の Tuba は立ち上がりが速い（−10 dB まで 30 ms。補正後の前ずらし 15 ms、ショート 31 ms）。
* **1 番の音量**：強い部分が厚くなり、−16 LUFS にそろえると 1 番が 2.5〜3.5 dB 沈んだ（a5t1：12〜14 小節 −27.5〜−29.7 LUFS、LRA 14.3 LU）。
  → 1 番全体（4 小節 3 拍目後半〜16 小節）を +2.5 dB（a5t2）。
* a5t2：1 番の各小節は A2 と ±0.7 dB 以内。「Countenance Divine」の落ち込みは −2.9 dB。
  金管の比率（ミックス全体に対して）は f −2.1、2 番の f −2.4（A2 −8.4）、ff −2.8 LU。2 番の f での 2 kHz 以上の比率は −11.9 dB（A4 −17.5）。
  オルガンの比率は −9.5〜−10.5 LU。ステムは Hn −4.7 / Tp −1.9 / Tb −5.8 / Tuba −11.6 / Organ −7.5 LU。
  −16.0 LUFS、LRA 11.8 LU、−2.2 dBTP、相関 0.76。
* 試聴：`renders/listen/A5_organ_tuba_brass_forward.mp3`。

## 18. 金管の「乱れ」を直す（A6）

試聴：A5 の方向で良い。ただし「音がめっちゃ乱れている（たぶん高音の金管）」。

* **原因 1：立ち上がり補正のかけすぎ**（`bbc.attack_gain`）。
  BBC の長い音は立ち上がりが遅いので、音の頭を最大 +8 dB 持ち上げている（13.4 節）。これを描画後の音全体にかけていた。
  * レガートでは、新しい音の頭の時点で前の音がまだ −3 dB ほど鳴っている。補正はその前の音ごと持ち上げてしまい、音が変わるたびに膨らんでいた。
    A5 の Hn 1 では、音の頭（0〜120 ms）が持続部（220〜400 ms）より中央値 +8.7 dB 大きく、105 音中 98 音が +4 dB を超えた（最大 +16 dB）。
  * 補正曲線は D4 付近の 1 本だけだった。Horns a4 は B♭4〜E5 で 50 ms 時点 −3〜−5 dB まで届く（G3〜G4 では −12〜−19 dB）ので、高い旋律ほど補正が効きすぎていた。
  * 直し方 1：`render.split_lanes`。ジョブの音を重ならないレーンに分けて描画する（前の音の終わりから 0.6 s 空いたレーンへ入れる。金管は 2〜4 レーン）。
    補正は各レーンの新しい音にだけかかる。コントローラーはすべてのレーンに複写する。
  * 直し方 2：`bbc.measure_attack` を音域全体で測るようにした（3 半音おき、隣の音高と中央値で平滑化）。
    基準は 0.3〜0.7 s の音量（この曲の音の長さ。以前は 1.0〜1.7 s）。各音には自分の音高に近い曲線を使う。
    補正後の前ずらしは Hn 45 → 30、Tb 15 → 10、Tuba 15 → 25 ms、Tp と BTb は変わらず。
  * 結果：音の頭が持続部を上回る量（中央値）は Hn 1 +8.7 → +2.3、Hn 2 +6.9 → +1.3、Tp 1 +3.1 → +0.2、Tb 1 +3.8 → +1.7 dB。
    20 ms 単位の短い跳ね（周囲 400 ms の中央値より 4 dB 超）は、Horns ステム 220 → 9、Trumpets 106 → 45（6 dB 超は 26 → 0）、Trombones 43 → 9 回。
    マスターの 1.5〜6 kHz の跳ねは 52 → 28 回（A2 は 28 回）。
  * トランペットに残る跳ねの多くは、伸ばしている音の途中にある。たとえば B4 では毎回 0.76 s 付近。これはサンプル自体の揺れ（3 本のうなりや音色のふくらみ）。
* **原因 2：ピッチ**。持続音の基本周波数を測った（A440 平均律に対するセント）。
  * BBC Trumpets a3 は +3.5（+2.5〜+5.9）、Horns a4 は +4.6（B♭4 以上で +6.5）。
    トロンボーン・バストロンボーン・テューバは ±3 以内。VPO3 の弦は音ごとに ±5〜9 ばらつくが、全体の偏りはない。
  * Tp と Hn は旋律を VPO3 の Vn I や声と同じ高さで重ねているので、うなりになる。
    → `bbc.LIBRARY_TUNE_CENTS`（Tp −3.5、Hn −5.0）を Global Tune に加える。補正後は Tp 中央値 0.0、Hn +0.1 セント。2 番奏者の ±3.98 セントはその上に足す。
* **音量**：補正の膨らみがなくなった分、金管は a5t2 より f / ff で 0.3〜0.4 LU 下がった。
  → `mix.SOURCE_STEM_GAIN` で金管 4 ステムを +0.4 dB（a6t3）。
* a6t3：金管の比率は f −2.3、2 番の f −2.6、ff −2.8 LU（a5t2：−2.1 / −2.4 / −2.8）。1 番の各小節は a5t2 と ±0.5 dB 以内。
  「Countenance Divine」の落ち込みは −2.9 dB。−16.0 LUFS、LRA 11.2 LU、−2.1 dBTP、クリップなし、相関 0.75。
* 試聴：`renders/listen/A6_brass_cleaned.mp3`。

## 19. 弦の BBC レイヤーと重い金管（A7、`JERUSALEM_SOURCES=vpo_bbclayer`）

試聴（A6）での指摘は次のとおり。
* 「金管の途切れがまだ雑い」
* 「弦の重厚感が足りない、シンセっぽい」
* 「背景でキンキンしている（ビオラ？）、雑」
* 「walk upon England's の単音のバイオリンが目立つ」
* 「ホルンなど、もっと重厚な音。BBC を上手く使って」
* 「楽器ごとのトラックも出してほしい」

* **A6 の試聴ファイルの誤り**：a6t1〜t3 は `--exclude Choir` を付けずにミックスしていた。
  そのため A6 には、マスター（と A2〜A5）にはない VPO3 の合唱（歌詞なしの声部）が入っていた。背景の高い音の一部はこれだった可能性がある。A7 からは除いている。
* **ポルタート**：6〜7 小節「up-on Eng-land's」の Vn I・Vn II・Cl の点は、スラーの中にある。
  これをスタッカートのサンプルで鳴らしていて、A6 の Vn I は前後の音より約 10 dB 大きかった。
  → スラー内の点は持続音で、少し区切って弾く（`build_midi`：音価から最大 90 ms 短く、速さはテヌートと同じ）。
* **金管のつなぎ目**：A6 では、音が変わるところで中央値 −6〜−8 dB 落ちていた（VPO3 の Vn I は −2.5 dB）。
  原因は 2 つ。区切る音を 60 ms 短くしていたことと、BBC の立ち上がりが遅いこと。
  → BBC の長い音で、すぐ次の音が続くものは、その中へ伸ばす。スラーは `BBC_SLUR_OVERLAP` 120 ms、タンギングは `BBC_TONGUE_OVERLAP` 50 ms。
  同じ音高の重なりも許す（レーンを分けて描くので問題ない）。
  結果：Hn 1 −6.2 → −4.1、Tp 1 −6.3 → −3.3、Tuba −7.1 → −3.8 dB。Tb 1 は −5.9 dB のまま。
  残りの多くはサンプル自体の揺れ（Tenor Trombones a3 は、伸ばしている音の最初の 1 秒で ±6 dB 揺れる）。
  → BBC の金管のホール残響を BBC の標準の 1.4〜1.6 倍（`mix.SOURCE_BBC_HALL`）にして、つなぎ目をホールでなじませる。
* **弦の BBC レイヤー**（`sources.LAYER_SETS`）：VPO3 の弦 5 パートそれぞれの下に、BBC SO の同じセクションで同じ演奏（タイミング・長さ・強弱は CC11）を重ねる。
  ジョブは `<声部>_bbc`、ステムは `<ステム>_BBC`。BBC 用の処理（自分の残響を持つ、センドを減らす、エキサイターなし）を使う。
  立ち上がりの補正は A6 のもの（レーンごと、音高ごと）。BBC の弦のピッチは中央値で 0 前後（Vn I +2.4、Vn II −0.8、Va −1.2、Vc −0.7 セント）なので、補正しない。
  音量は、BBC 側を主にしてそろえた（`LAYER_STEM_GAIN`、`VPO_UNDER_LAYER_GAIN`、a7t3）。
* **キンキン・雑の原因**：
  * VPO3 の弦のエキサイター（高域を tanh で歪ませる処理）。
  * マスターの自動 EQ が 5〜20 kHz を +7〜+9 dB（上限）持ち上げていたこと。VPO3 がこもっているのを補うためだった。
  * GM オルガンの高い倍音。強い部分の 4〜8 kHz で、オルガンが 25〜34 % を占めていた。
  → 重ねた VPO3 の弦はエキサイターなし。自動 EQ の高域の上限は +4 dB（`SOURCE_MASTER`）。オルガンは 3.5 kHz のローパスをかけ、+1 dB。
  結果：マスターの 1.5〜6 kHz の跳ねは 11 回（A5 52、A6 28）。強い部分の 4〜8 kHz でオルガンが占める割合は 12 %。
* **ホルン・金管を重く**（`SOURCE_STEM_GAIN` / `SOURCE_STEM_EQ` / `SOURCE_DYN_BRIGHT`）：
  * Hn +2.5 dB。300 Hz を削るのをやめて 220 Hz に +1.5 dB の棚、3.5 kHz に −1 dB。明るさの追加は 6 → 3.5 dB。
  * Tp −0.5 dB、明るさ 7 → 5 dB。Tb +1、Tuba +1 dB。
* **音量の調整**（`build_midi.SOURCE_LEVEL_EDITS`）：
  BBC の弦で 1 番の 8〜10 小節が 1.5 dB 大きくなり、「Countenance Divine」の落ち込みが −3.7 dB になった（A2 −2.5）。→ 12〜14 小節を +1 dB。
  1 番の Vn I は A2 より 2〜3 LU 前に出ていた → 1 番の Vn I を −1.5 dB。
* a7t4（合唱なし）：A5（a5t2）に対するミックス全体での比率の変化は、ホルン +1.5〜2.3 LU（f −4.1、2 番 −4.8、ff −5.6）、弦 +0.6〜1.1 LU（−5.5 / −5.7 / −6.4）。
  金管全体は同じ（−2.1 / −2.4 / −2.4）だが暗め（2 kHz 以上の比率 −21 / −15 / −16 dB）。「Countenance Divine」の落ち込みは −2.6 dB。
  −16.0 LUFS、LRA 10.1 LU、−1.9 dBTP、クリップなし、相関 0.67。
* 試聴：`renders/listen/A7_bbc_strings_heavier_brass.mp3`。楽器ごと：`renders/listen/A7_stems/`（20 本。ミックス内の音量と残響込みで、足すと A7 になる）。

## 20. 弦を BBC だけに（A7b）、実在のパイプオルガン、ホルン主体のイントロ（A8）

* **A7b（`mix.py --layer-only`）**：VPO3 と BBC が重なっている弦 5 パートで、VPO3 を外して BBC だけにする（ミックスだけの切り替え）。
  外した分は BBC 側を上げて補う（`LAYER_ONLY_MAKEUP`）：Vn I +1.8、Vn II +1.9、Va +2.2、Vc +3.0、Cb +3.1 dB。
  この値は、a7t4 で VPO3 が足していた音量（曲全体、残響込み）。弦の比率は A7 と 0.1 LU 以内でそろう。
* **オルガンの「グワグワ」の原因**：ジョブの MIDI に「BBC SO 用に CC1 を 127 に固定する」処理があり、BBC 以外の CC11 で音量を作るジョブにもかかっていた。
  GeneralUser GS のオルガンでは CC1 がビブラート（8.2 Hz、最大 50 セント）なので、A5〜A7 では全曲ずっとビブラート最大だった（揺れの p5–p95 は 89 セント）。
  → CC1 = 127 は BBC SO のジョブだけにした（`build_midi.write_job_midi` / `write_performance_midi`）。A7b（a7bt2）はこの修正後の GM オルガン。
* **実在のパイプオルガン**（`scripts/organ.py`、`JERUSALEM_ORGAN=gm|vcsl|burea`、プリセットは `org_<set>` / `org_<set>_ped`）：
  * `vcsl`：Versilian Community Sample Library「Pipe Organ」（CC0、Simon Dalzell / Ivy Audio 録音）。`libraries/VCSL_PipeOrgan`。
    手鍵盤の Loud と Quiet、足鍵盤は Loud（16 フィート）。サンプルは短 3 度ごとで、教会の響き込み。ループと離鍵位置の情報はないので、離鍵位置は音量の落ち方から求める。
  * `burea`：スウェーデンの Bureå 教会（Nils Hammarberg 1967 年）の GrandOrgue 用サンプル（Lars Palo、CC BY-SA 2.5）。`libraries/Burea_Church`。
    全ストップの全パイプを録音してあり、各ファイルにループと離鍵の印がある。拡張子は .wav だが中身は WavPack なので、ffmpeg で展開し、smpl / cue の情報は WavPack に残された元の RIFF から読む。
    ストップの構成：
    * 手鍵盤の基本は Principal 8'、Gedakt 8'、Oktava 4'。強くなるにつれて Oktava 2'、Mixtur V、Trumpet 8' を足す。
    * 足鍵盤の基本は Subbas 16'、Principal 8'。強くなるにつれて Oktava 4'、Basun 16' を足す。
  * 鳴らし方は GrandOrgue と同じ。パイプの立ち上がりからループに入り、離鍵の瞬間に 40 ms かけて録音の余韻（パイプの減衰と教会の響き）へつなぐ。
    パイプごとに A = 440 の平均律へ合わせる（Bureå は録音で約 +8 セント、VCSL はサンプルごとに −10〜+9 セント）。
    重ねた複数の声部が同じ鍵を押したときは 1 回だけ鳴らす。
    足鍵盤はコントラバスの線を 16 フィートで弾く（鍵 = 音 + 12）。
  * 強弱は、これまでどおりゲインカーブで付ける（mf = 0 dB）。それに加えて、mf から ff にかけて強いストップを足していく（VCSL は Quiet から Loud へのクロスフェード）。
    足したストップで増える音量（Bureå：手鍵盤 +2.2 dB、足鍵盤 +4.0 dB）は差し引くので、音量はゲインカーブのとおりで、変わるのは音色だけ。
  * ミックス（`REAL_ORGAN_STEM`）：GM オルガン用だった 3.5 kHz のローパスと 400 Hz のカットをやめる。サンプルに教会の響きがあるので、ホールは 1.1 → 0.55、初期反射は 0.6 → 0.3。
    音量（`REAL_ORGAN_GAIN`）は、ミックス全体に対するオルガンの比率を A7 にそろえた。f / 2 番 / ff で、VCSL −11.2 / −10.8 / −10.9、Bureå −11.4 / −11.0 / −10.8 LU（A7b −11.5 / −11.2 / −10.2）。
  * 確認：持続音の音程の揺れは手鍵盤 3〜4 セント（Bureå の C4 は 3 ランクが重なっていて 13 セント）、足鍵盤は 3 倍音で 8 セント以下。3 kHz 以上のクリック状の鋭いピークは A7 と同じ水準（ピーク / 50 ms RMS が最大 +4 dB）。
* **イントロの金管**（聴いた感想：「トランペットが少し強すぎる。ホルンなどの低音の厚みを」、`ARRANGEMENT` / `ARRANGEMENT_LEVELS`）：
  * Hn 1 が、トランペットの 1 オクターブ下（ルール `top<=E4`、F#3〜E4）で旋律を吹く。
  * Tp 1 の旋律の持ち上げは +5 → +2.5 dB。
  * ホルンは +3〜+5 dB、トロンボーン +1.5〜+2 dB、テューバ +2 dB（1〜4 小節半）。
  * 結果（a8vt2、ミックス全体に対する比率、A7b → A8）：
    * Hn −7.7 → −5.2、Tp −5.0 → −8.3、Tb −11.7 → −9.9、Tu −12.2 → −9.7 LU。
    * Hn・Tb・Tu の合計は −5.3 → −3.0 LU。
    * イントロ全体は +1.2 LU。
  * 試しの a8vt1（Tp +0、Tb +4 dB）は、Tp −12.8、Tb −5.8 LU で効きすぎた。
  * ホルンの音符が増えたので乱数の並びがずれ、弦・ティンパニ・歌のゆらぎ（タイミングの細かな揺れ）がわずかに A7 と違う（揺れの付け方そのものは同じ）。
* 全体（合唱なし、弦は BBC だけ）：A7b −16.0 LUFS / LRA 10.0 / −1.9 dBTP、A8 VCSL −16.0 / 9.8 / −2.7、A8 Bureå −15.9 / 9.8 / −2.8。
  クリップはどれもなし。左右の相関は 0.63 / 0.56 / 0.53（オルガンの録音が広い）。
* 試聴（`renders/listen/`）：`A7b_bbc_strings_only.mp3`（a7bt2）、`A8_VCSL_organ_horn_intro.mp3`（a8vt2）、`A8_Burea_organ_horn_intro.mp3`（a8bt3）。
  楽器ごと：`A8_stems/`（VCSL 版の 15 本と、`15_Organ_Burea.mp3`）。
* 今のジョブとキャッシュは Bureå（`JERUSALEM_ORGAN=burea`）。VCSL に戻すには、`build_midi.py` を実行し、`render.py Organ` を描き直す。
* ライセンス：VCSL は CC0。Bureå は CC BY-SA 2.5 なので、公開するときは「Bureå Church organ samples by Lars Palo (CC BY-SA 2.5)」とクレジットする。

## 21. VCSL に Bureå を控えめに足す、弦は重ねる形に戻す、イントロを整える（A9）

聴いた感想（A8 / A7b）：「VCSL がいい。サブで Bureå を入れてもいいが、噛み合わないように」「BBC の弦だけはシンセ感が減ったが、重厚感と安定感が足りない」「イントロのトランペットがまだ大きく、終わると音量があからさまに下がる」。

* **オルガン `JERUSALEM_ORGAN=vcslb`**（`organ.PRESETS["org_vcslb"]`、`org_vcslb_ped`）：VCSL が主。Bureå は、VCSL にないものだけを、強いところ（mf から ff にかけて、ストップを足していく量に合わせて）で足す。
  * 手鍵盤：Oktava 2' と Mixtur V（VCSL の 8 フィートの上にのる高い倍音、`org_burea_crown`）を、VCSL の出力より −7 dB。
  * 足鍵盤：Basun 16'（流管の 16 フィートの下に加わるリード管の重み、`org_burea_reed_ped`）を −6 dB。
  * 2 本目の 8 フィートや 16 フィートの流管は重ねない（VCSL のパイプとうなるため）。
  * Bureå のパイプは 10〜40 ms 早く鳴り出す（−10 dB まで：C4 で VCSL Loud 57 ms、Mixtur 30、Oktava 2' 31。足鍵盤 C で VCSL 78、Basun 48）。→ 手鍵盤を 15 ms、足鍵盤を 30 ms 遅らせる。
  * 基準になる音量（`_ref_db`）：主の音源は出力と同じ音量（弱い音のストップ構成）、補助はストップを全部鳴らした音量。
  * 確認：
    * ff の持続音で、基本周波数の揺れは Bureå の有無で同じ（C4 10.2 セント、C5 5.3 セント。VCSL の録音そのもの）。
    * 第 2〜6 倍音の振幅の揺れ（p5–p95）は、VCSL だけでも 9〜18 dB ある。Bureå を足すと倍音ごとに増減するが、平均は同じ（約 12.3 → 12.6 dB）。
    * クリックは A7 と同じ水準。
  * 比率（ミックス全体に対して、f / 2 番 / ff）：−11.0 / −10.1 / −10.0 LU（A8 VCSL −11.2 / −10.8 / −10.9）。`REAL_ORGAN_GAIN["vcslb"]` は VCSL より −0.5 dB。
* **弦**：A7 の重ね方（VPO3 の下に BBC SO）に戻す（`--layer-only` なしでミックス）。よりよい弦の音源は `docs/library_survey.md`（SSO Discover が第一候補で、Native Access での登録が要る）。
* **イントロ**（`ARRANGEMENT_LEVELS`）：
  * Tp 1・2 の持ち上げを 0 dB（a9t1 は −2 dB で、Tp −15.5 LU、ホルンより 7 dB 下と下げすぎた）。
  * Hn 1 は +3（旋律）、ほかのホルンは +1.5、Tb +0.5、BTb・Tu +1 dB。
  * 3 小節目の 3 拍目からイントロの終わりまで、全員を −1.5 dB（1.5 拍かけて下げる）。1 番の入り（4 小節 2.5 拍〜6 小節）を +1 dB（3 拍かけて戻す）。
  * 結果（a9t2）：
    * イントロ（1〜4 小節半）は Hn −5.3、Tp −12.5、Tb −11.0、Tu −10.3 LU（A7 は −7.9 / −5.2 / −11.8 / −12.3）。山の 3 小節目で、Tp はホルンより 3 dB 下。
    * イントロ全体は −13.0 LUFS（A7 −12.5）。
    * 4 小節目から 4 小節半への段差は 3.5 dB（A7 6.5 dB）。1 番の 5〜7 小節は A7 より +0.4〜0.9 dB、8〜16 小節は ±0.7 dB 以内。
* 全体（a9t2、合唱なし）：−16.0 LUFS、LRA 10.2 LU、−2.6 dBTP、クリップなし、左右の相関 0.60。
* 試聴：`renders/listen/A9_VCSL_Burea_organ_layered_strings.mp3`。楽器ごと：`renders/listen/A9_stems/`（20 本。VPO3 と `_BBC` の弦は別々）。
* 今のジョブとキャッシュは A9（`JERUSALEM_SOURCES=vpo_bbclayer JERUSALEM_ORGAN=vcslb`）。

## 22. VSCO 2 CE で弦・木管・ティンパニ、BBC を木管にも重ねる（A10、`JERUSALEM_SOURCES=vsco_bbclayer`）

聴いた感想（A9）：「BBC の弦だけでは重厚感と安定感が足りない。ほかのよい弦の音源を」「木管が A9 までずっと弱すぎる」「"And did the Countenance Divine" から旋律が木管だけになり、急に音源が 1 つっぽく、弱く、小さく、電子音楽っぽくなる」。

* **VSCO 2 Community Edition**（Versilian Studios、CC0、v1.1.0。別セッションが入手・照合済み。`/Volumes/Logitec1TB-SSD/Music/VSCO-2-CE-1.1.0`、`libraries/VSCO2CE` はそこへのシンボリックリンク）。
  `scripts/build_vsco.py` が `libraries/VSCO_custom/` に包みの SFZ を作り、VPO3 の Custom-Jerusalem と同じ操作で鳴らす（`build_midi` はそのまま）。
  * 持続音：VSCO の強弱の段（ベロシティの区切り）を CC1 のクロスフェードにする（等パワー）。2 段は CC1 72→100、3 段は 60→85 と 90→112。段が 1 つしかない鍵は、どの CC1 でもその段が鳴る。
    VSCO の段は、それぞれベロシティで音量を付ける前提でそろえてある（試しでは mf→ff がクラリネット −2.0、フルート +2.0、チェロ +7.9 dB と、ばらばら）。そこで各段を、同じ鍵でいちばん大きい段の音量にそろえ（持続部 0.25〜1.25 秒の RMS と volume）、音量の変化は `gain_cc1`（弦 34、木管 29 dB、VPO3 と同じ）だけで付ける。
    → mf→ff は +5.7〜6.6 dB（VPO3 +5.9〜7.0）。ベロシティは立ち上がりの時間（VPO3 と同じ：弦 0.28 秒、木管 0.20 秒）。
  * 短い音（スピッカート / スタッカート）：VSCO のベロシティの段をそのまま使い、`gain_cc1` を足す。
  * サンプルごと：
    * 頭の無音を飛ばす（`offset`）。−20 dB に届くのが、持続音で 25 ms、短い音で 10 ms になるようにする。修正前はクラリネットが 83〜93 ms（VPO3 は約 30 ms）、Vn I の D4 が 85 ms だった。
    * 自分の基本周波数から A = 440 の平均律に合わせる（`tune`）。基本周波数は 46 ms ごとの中央値で求める。1 つの長い窓ではフルートのビブラートで推定が 17 セントぶれた。
    * 結果：ピッチは ±2 セント以内、立ち上がりは VPO3 と同じ範囲。
  * ティンパニ：VSCO の単打を 59 鍵まで、本物のロール（TimpaniRolls）を +24 鍵に置く。VPO3 と同じ配置なので、トリルを「音 + 24」で鳴らす作りはそのまま。
  * コントラバスは、VSCO のものがソロ楽器なので VPO3 のセクションのまま。
* **組み合わせ**（`sources.VSCO_SETS` / `LAYER_SETS["vsco_bbclayer"]`）：
  * VSCO が主：Vn I・Vn II・Va・Vc、木管 4 種、ティンパニ。
  * BBC SO を下に重ねる：弦と木管（`<stem>_BBC`）。
  * 金管・オルガン（`vcslb`）・イントロは A9 のまま。BBC の長い音を次の音に重ねる処理は木管にも広げた（`fam` に `wood`）。
* **ミックス**（`mix.SOURCE_*["vsco_bbclayer"]`、`SOURCE_LAYER_GAIN`）：
  * VPO3 用だった EQ を外し、VSCO 用の控えめな EQ にした。外したのは、こもった VPO3 を補う高域の持ち上げ（Vn I は 3.2 kHz +2.5、7 kHz 以上 +3 dB）。
  * 弦は VSCO と BBC を同じ大きさで重ねる（Vc・Cb の BBC は +1.5 dB）。
  * 木管は VSCO +1.5 dB に、BBC a3 を 0 dB で重ねる（a10t1 の VSCO 0、BBC −1 dB では、A9 より +1.0〜1.7 LU にとどまった）。
  * 「Countenance Divine」（12 小節 2.5 拍〜16 小節）：旋律はクラリネット 1 だけ（Vn I とオーボエは休み）→ Cl 1 を +3.5 dB（`SOURCE_LEVEL_EDITS["vsco_bbclayer"]`、a10t1 の +2 dB では弦より奥だった）。
* 結果（a10t3、A9 との比較、ミックス全体に対する比率）：
  * 木管：1 番 −7.0 → −4.7、Countenance −5.8 → −2.8、f −11.7 → −8.4、2 番 −11.2 → −9.1、ff −10.3 → −7.7 LU。
  * クラリネット：Countenance −6.5 → −3.6 LU（弦 −5.2 より前）。この部分全体は +1.2 LU。
  * 弦：強い部分の比率は同じ（−5.9 / −5.5 / −6.4）で、暗め（f の中心周波数 494 → 434 Hz）。
  * 金管・オルガン：−0.3〜0.5 LU（木管が増えた分）。イントロは同じ。
  * 全体：−16.0 LUFS、LRA 8.4 LU（A9 10.2：弱い部分が大きくなった）、−2.4 dBTP、クリップなし、1.5〜6 kHz の跳ねは 0、左右の相関 0.62。
* 乱数の並びがずれたので（木管の BBC ジョブが増えたため）、各パートの細かなゆらぎは A9 とわずかに違う。
* 試聴：`renders/listen/A10_VSCO_strings_winds_timpani.mp3`。楽器ごと：`renders/listen/A10_stems/`（24 本。VSCO / VPO3 と `_BBC` は別々）。
* 今のジョブとキャッシュは A10（`JERUSALEM_SOURCES=vsco_bbclayer JERUSALEM_ORGAN=vcslb`、`build_vsco.py` を先に実行）。

## 23. 「Countenance Divine」を木管全員で（A11）

聴いた感想（A10）：「クラリネットだけじゃなくて、他の木管楽器も入れてないの？ オーケストラですよ」。
木管は 4 種 × 2 本（各 VSCO + BBC）とも入っている。ただし Parry の譜では、1 番の間（5〜19 小節）フルートはずっと休み、オーボエも 5〜7 小節と 13〜15 小節は休み。とくに 12 小節 2.5 拍〜16 小節は、旋律がクラリネット 1 だけ。

* **`build_midi.WIND_DOUBLINGS`**：12 小節 2.5 拍〜16 小節 2.5 拍を木管 8 本で吹く。
  * Ob 1 は旋律（歌のパート）と同じ高さ、Fl 1 はその 1 オクターブ上。旋律は E4〜B4 で、フルートの弱い最低音域にあたるため。
  * Ob 2 は Cl 2 の和声と同じ高さ、Fl 2 はその 1 オクターブ上。
  * 足したパートの強弱は、重ねる相手（Cl 1 / Cl 2）の記号を写す。休みの前の自分の記号（イントロの f）は使わず、区間が終わったら自分の記号に戻る。
  * 音量（`ARRANGEMENT_LEVELS`）：Fl 1 −3、Ob 1 +2、Fl 2 −5、Ob 2 0 dB。a11t1 の Ob −2 / −4 dB では、Ob が −13.4 LU とクラリネットより 8 dB 奥だった。旋律が重なったので、Cl 1 の持ち上げは +3.5 → +1.5 dB。
* **ティンパニ**（`build_vsco.py`）：VSCO の強弱の段の境目（ロールは 80 / 81、単打は 60 / 61 と 110 / 111）を、±10 のベロシティでクロスフェードする。
  A11 のロールはベロシティ 70〜88 で境目にまたがっていた。人間らしいゆらぎの ±3 だけで弱いロールと強いロールが入れ替わり、2 番で 2 LU 変わっていた。
* 結果（a11t2）：
  * 「Countenance Divine」（12.5〜16.5 小節、ミックスに対して）：Cl −5.4、Fl −9.3、Ob −10.0、Bn −11.7 LU。木管全体は −2.2 LU（A9 −5.8、A10 −2.8）で、弦（−5.5）より前。
  * ほかの部分は A10 と同じ。ティンパニは 2 番 −16.0、ff −20.6 LU（A9 −19.9 / −18.5）。
  * 全体：−16.0 LUFS、LRA 8.4 LU、−3.1 dBTP、クリップなし。
* 試聴：`renders/listen/A11_full_woodwinds_Countenance.mp3`、木管だけ：`A11_woodwinds_only.mp3`、楽器ごと：`A11_stems/`。

## 24. 本物の演奏と比べて詰める（A12、`scripts/reference.py`）

聴いた感想（A11）：「フルートなど高い音もちゃんと聞こえるように」「弦の音源はきれいになり重厚感も増したが、最大の音量が一拍遅れて来る感じ。音源のくせだろうから、正確に把握して調整を」。
あわせて、ユーザーが `source/audio` に参考の演奏を 5 つ置いた。いずれもニ長調で、146〜171 秒、48 kHz。

| | 録音 |
|---|---|
| ref1 | BBC Proms 75（Elgar 編曲） |
| ref2 | Classic FM |
| ref3 | Peter Breiner |
| ref4 | RPO（合唱と管弦楽） |
| ref5 | RPO（Elgar 編曲） |

録音は著作権があるので、リポジトリには入れない。`reference.py` が出すのは数値だけ。

* **`reference.py`**：各録音を、こちらのミックスとクロマ（12 音、0.1 秒）の DTW で時間合わせし、楽譜の拍が録音のどこにあるかを求める。そのうえで小節ごとに次を測る（`analysis/reference_<tag>.json`）。
  * テンポ
  * ラウドネス（録音自身の全体の値に対して）
  * 2〜8 kHz / 低域の、250〜2000 Hz に対する比
  
  合唱が入った録音が多いので、歌のある部分と歌のない部分の音量差は、合唱なしのこちらとは直接比べられない。
* **弦の「遅れ」の正体**（弦が新しい音を始める拍で、録音の中の立ち上がりから、拍の中の最大 −1 dB に届くまでの時間）：
  * a11t2 のミックス全体は 91〜128 ms、参考は 243〜605 ms。こちらは本物より「出だしで鳴りきる」形だった。
  * 楽器ごと：金管 71〜85 ms、VSCO の弦 186〜259 ms、BBC の弦 502〜698 ms（−3 dB までは 16〜21 ms）、VPO3 のコントラバス 399〜645 ms。
    → 拍の頭で鳴りきる金管に対して、弦の最大が半拍以上遅れていた。
  * 原因：
    * BBC の立ち上がり補正の基準を 0.3〜0.7 秒の音量で取っていて、弦がその後も 1 秒近く膨らみ続ける分を補っていなかった。
    * VSCO の弱い段（バイオリン・ビオラ）は録音そのものが大きな膨らみ（0.2 秒で持続音より 12〜14 dB 小さく、−1 dB まで 0.9 秒）。強い段もバイオリンは −1 dB まで 0.48 秒かかる。
  * 対処：
    * `bbc.ATTACK_LONG`：弦 5 種は 2.4 秒の音で測り、基準を 1.2〜2.0 秒、補正の長さを 1.4 秒にする（上限 8 dB）。
    * `build_vsco.XF_ZONES_STRINGS`：弦は CC1 60→84 で強い段に切り替える（mf 以上は強い段だけ）。
    * `build_vsco.measure_attack` / `render.render_sfizz_lanes`：VSCO の弦の持続音も、BBC と同じく音高ごとに膨らみを測り、レーンごとに描いたあと音ごとに補正する（CC1 96 で −1 dB まで、バイオリン 350〜515 → 105 ms）。
  * 結果（a12t1）：VSCO の弦 81〜114 ms、BBC の弦 335〜340 ms、弦全体 117〜203 ms（a11t2 248〜263）、金管 83〜91 ms、ミックス全体 207〜290 ms（参考に近づいた）。
* **テンポ**（`build_midi.REF_TEMPO_SCALE`）：小節ごとのテンポを、全体の長さがこちらに近い 3 つの録音（ref1 / ref2 / ref4：1〜41 小節が 139.5 / 139.6 / 138.6 秒）の中央値へ半分だけ近づける。小節の中の形（`TEMPO_ANCHORS`）は残し、小節の中心どうしの間で補間する。
  * 参考は、フレーズの終わりでこちらより大きく息をつく（8 小節 48.8 bpm、こちら 56.4。10 小節 50.6 / 57.0。16 小節 52.4 / 57.7。31 小節 50.6 / 56.6）。
  * 間奏の Tempo I へは徐々に戻る（20 小節 49.8 / 59.5）。
  * 最後の ritenuto は大きく広げる（40 小節 31.6 / 43.2）。
  * → 1〜41 小節は 137.6 → 140.0 秒（参考 3 つは 139.2〜139.8 秒）。20 小節 56.2 bpm、40 小節 38.7 bpm。`JERUSALEM_REF_TEMPO=0` で切れる。
* **フルート・高い木管**：a11t2 のフルートは、全員で鳴る部分でミックスに対して −11.5〜−13.4 LU、1〜4 kHz に占める割合は 10〜16 %。
  * VSCO Fl +3.5 dB、BBC Fl +2 dB、Ob +2 / +1 dB。
  * Fl に 2.5 kHz +2 dB と 8 kHz の棚 +1.5 dB、Ob に 2 kHz +1.5 dB。
  * Fl のホール残響を 0.78 → 0.6（`SOURCE_HALL_SCALE`）。
  * 「Countenance Divine」の Fl 1（1 オクターブ上）は −3 → −1 dB、旋律の Cl 1 は +2.5 dB。
  * 結果（a12t2）：Fl は各部分で +2.2〜2.7 LU（イントロ −11.0、Countenance −7.0、間奏 −9.0、2 番 −9.3、ff −10.4）。1〜4 kHz の割合は 15〜24 %。Countenance は Cl −6.8、Fl −7.0、Ob −9.0 LU。
* 全体（a12t2）：−16.0 LUFS、LRA 7.5 LU（a11t2 8.4）、−1.7 dBTP、クリップなし、144.1 秒。
* 試聴：`renders/listen/A12_strings_on_time_flutes_ref_tempo.mp3`、楽器ごと：`A12_stems/`。

## 25. 合奏をそろえ、フレーズの抑揚を本物から写す（A13）

聴いた感想（A12）：「かなり良くなったが、演奏技術的なところがまだ下手に聞こえる」。打ち込みが下手に聞こえる典型的な原因 3 つを測った。

1. **縦（合奏のそろい）**（`scripts/onsets.py`）：各ジョブで、MIDI の音の頭に対して実際に聞こえる立ち上がり（200〜4000 Hz のスペクトルフラックスの山、−60〜+120 ms）のずれを測る。
   * a12t1 の中央値：
     * 遅い：VPO3 のコントラバス +60、オルガン +45、BBC のチェロ +44、VSCO のクラリネット +36〜42、テューバ +36 ms。
     * 早い：トランペット −5、BBC の第 1 バイオリン −25 ms。
   * セクションの間で約 85 ms ずれていた。BBC のホルンと弦は音ごとのばらつきも大きい（四分位範囲 70〜127 ms。サンプル自体の音量の揺れで、測定が乱れている分もある）。
   * → `mix.ENSEMBLE_ALIGN`：ジョブごとに、中央値が音の頭から `ENSEMBLE_TARGET_MS` = 10 ms 後に来るようにずらす（−40〜+80 ms）。鳴り出しの遅い楽器を早めに弾くのと同じ。結果は全セクションで中央値 +10 ms。
2. **音のつなぎ**：旋律の音が変わる瞬間の 200〜2000 Hz の落ち込みは、a12t1 が −1.9 dB、参考が −2.9〜−4.4 dB。ぶつ切りではなく、むしろなめらかすぎる側なので、今回は変えない。
3. **フレーズの抑揚**：拍ごとのラウドネスを、4 小節の移動平均に対して比べる（`reference.py` の時間合わせを使う）。
   * 参考の録音どうしは拍ごとの形がよく一致する。歌のない間奏でも r = 0.76〜0.93、標準偏差は約 2 dB。
   * a12t1 は平らで（1 番 1.4、2 番 0.8 dB）、形も違った（間奏 r = 0.15〜0.43、1 番 0.21〜0.42）。
   * → `build_midi.REF_DYNAMICS`：拍ごとに、（ref1 / ref2 / ref4 / ref5 の中央値 − こちら）の 60 % を、全パートの強弱に足す（±3 dB）。4 小節より大きな流れ（セクションのバランス）はそのまま。
     a13t1 のあと、残りの差の 60 % をもう一度足す（合計 ±4 dB）。`JERUSALEM_REF_DYNAMICS=0` で切れる。
   * 結果（a13t2、参考との相関）：
     * イントロ 0.91〜0.97、1 番 0.83〜0.92、間奏 0.78〜0.86、2 番 0.88〜0.94。
     * 写すのに使っていない ref3（Peter Breiner）とも、1 番 0.27 → 0.50、2 番 0.60 → 0.69、間奏 −0.09 → 0.27 と上がった。
     * 抑揚の深さ：1 番 1.9 dB（参考 2.8）、2 番 1.3（1.9）、間奏 1.6（2.2）。残りは合唱の発音による分とみなした。
* 全体（a13t2）：−16.0 LUFS、LRA 7.6 LU、−2.4 dBTP、クリップなし。
* まだやっていないこと：
  * 拍の中の細かなタイミング（拍ごとの伸び縮み）。時間合わせの精度（0.1 秒）が足りないので、測っていない。
  * 音ごとのばらつき（BBC のホルンと弦）。
* 試聴：`renders/listen/A13_ensemble_together_ref_phrasing.mp3`、楽器ごと：`A13_stems/`。

## 26. 弦の息継ぎとスラー、A12 から細くなった弦の音色（A14）

聴いた感想（A13）：「かなり良くなった。ただ弦が少し安っぽくなった気がする（変えてない？）」「弦のスラーと息継ぎの場所がとても重要。元の楽譜と演奏例をよく調べて調整を」。

* **弦の音色**（A12・A13 で変えていた）：A11 との比較（ミックスの中の VSCO の弦 Vn / Va / Vc）。
  * A13：200 Hz 以下（200〜1000 Hz に対して）−5.4 → −6.3 dB、中心周波数 647 → 668 Hz、出だしの 3〜8 kHz の跳ね −2.0 → +1.8 dB。
  * BBC の弦は、跳ね +0.8 → +2.0 dB。
  * 原因は 2 つ。強い段だけを mf で鳴らして（細く硬い）、立ち上がりの補正が弓の当たり（最初の数十 ms）まで最大 8 dB 持ち上げていた。
  * 対処：
    * `build_vsco.XF_ZONES_STRINGS` を A11 と同じ（72→100）に戻す。
    * 膨らみの補正は mf（CC1 90）で測り直し、上限 6 dB（`ATTACK_MAX_DB`）。最初の 60 ms は持ち上げない（`ATTACK_RAMP_S`、BBC の弦も `bbc.ATTACK_LONG_RAMP_S`）。
    * VSCO の Vn / Va の EQ：2.5〜2.8 kHz −1〜1.5 dB、7 kHz 以上 −1 dB、200 Hz 付近 +0.5 dB。
  * 結果（a14t4）：中心周波数 652 Hz（A11 647）、跳ね −0.1 dB、200 Hz 以下 −5.9 dB（A11 −5.4）。BBC の弦の跳ねは +1.5 dB。
    弦が −1 dB に届くまで 149〜198 ms（A13 126〜152、参考のミックス全体 243〜605）。バイオリンの補正後は 180〜290 ms。
* **スラー**：書き起こしで「UNSURE」にしていた弦の箇所を、300 dpi の楽譜で見直した。
  10 小節目の Vn II のスラーは、8 分音符の組の手前で終わる（2 音だけ。8 分音符は新しい弓）→ 書き起こしを修正。9〜10 小節の Vn I / Va と、17〜20 小節の弦（f のアクセント、テヌート、poco rit. のスラー）は書き起こしと一致。
  スラーの鳴らし方は今までどおり。スラーの中は 70 ms 重ね、弓を返す所は 35 ms あける。
* **息継ぎ**（`build_midi.BREATHS`）：
  * 歌のパートの各行の終わり（長い音のあと、次の行の弱起が続く所）と、イントロ・間奏の Vn I の同じ形の所、合わせて 25 か所をフレーズの終わりとした。
  * 参考の演奏はそこで 200〜2000 Hz が中央値 4.7〜5.7 dB 落ちる（ref1 / 2 / 4 / 5）。いくつかの録音では、「time」「green」「Shine forth」の前後や Allargando の前で、50〜170 ms のほぼ無音のすき間がある。
  * こちらはフレーズの終わりも、ほかの弓の返しと同じ 35 ms 扱いで、落ち込みは 3.1 dB だった。
  * → フレーズの終わりで次の音へ動くパートは、0.15 秒前に音を離す。2 つ以上の録音が 7 dB 以上落ちる 8 か所（5.5、6.67、14.5、15.5、29.5、33.5、35.5、37.5 小節）は 0.22 秒。BBC の重ねもそこではやめる。`JERUSALEM_BREATHS=0` で切れる。
  * 結果：落ち込みの中央値 5.8 dB（参考 5.2〜5.6）。
* 抑揚（参考との相関）：イントロ 0.89〜0.98、1 番 0.81〜0.91、間奏 0.77〜0.88、2 番 0.89〜0.93。
  抑揚の深さ：1 番 2.1 dB、間奏 1.8、2 番 1.4（A13 1.9 / 1.6 / 1.3）。
* 全体（a14t4）：−16.0 LUFS、LRA 7.5 LU、−3.0 dBTP、クリップなし。
* 試聴：`renders/listen/A14_breaths_warmer_strings.mp3`、楽器ごと：`A14_stems/`。

## 27. 目立たない息継ぎ、連続した強弱、本物にさらに寄せる（A15）

聴いた感想（A14）：「息継ぎがあからさますぎる。もっとわかりにくくていい。全員で一気に止めるのは変」「強弱をいっぺんに付けすぎ。もっと連続性を」「元の演奏データをもっと再現することを意識して」。

* **息継ぎ**（`build_midi.phrase_tune` / `TUNE_AT` / `BREATH_SCALE`）：フレーズの終わりで止めるのは、その終わりの音を旋律と同じ音名で弾いているパート（旋律と、それを重ねているパート）だけ。
  長さは A14 の 0.65 倍（0.10 秒、深い所は 0.14 秒）。和声のパートは普段の弓の返し（35 ms）のまま。
  フレーズの終わりの落ち込みは 3.3 dB（A13 3.1、A14 5.8、合唱入りの参考 5.2〜5.6）。
* **強弱の連続性**：
  * A13・A14 の拍ごとの補正（`REF_DYNAMICS`）は、拍の中心どうしを折れ線で結ぶもので、全パートが同時に動いていた。これをやめ、連続した曲線（`analysis/ref_level_edit.json`、1/4 拍ごと）にする。
    曲線は、A14 の補正に（ref1 / 2 / 4 / 5 の中央値 − a14t4）の 60 % を加え、約 1.5 拍の Hann 窓でならしたもの。今回は 4 小節より大きな流れも含める（±5 dB）。
  * 旋律が抑揚を先導し、伴奏はゆるやかについていく：Vn I、Fl、Ob、Cl、Tp、Hn 1・2 は 1.0 倍、ほかは 0.6 倍（`REF_LEVEL_LEAD`）。
  * 強弱記号の切り替わりのならしを、1/16 拍 × 9（0.56 拍）から × 17（約 1 拍）にした。
* **テンポ**（`REF_TEMPO_SCALE`）：参考 3 つの中央値に、50 % から 80 % まで寄せる。1〜41 小節は 141.7 秒（参考 139.2〜139.8）。
* 結果（a15t1、ref1 / 2 / 4 / 5 の中央値との比較）：
  * 1/4 拍ごとの音量の流れ：相関 0.90、ずれ 2.15 dB（a14t4 0.83 / 2.61）。各録音とは 0.79〜0.89。写すのに使っていない ref3 とも 0.74。
  * 小節ごとの音量：相関 0.95、ずれ 1.0 dB（a14t4 0.87 / 1.7）。イントロ 1〜3 小節は −1.8 / −0.5 / −0.4 dB（a14t4 −0.4 / +1.1 / +1.3、参考 −3.9 / −3.4 / −2.4）。
  * 小節ごとのテンポ：相関 0.97、ずれ 1.5 bpm（a14t4 0.95 / 1.9）。
  * 拍あたりの変化の中央値：1.17 dB（参考 1.6〜2.0。合唱の発音の分を含む）。
* 全体：−16.0 LUFS、LRA 8.4 LU、−2.1 dBTP、クリップなし、145.9 秒。
* 試聴：`renders/listen/A15_subtle_breaths_continuous_dynamics.mp3`、楽器ごと：`A15_stems/`。

## 28. コンサートホールの響き（A16、`scripts/hall.py`）

聴いた感想（A15）：「ホールでの演奏感がもう少し欲しい。反響のようなものを作れる？」。

* これまで：ステムを、汎用の計算リバーブ（zita）3 つ（前・中・後ろの区画）と、短い初期反射に送っていた。ホールの形、楽器の位置、マイクの位置は考えていなかった。
  a15t1 の最後の和音のあとの残響時間（T20 × 3）：125 / 250 / 500 / 1k / 2k / 4k Hz で 1.73 / 1.76 / 2.32 / 2.19 / 1.51 / 1.05 秒。中音域が長く、低音域が短い。
  RPO の 2 つの録音（ref4 / ref5）は 1.88〜2.04 / 1.70〜2.09 / 1.30〜1.59 / 1.39〜1.53 / 1.44〜1.55 / 1.00〜1.02 秒（ref1 / ref2 は拍手などで測れず）。
* **`hall.py`**：縦 40 m × 横 28 m × 高さ 17 m の箱型のホールを考え、ステムごとに、舞台上の席の位置（`POS`）から客席側のマイク 2 本（`MICS`）までのステレオのインパルス応答を合成する。マイクは 1.2 m 間隔、舞台の壁から 15 m、高さ 4 m。
  * 初めのほうの反射：6 面の壁の鏡像音源を 3 回反射まで。直接音に対する遅れと 1/r、壁の反射率、反射が増えるほど暗くする。床は反射率 0.55（3 ms 後の床の反射がくし形フィルターになるため）。直接音そのものは入れない（ドライのステムが直接音）。
  * 後ろの残響：マイクごとに無相関な雑音を、オクターブ帯ごとの RT60（63 Hz〜8 kHz で 2.9 → 1.1 秒）で減衰させる。初めのほうの反射の下から立ち上げる。
    量は (距離 / 臨界距離 8 m)^`DEPTH_EXP` で決まる。奥の楽器ほど多い（物理的には 2 乗だが、a16t3 で木管・金管・ティンパニが +6〜+8 dB と響きすぎたので 1 乗）。
  * 配分の調整：
    * a16t1 は初めのほうの反射が強く、後ろの残響が弱かった（和音のあと 0.6 / 1.0 秒で −29 / −40 dB。RPO は −22〜−25 / −33〜−35）。
    * → `EARLY_GAIN` 0.35、`TAIL_GAIN` 2.8、RT60 を約 2 割長くした。
* **ミックス**（`mix.HALL_MODE = "conv"`）：区画ごとのリバーブの代わりに、ステムごとに `hall.apply` を通す。
  * 全体の量は `HALL_WET_DB` = −17 dB。
  * ステムの送り量は、そのセクションの標準に対する比だけを残す。BBC / VCSL・Bureå は録音に響きが入っているので少なめ、フルートは近め。前に木管・ティンパニの送りを多くしていた分は、距離で決まるようになった。
  * 残響の低音カットは 180 → 60 Hz（ホールの低音の響きを残す）。
  * マスターに、ゆるい傾きの EQ（`HALL_MASTER_EQ`）：150 Hz −2 dB、6 kHz 以上 −1.5 dB。
* 結果（a16t5）：
  * 残響時間：125 / 250 / 500 / 1k / 2k / 4k Hz で 2.13 / 1.90 / 1.57 / 1.56 / 1.37 / 1.11 秒（a16t4）。残響の左右の相関は 0.34（RPO 0.08〜0.39）。
  * 響きの量（wet / dry）：Vn I −6.8 → −4.9、Vc −11.4 → −3.6、Fl −7.6 → −5.8、Cl −6.3 → −1.6、Hn −8.4 → −5.0、Tp −9.8 → −5.9、Timp −10.3 → −1.5、オルガン −8.9 → −7.2 dB。前は控えめに、奥ほど多い。
  * 曲全体の 100〜200 Hz（200〜1000 Hz に対して）：−4.8 → −6.1 dB（RPO −7.7〜−8.1）。
  * 全体：−16.0 LUFS、LRA 9.0 LU、−2.5 dBTP、クリップなし、左右の相関 0.49（a15t1 0.62）。
* 試聴：`renders/listen/A16_concert_hall.mp3`、楽器ごと：`A16_stems/`（残響込み）。

## 29. 音源の組み合わせを比べる（A17、SSO Discover、`JERUSALEM_COMBO`）

聴いた感想（A15）：「SSO などいろいろよい音源がありそうなので、いろいろ組み合わせて、どれがいいか試したい」。

* **SSO Discover の描画**（`scripts/sso.py`、別セッション「Kontakt版 Spitfire SSO Discover の自動描画検証」が作成。詳細は `research/kontakt_sso/REPORT.md` 8・9 節）：
  * Kontakt 8 Player を、ジョブごとに別のプロセス（`krun.sh`）で GUI なしで動かし、楽器ごとの状態（`libraries/SSO_states/`、Kontakt 自身が保存した暗号化 state。ライセンスとこの Mac の認証に結びつくので、リポジトリには入れない）を読み込む。
  * 奏法はキースイッチを t = 0 に入れて選ぶ。
  * 持続音：CC1 で強弱の段のクロスフェードと音量（0→127 で 12〜42 dB）、CC11 で残りの音量。`sso.level_to_cc` が、こちらの音量（dB re ff）を CC1 / CC11 の組にする。
  * 短い音・ティンパニ・ハープ：ベロシティで段と音量（`level_to_vel`）。
  * 1 ジョブ 5〜6 秒（そのうち約 4.5 秒は起動と読み込み）、1 プロセス約 1.4 GB。`render.py` は 4 本並列で回す。
  * 制限：ティンパニのロールがない（ティンパニは VSCO のまま）。コントラバスの立ち上がりが遅い（約 230 ms）。セクションのレガートと Violins 2 がない。ホルンは a2。
* **組み込み**：
  * `sources.SSO_PRESET` / `SSO_BASE` / `is_sso`。
  * `JERUSALEM_COMBO="str=sso+bbc,ww=vsco+bbc,br=sso,timp=vsco"` で、セクション（弦・木管・金管・ティンパニ）ごとに主の音源（vpo / bbc / vsco / sso）と、下に重ねる BBC（`+bbc`）を選ぶ。指定しなければ今までどおり（`SOURCE_SETS` / `VSCO_SETS` / `LAYER_SETS`）。
  * `build_midi`：SSO は BBC と同じく音量を dB で持ち回し（長い音の重ね、最後の音のしぼみ、同じ音の重なりの統合）、最後に `sources.level_points_to_sso` で CC1 / CC11 と短い音のベロシティに変換する（`Job.cc_extra`）。
  * `render.render_sso`：描画後、`sso.advance_ms` の分だけ前にずらす。`calibrate.py` も SSO を mf で測る。
  * `mix`：SSO のステムは EQ なし、エキサイターなし、ホールへの送りは 0.7 倍。金管の BBC の重ね用のステムを追加。
  * 不具合：BBC を SSO の下に重ねたとき、BBC 側に音量の流れを渡していなかった（CC11 = 100 のまま）。a17b / a17c の LRA が 4.3〜4.5 LU に縮み、重ねた BBC が 4〜5 dB 大きかった。→ 修正済み。
* **公平に比べるため**（`mix.py` の `JERUSALEM_FAMILY_GAIN`）：音源ごとに出る音量が違う。SSO の金管は BBC より 6〜9 dB 小さい（BBC の金管は強い所で最大 +5 dB 足していた）。木管のミックスの音量は「VSCO + BBC」前提だった。
  そこで、組み合わせごとに一度ミックスして、弦・木管・金管の比率（1 番、2 番、ff）を測り、A16（a16t5）との差の分だけ、セクション単位で音量を動かしてミックスし直す。
  そろえたあとの差は、全組み合わせで 0.0 dB。
* **組み合わせ**（ティンパニはすべて VSCO のロール。オルガン・ホール・イントロ・抑揚・テンポは A16 のまま）：

| 版 | 弦 | 木管 | 金管 | そろえた量（弦 / 木管 / 金管 dB） | LRA | 中心周波数 |
|---|---|---|---|---|---|---|
| A16（a16t5） | VSCO + BBC | VSCO + BBC | BBC | — | 9.0 | 669 Hz |
| A17a | SSO | SSO | SSO | −2.6 / +2.3 / +0.3 | 11.8 | 638 Hz |
| A17b | SSO + BBC | SSO + BBC | SSO + BBC | −1.9 / +0.1 / +1.8 | 10.0 | 664 Hz |
| A17c | SSO + BBC | VSCO + BBC | SSO | −2.0 / −2.6 / +4.6 | 10.0 | 634 Hz |
| A17d | VSCO + BBC | SSO | SSO | −5.0 / +3.5 / +1.5 | 11.5 | 659 Hz |

  * SSO の金管・木管は本物の強弱の段で鳴るので、強弱の幅（LRA）が広い。
  * 全体はどれも −16.0 LUFS 前後、クリップなし。
* 試聴：`renders/listen/A17a_SSO_all.mp3`、`A17b_SSO_plus_BBC_layers.mp3`、`A17c_SSO+BBC_strings_VSCO+BBC_winds_SSO_brass.mp3`、`A17d_VSCO+BBC_strings_SSO_winds_brass.mp3`（比べる相手は `A16_concert_hall.mp3`）。
* （比べた時点では、描画キャッシュは A17d の状態、`midi/` は組み合わせの指定なし = A16 だった。下の「選んだもの」以降は、どちらも A17b。）
* **選んだもの**（2026-11-28、聴いた感想）：「A17b がいちばん良い」。
  * `sources.COMBO_PRESETS`（a17a〜d）に名前をつけ、`COMBO_DEFAULT` で `vsco_bbclayer` の既定を **a17b** にした。`JERUSALEM_COMBO=none` で A16 の音源、`JERUSALEM_COMBO=a17c` などで他の組み合わせ。
  * そろえた量は `mix.COMBO_FAMILY_GAIN` に組み合わせごとに持つ（`JERUSALEM_FAMILY_GAIN` で上書き、`""` でなし）。
  * 既定のまま作り直したもの（a17b2）を、A17b と比べて確かめた：差は −92 dB（最大 0.00002）、時間のずれなし。同じ音になる。
* **ホールの響き**（「これはホールでの音響で想定されていますか？」）：
  * A17b には、A16 と同じ合成ホール（`hall.py`、舞台上の席ごとの応答、`HALL_WET_DB` −17）がかかっている。
  * SSO は AIR Lyndhurst Hall（ロンドン）で、BBC SO は Maida Vale Studio 1 で録音されたサンプルで、それぞれの部屋の響きを含む。そのため SSO のステムのホールへの送りは 0.7 倍（約 −3 dB）、BBC も BBC 用の倍率で控えめにしてある。
  * 最後の和音を切ったあとの響き（広帯域、切る直前の音量との差）：

| | 0.3 s | 0.6 s | 1.0 s | 1.5 s |
|---|---|---|---|---|
| A16（a16t5） | −15.6 | −22.6 | −33.1 | −49.5 |
| A17b | −16.1 | −23.2 | −32.3 | −48.6 |
| 本物（ref3〜5） | −15.2〜−17.9 | −21.3〜−25.9 | −28.2〜−37.2 | −33.9〜−44.6 |

  * 残響時間（オクターブごと、T20 × 3）：A17b は 125 Hz 2.75 s、250 Hz 2.05、500 Hz 1.77、1 kHz 1.62、2 kHz 1.54、4 kHz 1.24。本物（ref4 / ref5）は 125 Hz 1.9〜2.0、500 Hz 1.3〜1.6、1 kHz 1.4〜1.5。A16 は 125 Hz 2.25 s。
  * 切ってから 1 秒までの響きの量は本物の範囲内。1.5 秒の時点では本物より 4〜15 dB 小さい（本物の録音には客席や会場の雑音も入っているので、差の一部はそれかもしれない）。
  * 低音（125 Hz）だけ、SSO の部屋の響きと合成ホールが重なって、本物より 0.7〜0.8 s 長い。

## 30. 低音の重厚感と、盛り上がりでの高音の存在感（A18）

聴いた感想（A17b）：「低音の重厚感と、高音のたまにある存在感が、まだ若干弱い」。

* **測ったこと**（`reference.py a17b` の拍の対応を使い、区間ごとのオクターブ帯域を 250〜2000 Hz に対する比で、本物 5 つの中央値と比べた。合唱の入る録音が多いので、歌のない小節（1〜3、21〜22、40〜41）を主に見る）：
  * 125 Hz（チェロ・コントラバス・低音金管の胴鳴り）：歌のない小節で本物より 1〜4 dB 少ない。A16 用に入れたマスターの 150 Hz −2 dB（A16 は本物より 100〜200 Hz が約 3 dB 多かった）が、SSO では効きすぎていた。
  * 45 Hz より下：本物は最後の盛り上がり（40〜41 小節）で −11〜−26 dB に増える（前奏は −32〜−36）。A17b は −44 dB のまま。オルガンのペダルは低音の線と同じ高さ（D2 73 Hz）で、それより下が鳴っていなかった。
    （8192 点の FFT では 45〜60 Hz の漏れで 22〜44 Hz が 10 dB 以上多く見えた。32768 点で測り直してある。）
  * 6 kHz より上：弱い所（1 番）は本物と同じ。強い所は本物より 5〜8 dB（2 番の ff）、10〜16 dB（最後）少ない。
    * SSO のバイオリンは A16 の VSCO より 4 dB 暗い（強い小節の 6〜16 kHz、自分の 250〜2000 Hz に対して −31.6 / −27.3 dB）。
    * BBC Discover は強弱で音色が変わらない。
    * A17b の金管は主が SSO なので、BBC の金管に付けていた強弱に応じた明るさ（`BRASS_DYN_BRIGHT`）が外れていた（BBC の重ねは `*_BBC`）。
  * ミックス全体の自動補正（`match_eq`）は、低域（31.5〜160 Hz）と高域（4 kHz 以上）で上限の +4 dB に張りついていた。
* **低音**：
  * `mix.COMBO_HALL_MASTER_EQ`：a17b ではマスターの 150 Hz −2 dB をやめる（6 kHz の −1.5 dB は残す）。
  * `organ.py`：ペダルに Bureå の Subbas 16' を 1 オクターブ下で足す（`org_burea_sub_ped`、`shift=-12`：鍵盤 = 低音の音、D1 37 Hz で鳴る）。いちばん強い所だけ（ペダルの音量曲線で mf より +5.5〜+7 dB、`reg`）で入る。オルガン奏者がフル・オルガンで最も低いストップを足すのと同じ。閉管なので、VCSL の 16' とも Basun ともうならない。
  * 音量は、a18t1（ペダルに対して −3 dB）で 40〜41 小節の 45 Hz 以下が −44 → −31 dB。そこで +3 dB にし、本物の範囲の下の端（約 −25 dB）に置いた。
    本物のこの帯域には、音程のない低い響き（打楽器や会場の音）も入っているので、それ以上は足していない。
* **高音**（`mix.SSO_DYN_BRIGHT`、`climax_curve`）：
  * a18t1：パートごとの音量で明るくした（`dynamic_brightness`、上位 15 dB）。強い所は −5.1 / −8.0 → −3.7 / −5.2 dB（8 / 16 kHz、本物との差）。ただし 1 番も明るくなった（+1.6 / −0.7 → +3.3 / +2.2）。
  * a18t2（上位 9 dB だけ）も同じだった。パート自身のいちばん強い所が、曲の山場とは限らないため（フルートは 1 番の「Countenance Divine」、金管は前奏）。
  * a18t3：オーケストラ全体の音量で明るさを決める。全体の 0.4 秒ごとの音量の p95 で 1、その 6 dB 下で 0（`CLIMAX_RANGE_DB`）。その曲線に合わせて、次のパートの fc より上を最大 +max_db 持ち上げる。
    * 弦：Vn I +8、Vn II +7、Va +4（BBC の重ねは +7 / +6 / +4）
    * フルート：+5（BBC +4）
    * BBC の金管の重ね：+3.5〜+6
* **結果**（a18t3、本物との差、8 / 16 kHz）：

| 区間 | A17b | A18 |
|---|---|---|
| 1 番（9〜16） | +1.5 / −1.0 | +1.4 / −0.9 |
| 2 番の ff | −5.0 / −8.0 | −2.9 / −3.9 |
| 最後（40〜41） | −10.1 / −16.1 | −7.0 / −11.2 |
| 間奏（21〜22） | −4.2 / −6.0 | −3.2 / −3.7 |
| 前奏（1〜3） | +2.3 / +0.6 | +3.0 / +2.5 |

  * 125 Hz：歌のない小節で −3.4〜+0.1 → −1.5〜+1.6 dB。
  * 45 Hz 以下：最後で −33.2 → −13.3、2 番の ff で −19.3 → −6.1 dB（本物の中央値との差）。
  * 全体：−16.0 LUFS、LRA 10.0 → 9.8 LU、ピーク −1.9 dBFS、リミッターは働いていない。セクションの比率は A16 と同じまま（差 0.1 dB 以内）。ホールの響きの減り方も変わらない。
* 試聴：`renders/listen/A18_low_weight_high_presence.mp3`（比べる相手は `A17b_SSO_plus_BBC_layers.mp3`）。

## 31. オーケストラの色彩を足す（A19、`scripts/colour.py`）

聴いた感想（A18）：「最後の和音にシンバルを入れるなど、適切な部分に、オーケストラで出てくるいろいろな楽器も入れてみて」。

Parry の楽譜にはない楽器を、編曲として加えた（A5 のオルガン・チューバと同じ扱い。Elgar の 1922 年の編曲もオルガン・チューバ・金管・ハープを足している）。音を決める材料は、楽譜そのものの和音と山場だけ。

| 楽器 | 音源 | 入る所 |
|---|---|---|
| ピッコロ | SSO Discover | 最後の節（35 小節 2.5 拍〜終わり）。Fl 1 の旋律を 1 オクターブ上で重ねる。D7 より上は Fl 1 と同じ高さ（SSO のピッコロは D7 より上が鳴らない：a19t1 で 100 以上が −43〜−91 dB） |
| ハープ | SSO Discover | 1 番（5〜16 小節）：小節の頭と、和音が変わる拍ごとにアルペジオ。和音は、その拍で旋律以外のパートが鳴らしている音から組む（小節の頭は低音＋上 4 音、ほかの拍は上 3 音だけで 3 dB 小さく）。間奏の終わり（23 小節 1→2 拍）に D 長調のグリッサンド（D3→D6）。山場（36.1、41.1）に大きな和音 |
| サスペンデッドシンバル | VSCO 2 CE | クレッシェンドのロールを、3.1（前奏の ff）、17.1（「And was Jerusalem」の f）、22.1（間奏の ff）、36.1（「Till we have built」の ff）、41.1（最後）の拍の頭で最大になるように置く。最後は Long（7.2 秒、ティンパニのロールと一緒に 39 小節から） |
| 合わせシンバル・大太鼓・トライアングル | VSCO 2 CE | 36.1 と 41.1 |
| タムタム | VSCO 2 CE | 41.1（弱く、最後の和音の下に） |
| チューブラーベル | VSCO 2 CE | 41.1 に D5 と A4（最後の和音は D 長調。36.1 は E 短調なので鐘は入れない） |

* 打楽器は、VSCO 2 CE のサンプルを 2 つの小さな SFZ（`libraries/VSCO_custom/vsco_perc.sfz`、`vsco_bells.sfz`、ビルドのたびに `colour.write_sfz` が書く）で鳴らす。強さの段はベロシティで選ぶ。
* 最後の和音の切りで鳴っているものは、オーケストラと一緒に止める（シンバル 1.2 秒、タムタム 2 秒、鐘 2.5 秒の減衰。A20 で変更：32 節）。
* サスペンデッドシンバルの山の位置：Short は、a19t2 で拍の頭より 0.1 秒早く最大になった → 1.53 → 1.43 秒に直した（a19t3 で ±5 ms）。
* ミックス：新しいステム Piccolo（フルートの隣）、Harp（第 1 バイオリンの後ろ、左）、Percussion（ティンパニの隣）。`hall.POS` も同じ位置。ステムの音量はどれも 0 dB のまま。
* `JERUSALEM_COLOUR=0` で、これらを入れない A18 の編成に戻る。
* **測った結果**（a19t3）：
  * 各ステムの、ミックス全体に対する音量：
    * ハープ：1 番で −13.2 LU（ビオラ −14.2 と同じくらい）、間奏で −10.5 LU（グリッサンド）。
    * ピッコロ：最後の節で −16.2 LU（フルート −15.6）。
    * 打楽器：36.1 から 1.5 秒で −16.9 LU（6〜16 kHz の 81 % を占める）。41.1 から 2.5 秒で −11.8 LU（58 %）。
  * 最後（40〜41 小節）の 8 / 16 kHz の、本物との差：−7.0 / −11.2 → −5.8 / −6.4 dB。
  * 全体：−16.0 LUFS、LRA 9.8 → 9.6 LU、ピーク −1.9 dBFS。弦・木管・金管の比率は A16 と同じまま。
* 試聴：`renders/listen/A19_orchestral_colours.mp3`（比べる相手は `A18_low_weight_high_presence.mp3`）。

## 32. シンバルの余韻、「Countenance Divine」のホルン、弦の高音（A20、A20b）

聴いた感想（A19）：「弦は何を使ってる？ ちょっと安っぽくない？」「追加した楽器のうち、BBC のように元からホールで録っていないものはホール化している？」「シンバルの響きが『パン』という感じで余韻がない」「『And did the Countenance Divine』の所などは、もっとホルンで旋律を支えてもいい。今ホルンはどうなっている？」

* **ホール化**：すべてのステムに `hall.py` のホールの響きを付けている。部屋の響きが録音に入っている音源は、送りを減らしている（BBC SO 0.5 倍、SSO 0.7 倍、実在のオルガン）。VSCO 2 CE（打楽器を含む）は減らさない。打楽器はティンパニの隣（ステージ奥）で、響き / 直接音 −1.0 dB（a19t3）。
* **シンバル**：
  * 原因 1：VSCO の合わせシンバル（cymbal-crash1）は、5〜16 kHz が叩いてから 1 秒で −35 dB、2 秒で −52 dB（マレットで叩くサスペンデッドシンバル susCymb1-hit は −13 / −24 dB）。
  * 原因 2：36.1 では 4 秒で音を止めていた（ロールもピークの 3 秒後）。ホールの 8 kHz の残響は 1.1 秒しかないので、響きでも補えない。
  * 結果（a19t3）：打楽器の 5〜16 kHz は、36.1 から 1 / 2 秒でミックス全体の 5〜16 kHz より 12.4 / 20.3 dB 下で、オーケストラに埋もれていた。
  * 直したこと（`colour.py`）：
    * 合わせシンバルのたびに、マレットのサスペンデッドシンバル（2 人目の奏者）を重ねる（`RING`、fff の段、+6 dB）。
    * 叩く楽器は止めずに鳴らしきる（l.v.、9 秒）。ロールはピークから 7 秒。
    * 最後の和音の切りでは、ゆっくり止める（シンバル 3〜3.5 秒、トライアングル 2.5 秒、大太鼓 1.5 秒、タムタム 5 秒、鐘 4 秒）。
  * 結果（a20t2）：ミックス全体の 5〜16 kHz に対する打楽器の 5〜16 kHz。
    * 36.1：1 / 2 / 3 秒後に −1.6 / −6.9 / −16.7 dB（a19t3 −12.4 / −20.3 / −29.5）。
    * 41.1：−1.9 / −8.9 / −20.8 dB（−6.7 / −16.0 / −29.6）。
    * a20t1（重ねたシンバルが録音のままの音量、36.1 は f の段）では −9.5 / −17.8 dB で、足りなかった。
* **ホルン**：
  * Parry の楽譜：12〜16 小節（「And did the Countenance Divine / Shine forth upon our clouded hills」）では、Hn 1 は p の内声で旋律ではない。Hn 2 は数音だけ、Hn 3・4 は休み。旋律は Cl 1 と、A11 で足した Ob 1（同度）・Fl 1（1 オクターブ上）。
  * こちらの編曲でホルンが旋律を吹くのは、ほかの 3 か所（Hn 1）：
    * 前奏：トランペットの 1 オクターブ下。
    * 16 小節 2.5 拍〜20 小節（「And was Jerusalem builded here」）。
    * 22 小節 2.5 拍〜最後。
  * 直したこと：12 小節 2.5 拍〜16 小節 2.5 拍で、Hn 3 が旋律を同度で重ねる（E4〜D5、`build_midi.WIND_DOUBLINGS`）。強弱は Cl 1 に従う。Hn 1 は Parry の内声のまま。ハープの和音を組むとき、この区間の Hn 3 は旋律として除く（`colour.MELODY_SPANS`）。
  * 音量（12.2.5〜16.2.5、ミックス全体に対して）：
    * a20t1（+3 dB）：Hn −5.0 LU、Cl −8.0 LU。ホルンが主役になった。
    * a20t2（−1.5 dB）：Hn −6.6、Cl −7.4、Fl −7.1、Ob −11.4 LU（a19t3：Hn −11.3、Cl −6.7）。
  * 区間の音量は −18.9 → −18.2 LUFS。1 番（8〜16.5 小節）の金管の比率は +4.5 dB。2 番と最後は変わらない。
* **弦**（A17b）：
  * 音源：SSO Discover の Violins / Violas / Celli / Basses（持続音と短い音）の下に、BBC SO Discover の Violins 1 / Violins 2 / Violas / Celli / Basses を重ねている。
  * どちらも無料の Discover 版。セクションのレガートがない（音のつながりは重ねと立ち上がりの制御で作っている）。強弱の段と繰り返しの変化が少なく、マイクの位置は 1 つに決まっている。SSO には Violins 2 がないので、Vn II も Vn I と同じ音（同じ音高で重なるのは 4 秒だけ）。
  * こちら側の要因になりうるもの：A18 の山場の明るさ（`SSO_DYN_BRIGHT`）。36〜41 小節の Vn I の 8〜16 kHz（250〜2000 Hz に対して）は −29.0 dB（A17b −35.3、A16 の VSCO −33.7）。弓の擦れの帯域なので、硬く薄く聞こえうる。
  * **A20b**：弦の分だけ半分にした版（`JERUSALEM_STR_BRIGHT=0.5`、`mix.STR_BRIGHT_SCALE`）。36〜41 小節の Vn I は 4〜8 / 8〜16 kHz で −21.5 / −32.5 dB（A20 −19.5 / −29.0）。山場の高音の一部は、シンバルとピッコロが受け持つ。既定は 1（A20）のまま。
  * 本物のレガートを持つ無料の弦は Muse Strings（Muse Sounds、MuseScore で描画する仕組みは `muse.py` にある）。ただ、この Mac には空のフォルダしかない。Muse Hub のサインイン先 auth.musehub.com は、2026-11-28 にも別の名前（`*.azurewebsites.net`）の証明書を返し、使えないまま（13.1 節）。
* 全体：
  * a20t2：−16.0 LUFS、LRA 9.5 LU、ピーク −1.4 dBTP。
  * a20t2b：−16.0 LUFS、LRA 9.6 LU、ピーク −1.4 dBTP。
* 試聴：`renders/listen/A20_cymbal_ring_horn_tune.mp3`、`A20b_softer_violin_top.mp3`（比べる相手は `A19_orchestral_colours.mp3`）。

## 33. レガートのない音源でレガートにする、打楽器の響き、ホルンを 1 オクターブ下に（A21、A21g）

聴いた感想（A20）：「やはりレガートがないのが気になる。レガートのない音源でもレガートにする方法はない？ 調べたり試行錯誤したりしてみて」「A20b もいいけど A20 でいいかな」「打楽器はもう少しホールの響きを強くしてもいい」「ホルンは 1 オクターブ下で大きな音でいけたりする？ ホルンだと変？」「最後の弦の『シ レ ソ ファ ミ ファー』の『ソ ファ ミ』にスタッカートがついている感じがするけど、もう少し弱めでいい。ちょっと目立っている」。

* 弦の高音の強調は A20 のまま（`JERUSALEM_STR_BRIGHT=1`）。

### 33.1 レガート（`build_midi.LEGATO_*`、`render.legato_gain` / `legato_mix` / `glide_lane`）

* 調べたこと：レガートの録音がない音源でレガートにするよくある方法は、スクリプトで次の音を「サンプルの途中から」鳴らし、前の音とクロスフェードするもの（HISE の「Synthetic Legato」：サンプル開始位置のずらし＋クロスフェード＋音程のグライド。Arctic Strings などの「Sample offset」）。SSO と BBC SO の Discover 版はプラグインの中に手を入れられないので、同じことを描画の外でやる。
* 今まで（A20）：スラーの中の次の音は、前の音に 70〜120 ms 重ねて鳴らすだけ。新しい音ごとに弓の立ち上がりが聞こえていた。
* A21 のやり方（弦だけ：SSO の主の音と BBC の重ね）：
  * スラーで前の音から続く音は、`LEGATO_PRE_S` = 0.45 秒早く、別の列（`render.split_lanes`）で鳴らし始める。つなぎ目までは音量 0 で、立ち上がりは聞こえない。
  * つなぎ目 T の前後（T − 30 ms〜T + 90 ms）で、前の音と等パワーのクロスフェードをする。前の音は T + 0.25 秒まで伸ばしておく。
  * つなぎ目では、前の音の 30〜120 ms 手前と新しい音の 0〜100 ms を比べ、新しい音の音量を前の音にそろえる（−2〜+4 dB）。この補正は 0.1 秒保ったあと、0.3 秒で戻す。
  * 描画後の前倒し（SSO 75 ms、BBC 80 ms）の分だけ、窓は列の音声の中で後ろにずらす。
  * `JERUSALEM_LEGATO=0` で A20 の鳴らし方に戻る。
* 試行錯誤：
  * a21t1（0.45 秒ではなく 0.25 秒前から）：隠した音がまだ育ちきっていなかった。SSO の長い音は 0.4〜0.5 秒で落ち着く。Vn I では、つなぎ目の直後に前の音より 2.6 dB 小さく、落ち込みの中央値は −5.4 dB（A20 −2.3）。→ 0.45 秒に延ばし、音量をそろえる処理を足した。
  * a21t2：BBC の重ねで、隠した音が丸ごと抜けることがあった（vn1 4 か所、vn2 14、vc 5）。どれも、ジョブで最初に描画する列だった。鳴らし直すと出るので、プラグインがディスクからの読み込みに追いついていない（先読み分を使い切ったところで無音になる）。→ 列ごとに、出だしの 0.5 秒より後で 15 dB 以上落ちる音を探し、あれば描画し直す（`render.dropouts`、最大 6 回）。a21t3 では起きなかった。A20 の描画にはなかった。
  * a21t3：sfizz でも、最後の和音の合わせシンバル（cym.1 の 41.1）が一度だけ無音になった。→ VSCO の SFZ（打楽器、鐘、`build_vsco` の包み）にサンプルを RAM に読み込む `hint_ram_based=1` を入れた。さらに、音の頭から 1 秒が無音なら描画し直す（`render.silent_notes`）。
* 結果（a21t5、つなぎ目ごとの中央値、A20 → A21）：
  * 新しい音の頭の 2〜8 kHz の跳ね（80 ms、その後の 150〜300 ms に対して）：
    * Vn I：+1.4 → +0.2 dB（BBC +1.0 → −0.1）。
    * Vn II：+1.4 → −0.1 dB（BBC +1.7 → +1.0）。
    * Va：+1.5 → −0.3 dB（BBC +3.1 → −1.3）。
    * Vc：+1.4 → −0.5 dB（BBC +3.9 → +0.3）。
    * Cb：BBC +2.0 → −0.8 dB。
  * 音量の落ち込み（20 ms の RMS、前後の平均に対して）：−2.9〜−5.1 dB。A20 は −1.9〜−8.4 dB。同じ測り方で、音が変わらない持続音の途中は −2.5〜−4.2 dB。
* **A21g**：つなぎ目で音程も滑らせる版（`JERUSALEM_LEGATO_GLIDE=0.35`、ポルタメント）。
  * 新しい音は、前の音の方向へ音程差の 35 % ずれた所から出て、クロスフェードの中（約 90 ms）で正しい音程に落ち着く。前の音は、消えながら同じだけ次の音の方へ動く。7 半音より大きい跳躍は滑らせない。
  * 時間で読み出し速度を変える再サンプリングで行う（Catmull-Rom 補間）。正弦波で、64 の音が 62.6 から出て、T + 90 ms で 64.00 になり、音量が一定であることを確かめた。
  * 列の音声は `_render_cache.nosync/legato_lanes/` に残すので、`render.py --relegato` で、プラグインを鳴らし直さずにつなぎ方だけ作り直せる。

### 33.2 そのほか

* **最後の「ソ ファ ミ」**（40 小節：Vn I の G5 テヌート、F#5・E5 の付点のあるスタッカートの 16 分音符。Fl・Picc も同じ）：
  * 40 小節はリテヌート（37〜50 bpm、16 分音符が約 0.4 秒）なのに、短い音のサンプルで鳴らしていた。前後の音より、Vn I で 4 dB、Fl で 7〜8 dB 大きかった。
  * → そこでの点はポルタート（持続音で少し離す、`RIT_PORTATO_BARS`）にし、Vn I・Fl・Picc の 3 音を −1.5 dB。
  * 結果：40.1 の和音に対して、Fl の F# +1.4 → −4.2 dB、E −0.9 → −6.8 dB、Vn I の F# −8.9 → −9.9 dB。
* **打楽器のホール**：ホールへの送りを、打楽器 +4 dB、ティンパニ +2 dB（`mix.HALL_SEND_DB`）。響き / 直接音は、打楽器 −1.6 → +2.2 dB、ティンパニ −1.5 → +0.5 dB。
* **ホルン**（「Countenance Divine」、12.2.5〜16.2.5）：
  * Hn 3 は同度ではなく 1 オクターブ下（E3〜D4、ホルンのいちばん豊かに鳴る中音域）で旋律を吹く。木管の同度と 1 オクターブ上の下に入る。
  * 音量は、SSO のホルンの CC1 / CC11 が上限（127）に達して、それ以上は大きくならなかった（+5.5 dB の持ち上げでも +3 dB と同じ −6.7 LU）。→ 描画後の音声にかける後ゲイン（`build_midi.POST_GAIN_EDITS`、`Job.gain_curve`）を足した。持ち上げ +3 dB、後ゲイン +5 dB。
  * 結果：Hn −4.6 LU、Cl −8.1、Fl −7.9、Ob −12.2 LU（a20t2：Hn −6.6、Cl −7.4）。区間の音量は −18.2 → −17.6 LUFS。
* 全体：
  * a21t5：−16.0 LUFS、LRA 9.4 LU、ピーク −1.3 dBTP。
  * a21t5g：−16.0 LUFS、LRA 9.5 LU、ピーク −1.3 dBTP。
  * A20 に対する楽器群の比率：2 番と最後は ±0.2 dB。1 番は、金管 +2.4 dB（ホルン）、弦と木管 −0.5 dB。
* 試聴：
  * `renders/listen/A21_legato_strings.mp3`、`A21g_legato_glide.mp3`。
  * `A21_legato_compare_bars4-12.mp3`：4 小節 3 拍〜12 小節（1 番の前半）を、A20 → A21 → A21g の順に並べたもの。
* 聴いた感想：「A21g 素晴らしいです」→ 音程のグライド 0.35 を既定にした（`render.LEGATO_GLIDE`）。

## 34. DTM でオーケストラを作るときの手法を調べ、まだ使えるものを試す（A22）

依頼：「実際に DTM でオーケストラを作成するときの tips など、さまざまな手法について一通り調べてみて、まだ適用できそうなものがあれば試行してみて」。

### 34.1 調べた手法と、この制作での状況

出典：Production Expert、Ask.Audio、Sonarworks、Soundfly（Flypaper）、Sound on Sound（Sampled Orchestra 連載）、Native Instruments のブログ、Orchestral Tools のヘルプ、VI-Control、Steinberg のフォーラム、Mix など（実践者の記事とフォーラムが中心で、決まった規範ではない）。

| 手法 | この制作 |
|---|---|
| 強弱は CC1（音色ごと変わる層のクロスフェード）、音量は CC11 | 済（SSO：`sso.level_to_cc`、BBC：CC11 と山場の明るさ） |
| 音の頭の遅れを前倒しで補正する（負のトラックディレイ） | 済（`bbc.advance_ms`、`sso.advance_ms`、`onsets.py` で揃え） |
| タイミングを人間らしくずらす。和音を少しずらし、パートごとに遅れの癖をつける | 済（`HUMAN`、和音の 4〜8 ms のずれ、2 番奏者は少し遅く ±4 cent） |
| テンポを揺らす（ルバート）、フレーズの終わりで広げる | 済（本物の演奏から写したテンポ、A12・A15） |
| 管は息継ぎを入れる | 済（`BREATHS`、A14・A15） |
| レガート：音を少し重ねる、クロスフェード、グライド | 弦は A21g。**木管・金管は今回（A22）** |
| 長い音を同じ音量のまま伸ばさない。フレーズの中で膨らませる | 済（本物の演奏から写した連続した強弱、スラーの中の膨らみ、0.21 Hz のゆらぎ） |
| 終わりの音を急に切らない。膨らませない | 済（最後の 0.6 秒で −5 dB 収める、リリース） |
| ビブラートを CC で動かす（長い音で後からかける、旋律は深く） | **試した → 使わない**（34.2） |
| 複数の音源を重ね、EQ でなじませる | 済（A17b：SSO＋BBC、ステムごとの EQ） |
| 楽器の位置ごとの響き。奥行きは初期反射で。響きの低音を切る | 済（`hall.py`、`HALL_RETURN_EQ` 60 Hz） |
| コンプレッサーは控えめに | **確かめた → 変えない**（34.2） |
| divisi（和音を分けて弾く） | 和音の各音を 10·log10(n)·0.6 dB 下げるだけ。Discover 版には分けたセクションがない |
| マイク位置を混ぜる | Discover 版はミックス 1 種類だけ。できない |
| 実在のホールで測ったインパルス応答で響きを付ける | 未。ダウンロードが必要（34.3） |
| 第 2 バイオリンを右に置く（両翼配置） | 未。今は第 1・第 2 とも左（34.3） |

### 34.2 試したこと

* **ビブラート（SSO の CC21）**：
  * これまで CC21 は一度も送っていなかった。測ると、送らない状態は CC21 = 127（いちばん深い）と同じだった。弦も木管も、ずっと深いビブラートのまま。ホルン a2 にはビブラートの操作がない。
  * CC21 の効き方（Violins A4、CC1 90、`scratchpad/vib`）：
    * ビブラートの深さ（音高の標準偏差）：127〜112 で 3.0 cent、100 で 2.7、88 以下で 1.2〜1.7、0 で 0.8。
    * 音量：127 に対して、100 で −3.7 dB、48〜88 で −6.7〜−7.2 dB（谷）、0 で −3.8 dB。中心周波数も 758〜883 Hz で揺れる。
    * Celli と Flute も同じ形（谷は −8 dB と −7 dB）。
  * 長い音の途中でビブラートを後からかけるには、この谷を通る。音量と音色が揺れるので、使わない。CC21 は 127 のまま。
* **コンプレッサー**：本物の演奏 5 つの LRA は 10.0 / 9.4 / 18.4 / 9.7 / 10.6 LU（ref3 は −22.9 LUFS の静かな録音）。こちらは 9.4〜9.5 LU で、ほかの 4 つと同じ範囲。ステムの軽いコンプレッサー（比 1.5〜1.8）は残す。
* **木管・金管のレガート（A22）**：
  * 33.1 と同じ方法を、木管と金管のスラーにも使う（`LEGATO_FAMS`。`JERUSALEM_LEGATO_FAMS=strings` で A21g）。
  * 楽器群ごとの設定（`render.LEGATO_FAMILY`）：
    * 木管：クロスフェードは T − 20 ms〜T + 50 ms、音程は滑らせない。木管のスラーは音程がきれいに速く移る。
    * 金管：T − 30〜T + 70 ms、音程差の 15 % だけ滑らせる（唇で音を移る）。
    * 弦：A21g のまま（T − 30〜T + 90 ms、35 %）。
  * 対象：Cl 1 55 か所、Bn 1 40、Cl 2 33、Hn 2 31、Ob 1 28、Bn 2 27、Hn 1 15、Fl 1 11 ほか。
  * 結果（a22t1、新しい音の頭の 2〜8 kHz の跳ね、中央値、A21g → A22）：
    * Ob 1：+4.7 → +0.2 dB（BBC +4.8 → −0.3）。
    * Cl 1：+2.3 → +1.4 dB（BBC +4.4 → +0.1）。
    * Bn 1：+3.3 → 0.0 dB（BBC +5.5 → −0.5）。
    * Hn 2：+4.8 → −0.1 dB（BBC +4.4 → +2.2）。
    * Hn 1：+4.0 → −0.4 dB。
    * Fl 1：+0.5 → −0.6 dB。
  * 音量の落ち込みは −1.8〜−6.2 dB（A21g −1.8〜−6.9）。Bn 1 だけ −3.7 → −5.9 dB と深くなった。
  * 描画のやり直しは、今回は 1 回も起きなかった。
* 全体（a22t1）：−16.0 LUFS、LRA 9.4 LU、ピーク −1.3 dBTP。A21g に対する楽器群の比率は ±0.2 dB。
* 試聴：`renders/listen/A22_wind_brass_legato.mp3`、`A22_wind_legato_compare_bars8-17.mp3`（8 小節 3 拍〜17 小節 2.5 拍を A21g → A22 の順に並べたもの）。

### 34.3 まだ試していないもの

* **実在のホールのインパルス応答**：OpenAIR などに、実際の演奏会場で測ったものが公開されている。ダウンロードが必要。
* **両翼配置**：第 2 バイオリンを右に置く。Parry や Elgar の時代のイギリスの楽団は、この配置が普通だった。今は第 1・第 2 とも左。

## 35. バイオリンと金管で、SSO と BBC の役割を入れ替える（A23a〜c、ミックスだけ）

聴いた感想（A22）：「SSO のバイオリンがどうなんだろうという疑問がある。BBC と逆にしたパターンを聴きたい」「ホルンなども BBC の方にしたものを聴きたい」。

* 今のミックス（a22t1、全曲、ミックス全体に対する LU）では、SSO と BBC はもともとほぼ同じ大きさで鳴っている。主と重ねの差は、音量ではなく処理の違い（SSO：EQ なし・ホールの送り 0.7 倍、BBC：明るさの EQ・送り 0.5 倍）。

| | SSO | BBC |
|---|---|---|
| Vn I | −13.7 | −14.1 |
| Vn II | −15.2 | −15.7 |
| Va | −16.8 | −14.4 |
| Vc | −17.1 | −14.4 |
| Cb | −17.4 | −16.1 |
| Hn | −10.8 | −8.9 |
| Tp | −14.7 | −6.0 |
| Tb | −11.9 | −10.5 |
| Tu | −14.1 | −13.4 |

* ステムごとの音量を外から足せるようにした（`JERUSALEM_STEM_GAIN="Violins_I=-4.16,Violins_I_BBC=+2.24"`）。どの版も、セクション全体の音量は A22 のまま（±0.1 LU）にしてある。
  * **A23a**：バイオリン（Vn I・Vn II）は BBC が主。SSO はその 6 dB 下に重ねる。
  * **A23b**：バイオリンは BBC だけ。SSO のバイオリンは鳴らさない（`--exclude Violins_I,Violins_II`、BBC +3.2 / +2.4 dB）。
  * **A23c**：A23a に加えて、ホルン・トロンボーン・テューバも BBC が主で、SSO は 6 dB 下。トランペットは、もともと BBC が 8.7 dB 上なのでそのまま。
* 全体：どれも −16.0 LUFS、LRA 9.3 LU、ピーク −1.3 dBTP。
* 試聴：
  * `renders/listen/A23a_violins_bbc_main.mp3`、`A23b_violins_bbc_only.mp3`、`A23c_violins_brass_bbc_main.mp3`。
  * `A23_violins_brass_bbc_main_compare_intro.mp3`：前奏（1〜4 小節）を A22 → A23a → A23b → A23c の順に並べたもの。

## 36. BBC を主に、音の高さによる大きさの段差をならす、「Countenance」の入り、実在のホール（A24、A24m）

聴いた感想（A23）：
* 「BBC メインの方がいい。ただ、SSO に比べて強弱が不安定な気もする。どう？」
* 「『And did the Countenance』に入るとき、『ミ ミ ファ ソー』のミだけ、いろんな音が入っていて強く聞こえる。2 番は全部自然。何が原因？」
* 「実在の無料データ（ホールの響き）を使ってみて」

A23c（バイオリンと、ホルン・トロンボーン・テューバで BBC が主）を既定にした（`mix.COMBO_STEM_GAIN`）。

### 36.1 BBC の強弱が不安定に聞こえる理由：音の高さによるサンプルの大きさの段差

* 1 音の中の揺れ（新しい音が入らない所で、50 ms の音量の、0.6 秒平均からのばらつき）：BBC 1.45〜2.21 dB、SSO 1.09〜1.80 dB。Vn I の 5〜95 % の幅は、BBC 8.0 dB、SSO 5.4 dB。
* 音ごとの大きさ（持続部分の音量から、意図した音量 20·log10(CC11) を引いたもの）のばらつき（a23c）：
  * Vn II BBC 3.86 dB、Vc BBC 3.81 dB。
  * 隣り合う音どうしの差のばらつき：4.5〜4.8 dB。
* 原因：同じ CC で鳴らしても、Discover のサンプルは数半音ごとの区切りで大きさが段になっている。
  * 曲で使う音を 1 音ずつ鳴らして測った（`scratchpad/pscan.py`、1 本ずつ順に。並列で鳴らすと BBC は音が抜けて測れなかった）。
  * BBC Vn II：G#3〜C#4 が +3〜+4 dB、D4〜G4 が −7〜−8 dB（C#4 と D4 の間で 12 dB）。
  * 高さごとのばらつき（標準偏差）：BBC 1.4〜4.5 dB（Vn II 4.5、Va 3.6、Cb 3.7）、SSO 1.9〜3.9 dB。
* 対処：
  * 測った表（`analysis/pitch_levels.json`、28 の音色）で、列ごとに各音の区間にゲインをかけて段差を打ち消す（`render.pitch_gain`、±8 dB まで）。BBC はすべての長い音、SSO は列で描画するジョブ（レガートのジョブと、表のある長い音）。`JERUSALEM_PITCH_EVEN=0` で外せる。
  * ならした後の各ステムの大きさは A23c に戻した（Vn II BBC −2.3 dB、Va BBC +1.8 dB など。`COMBO_STEM_GAIN`）。
* 結果（a23c → a24t5）：
  * 音ごとのばらつき：Vn I BBC 2.25 → 1.98 dB、Vn II BBC 3.85 → 1.31 dB、Va BBC 2.43 → 1.67 dB、Vc BBC 3.83 → 2.12 dB。
  * 隣り合う音どうしの差：Vn II 4.53 → 1.73 dB、Vc 4.76 → 2.91 dB。
* ついでに見つかったこと：
  * SSO Discover は、`sso.RANGE` の外の音を鳴らさない（測ると無音）。ファゴット B3（59）以上、テナートロンボーン D4 以上、ホルン C#5 以上、テューバ E1。
  * そこは BBC の重ねだけが鳴っていた。→ その音では、BBC の重ねを木管 +2.5 dB、金管と弦 +1 dB 上げる（`render.range_fill_gain`）。

### 36.2 「Countenance」の入りの「ミ」

* 12 小節 2.5 拍（「And」）に、次の三つが重なっていた。
  1. 全体の持ち上げ（A2 以来、+3.5 dB と +1.0 dB）。そこでフレーズを終える Vn II と Va の、スラーの最後の 8 分音符（C#4 / A3）にもかかっていた。
  2. BBC Vn II の C#4 は、36.1 の段差の上側（前の D4 より 12 dB 大きい）。a23c では、最初の「ミ」で Vn II が −3.6 dB、旋律の Cl が −5.2 dB（12 小節 3.5 拍のミックスに対して）で、Vn II が旋律より大きかった。
  3. 木管の重ね（Fl 1 オクターブ上、Ob、Fl 2・Ob 2）と、1 オクターブ下の Hn 3 が、この音から一斉に入っていた。
* 2 番の同じ所には、どれもない。
* 直したこと：
  * 持ち上げは今までどおり。ただし、Vn II と Va のその 8 分音符にはかけない（−4.5 dB で打ち消す）。
  * 重ねと Hn 3 は 13.1（「Coun-」）から入る。入りの「And did the」は、Parry の原曲どおり Cl 1 だけ。
  * 重ねは 13.1 で 4 dB 下から入り、13.3 までに元の大きさになる。Hn 3 の持ち上げと後ゲインも 13.1〜13.2 で育つ。
  * 試行：a24t1 は持ち上げ自体を 13.1 に遅らせた。入りが 5 dB 下がり、13.1 で +4.8 dB 跳ねたのでやめた。
* 結果（a24t5、12.3.5 のミックスに対して）：
  * 最初の「ミ」：Vn II −9.0 dB、Cl −4.2 dB。
  * 13.1 のミックスは +3.9 dB（クラリネット自身が新しいスラーの頭で +4.9 dB。a23c も +4.1）。
  * マスターの絶対値では、「Coun-」は −27.7 dB で a23c（−28.3）とほぼ同じ。入りの 3 音が 1.5〜2 dB 軽くなった。

### 36.3 実在のホール（A24m、`JERUSALEM_HALL_IR=mair`）

* 使ったデータ：MAIR（Microphone Array Impulse Response library、H. Lee・C. Millns、Applied Psychoacoustics Lab, University of Huddersfield、AES 143rd Convention 2017 e-Brief 356、CC BY 4.0）。
  * St Paul's Hall, Huddersfield（RT60 2.1 s）。ステージ上の 13 か所のスピーカーを、いろいろなマイク配置で録ったもの。
  * Zenodo record 2639677 の `MAIR-Library-and-Renderer-v1.1.zip`（897 MB、md5 一致）。`libraries/MAIR/pkg/` に置く（リポジトリには入れない）。
* スピーカーの位置：直接音の到達時間（S01 との差）と左右の差から読んだ。
  * 1 列目（床、1.3 m）：左から S02 S03 S04 | S01 | S05 S06 S07。マイクから 3.9〜6 m。
  * 2 列目（段の上、2.1 m）：左から S10 S08 S11 | S12 S09 S13。さらに約 2.6 m 奥。
  * 割り当て（`hall.MAIR_POS`）：
    * 弦：Vn I S03、Vn II S04、Va S05、Vc S06、Cb S07、ハープ S02。
    * 木管：Fl・Cl・Picc S11、Ob・Bn S12。
    * 金管：Hn S10、Tp S12、Tb S09、Tu S13。
    * 打楽器ほか：ティンパニ S08、打楽器 S09、オルガン・合唱 S11 と S12 の平均。
* マイク：デッカツリー（L / C / R、2.6 m の高さ）を L + 0.7·C、R + 0.7·C でステレオにした。
* 加工（`hall.mair_impulse`）：
  * 直接音と舞台の床の反射（直接音の 1 ms 前〜6 ms 後）を切る。ステムの音が直接音の役をする。
  * 直接音のエネルギーで割る（合成ホールと同じ基準）。
  * ファイルの最後 0.3 秒は、雑音を消すためにフェードする。
* 響きの量：
  * そのままだと、響き / 直接音は −6〜−13 dB（主マイクが近い）。合成ホールは +9〜+12 dB。
  * 全体を +19.2 dB しても、ミックスの中では 3.6〜7.6 dB 響きが多かった（低音の多いティンパニ・ホルンほど多い）。→ パートごとに合成ホールと同じ量にそろえた（`MAIR_TRIM_DB`）。
  * 結果：響き / 直接音の差 ±0.8 dB。
* 違い：
  * 残響：−10〜−25 dB から求めた値で、2.13〜2.25 秒（合成 1.82〜1.87 秒）。
  * 初期反射（80 ms まで）：響き全体の約半分（合成は約 1/4）。
  * 奥の段の楽器：手前の弦より 3〜5 dB 響きが多い。
  * 最後の切りの後：0.3 / 0.6 / 1.0 / 1.5 / 2.0 秒で −15.0 / −22.5 / −29.7 / −38.6 / −48.0 dB（合成 −16.0 / −20.6 / −29.4 / −39.1 / −47.9）。
  * 全体の音色：63〜125 Hz が −0.6〜−0.8 dB、8〜16 kHz が −0.6 dB。ステレオの広がりは同じ（L/R 相関 0.56 / 0.54）。

### 36.4 全体と試聴

* a24t5（合成ホール）：−16.0 LUFS、LRA 10.2 LU、ピーク −1.8 dBTP。
* a24t6m（実測ホール）：−16.0 LUFS、LRA 10.1 LU、ピーク −2.4 dBTP。
* 部分ごとの音量は a23c と −0.5〜+0.1 dB。楽器群の比率は ±0.6 dB（1 番の金管 +0.9）。
* 試聴：
  * `renders/listen/A24_bbc_main_even_pitch.mp3`（合成ホール、既定）、`A24m_measured_hall_MAIR.mp3`（実測ホール）。
  * `A24_countenance_entry_compare.mp3`：11〜14 小節を A23c → A24 の順に並べたもの。
  * `A24m_hall_compare_intro_ending.mp3`：前奏（A24 → A24m）と、39 小節〜終わり（A24 → A24m）。

## 37. 「Countenance」の重ねを「ミ」から、最初の「ミ」の鳴り始め、最後に伸ばす「レー」（A25、A25m）

聴いた感想（A24）：
* 「今度は今度で、『ミ ミ ファ ソ』のソから音が増えない？ ミミから入ってほしい」
* 「ほんのちょっとだけ、最後のずっと『レー』と伸ばし続けているのが大きい気もする」

### 37.1 本当の原因：音量カーブをなめらかにする処理が、休みの中まで届いていた

* 演奏の音量カーブ（強弱記号・持ち上げ・本物の演奏から写した抑揚）は、約 1 拍の幅でなめらかにしてから CC にしている（`perform` の `smooth(…, 17)`、A15）。
* 休みの後に入る音では、休み中のカーブ（その楽器の前の強弱のまま）がこのならしに混ざる。重ねの楽器は、前奏の f から一気にクラリネットの p に切り替わるので、最初の音の鳴り始めが大きく、音の中で本来の大きさまで下がる。
* 12 小節 2.5 拍（最初の「ミ」）の鳴り始め（ならした後 − 本来の値）：
  * Fl 1 +5.5 dB、Fl 2 +6.1 dB、Ob 2 +6.9 dB（休みの後）、Hn 3 +1.9 dB、Cl 1 +1.7 dB。
  * Cl 2、Bn 1・2 は、前のフレーズ（5 dB 大きい）から休みなしで入るので +2.3 dB。
  * CC で見ると、Fl 1 は CC1 88 で鳴り始め、0.4 秒で 25 まで下がる。
* A23 で「最初のミだけ、いろんな音が入って強い」と聞こえたのは、主にこれ（36.2 の Vn II の 8 分音符と合わせて）。A24 は重ねを 13.1 から入れたので、同じことが「Coun-」で起きていた（それを −4 dB の入りで打ち消していた）。
* 曲全体では、休みの後の入りで 1 dB 以上ずれているのは 33 か所（Ob 1 8.2.5 +4.0、Hn 1 9.3 +4.4、Tb 27.2.5 +4.3 など）。今回は直していない。

### 37.2 直したこと（`build_midi`）

* `ENTRY_HOLD_AT = [(12, 2.5)]`、`smooth_level`：この拍で始まるフレーズの頭（スラーの途中の音でないもの）は、自分の大きさで鳴り始める。
  * 休みの後：休みの部分を入りの値で埋めてからならす（鳴り始めに読む CC も入りの値になる）。
  * 前の音から休みなし：鳴り始めから後で、ならしが上げていた所だけ下げる。前の音はそのまま。ならしで下がっていた Vc・Cb・Hn 1（ふくらむように入る）はそのまま。
  * 変わるのは 12 小節 1.5〜2.9 拍の間だけ。
* 重ね（Fl 1・2、Ob 1・2、1 オクターブ下の Hn 3）は、A23 と同じ 12.2.5（「And」）から入る（`WIND_DOUBLINGS`）。
  * 入りは 2 dB 控えめにして、13.1（「Coun-」）までに元の大きさになる（`ENTRY_DB`、`JERUSALEM_ENTRY_DB`）。
  * Hn 3 は CC が上限に張りつくので、後ゲイン（`POST_GAIN_EDITS`）の傾きで同じ形にする（12.2.5 で +3 dB、13.1 で +5 dB）。
* 結果（12.2.5 / 12.3 / 12.3.5 / 13.1 の各音、ミックスの音量を入りの 3 音の平均に対して）：

  | | 最初の「ミ」 | 「ミ」 | 「ファ」 | 「ソ」（Coun-） |
  |---|---|---|---|---|
  | 本物の演奏 5 つ（合唱入り） | −2.9〜−0.5（中央値 −2.5） | −0.5〜+1.0 | +0.9〜+3.0 | −0.5〜+6.4（中央値 +4.3） |
  | a23c | +0.8 | −1.2 | +0.5 | +2.0 |
  | a24t5 | −0.1 | +0.3 | −0.1 | +2.7 |
  | a25t1（重ねを「ミ」から。ならしの直しなし） | −0.4 | −0.1 | +0.5 | +3.4 |
  | a25t2（＝ A25） | −1.2 | +0.4 | +0.8 | +4.1 |

  * A25 は、本物の演奏と同じく、最初の「ミ」が一番弱く、「Coun-」に向かって大きくなる。鳴り始め（最初の 100 ms の最大）も、最初の「ミ」−26.1 dB、次の「ミ」−24.9、「ファ」−22.7。
  * 重ねは最初の「ミ」から鳴っている（ミックスに対して Fl −11.6 dB、Ob −18.0、Hn −13.5。A24 は「ソ」まで無音）。

### 37.3 最後に伸ばす「レー」

* 歌の最後の音（39.1 の D4、9 拍）を、旋律を受け持つ Tp 1 と Hn 1 が伸ばしている（`ARRANGEMENT`、+5 / +4 dB）。その上で弦が「シ レ ソ ファ ミ ファ」を弾く。
* 39.3〜41 小節で、Hn BBC（音の 83 % が D）がステムの合計に対して −9.0 dB、Tp BBC −9.8 dB。BBC のトロンボーンに次いで大きかった。
* 直したこと：「land」の鳴り始めはそのまま、39.3 から 2 dB 下げる（`POST_GAIN_EDITS`、`END_D_DB`、`JERUSALEM_END_D_DB`）。CC は上限に張りついているので後ゲインで下げる。
* 結果（ミックスに占める D4 の割合、a24t5 → a25t1）：
  * 39.3〜40.1：−6.6 → −8.8 dB。
  * 41 小節：−7.7 → −9.3 dB。
  * 40 小節：−8.5 → −8.1 dB（Hn 2〜4 と Tb 1 も D4 を吹くので、伸ばしている音を下げても変わらない）。

### 37.4 全体と試聴

* a25t2（合成ホール）：−16.0 LUFS、LRA 9.6 LU（A24 10.2）、ピーク −1.5 dBFS。部分ごとの音量は A24 と ±0.4 dB。
* a25t2m（実測ホール、`JERUSALEM_HALL_IR=mair`）：−16.0 LUFS、LRA 9.6 LU、ピーク −1.8 dBFS。
* 描き直したのは、木管・Hn 3・Hn 1・Tp 1 のジョブだけ。ほかは前の描画のまま。人間らしさのための乱数は全パートで 1 本の列を使うので、重ねの音が増えると後のパートの MIDI の時間も数 ms ずれるが、描き直していないパートの音は前の MIDI のもの。
* 試聴：
  * `renders/listen/A25_countenance_entry_compare.mp3`：11〜13 小節を A23c → A24 → A25 の順に並べたもの。
  * `A25_ending_compare.mp3`：38 小節 3 拍〜終わりを A24 → A25。
  * `A25_entry_from_mi_softer_end_d.mp3`（合成ホール、既定）、`A25m_measured_hall_MAIR.mp3`（実測ホール）。
  * `A25_vs_A25m_hall_compare.mp3`：ホールの聴き比べ（3 分 21 秒）。前奏、1 番の頭（4.2.5〜8.2.5）、Countenance（12.2〜16.2）、間奏（20〜22.3）、盛り上がり（35〜39）、最後（39〜終わり）を、合成 → 実測の順に。前にピッ 1 回が合成、2 回が実測。
* 2026-12-06：聴き比べて合成ホール（A25）を選んだ（「合成の方がいいかな」）。既定は合成ホールのまま。実在のホールは `JERUSALEM_HALL_IR=mair` で使える。

## 38. 休みの後の入りを、どこでも自分の大きさで（A26）

37.1 で見つけた「音量カーブのならしが休みの中まで届く」ずれを、「Countenance」の入りだけでなく曲全体で直した（「ほかの入りも直して」）。

### 38.1 直したこと（`build_midi.smooth_level`）

* 休み（`ENTRY_REST_BEATS` = 1/4 拍以上）で区切った「音の続くまとまり」ごとに、約 1 拍のならしを別々にかける。まとまりの最初と最後の値はそのまま外側に延ばす。
* 休みの中のカーブ：
  * 前のまとまりの最後の値から始める（余韻はその大きさのまま）。
  * 最大 1 拍（`ENTRY_RAMP_BEATS`）かけて、次の入りの値へなだらかに移る。
  * 入りの 1/4 拍前（`ENTRY_SWITCH_BEATS`）からは入りの値にする。CC は 1/8 拍ごとに書き、さらに ±1/8 拍ならすので、鳴り始めが読む CC は自分の値になる。
  * 試行 a26t1 は、休みの中で入りの 1/4 拍前に一気に切り替えた。前の和音の余韻が急に落ちたのでやめた（オルガンは 0.3 秒で 13 dB）。
* 「Countenance」の入り（12.2.5）だけにかけている、休みなしで次のフレーズに入るパートの規則（37.2）はそのまま。
* `JERUSALEM_ENTRY_SPLIT=0` で A25 に戻る。

### 38.2 結果

* 休みの後の入り 107 か所（合唱を除く）。鳴り始めの値と、そのパート自身の大きさとの差：
  * A25 では 27 か所が 1 dB 以上ずれていた（最大 4.9 dB）。
  * A26 では最大 0.6 dB（まとまりの中の普通のならしの分）。
* 主なもの（A25 → A26）：
  * 8.2.5 Ob 1 +4.2 → +0.2。
  * 9.3 Hn 1 +4.3 → −0.1、Hn 2 +2.8 → −0.1。
  * 16.2.5 オルガンのペダル +3.0 → +0.1、Tu +3.0 → +0.1。
  * 27.2.5 Tb 1・2 +4.9 / +4.3 → +0.5、Btb +2.8 → +0.5。
  * 33.3 Tb +1.5 → +0.1。
  * 34.1 ティンパニ −2.8 → +0.1（弱く入っていた）。
  * 20.2 は ±1.5 → ±0.1。
* 音で見た変化（鳴り始め 0.25 秒の音量と、その後 0.25〜0.8 秒の音量の差）：
  * Ob 8.2.5：+0.5 → −2.9 dB。
  * Hn 9.3：−0.5 → −6.5 dB。
  * オルガン・Tu 16.2.5：−0.8 → −3.4 dB。
  * Tb 27.2.5：−2.8 → −5.0 dB。
  * Tb 33.3：0.0 → −2.7 dB。
  * ティンパニ 34.1：−4.8 → −2.7 dB。
* 休みの前の最後の音：127 か所のうち、最後の 1/4 拍が 1 dB 以上変わったのは 2 か所だけ。16.2.5 の Hn 3 +1.3、Fl 1 +1.1 で、どちらも重ねの終わり。次の入りに引っ張られて下がっていたのがなくなった。
* まとまりの中（端から 1/2 拍以上内側）は変化なし。「Countenance」の入りも同じ（ミックスで E −27.9 / E −25.8 / F# −26.4 / G −22.9 dB、A25 は −28.0 / −26.1 / −25.8 / −22.8）。
* 全体：
  * −16.0 LUFS、LRA 9.6 LU、ピーク −1.5 dBFS（A25 と同じ）。部分ごとの音量は A25 と ±0.2 dB。
  * 61 / 69 のジョブの MIDI が変わったので、全ジョブを描き直した。37.4 で書いた、描き直していないパートの MIDI が数 ms ずれる状態もなくなった。
* 音が出ていない音の点検：抜けはなかった。
  * 低く出たのは、SSO の音域の上端（ファゴット B3、バストロンボーン G3）、同じ高さの他パートとまとめた音、レガートの隠れた先鳴らし（鳴り始めの位置では無音で正しい）。
  * どれも A25 と同じ MIDI の値。
* 試聴：
  * `renders/listen/A26_entries_compare.mp3`（1 分 19 秒）：8〜10、15.3〜17、26.3〜28、33〜35 小節を A25 → A26 の順に並べたもの。前にピッ 1 回が A25、2 回が A26。
  * `A26_entries_own_level.mp3`：全曲（合成ホール）。

## 39. 楽譜が流れる映像（スコア動画、A26 の音）

2026-12-07。「実際に演奏しているような、ぴったりの映像」の依頼。実写風の映像は動画生成が必要で、外部の AI 動画も音符には合わないため作らない。代わりに、Parry の総譜（IMSLP #153807 のスキャン）に、音と同じテンポで動く縦線を重ねた。

* 作り方：`scripts/score_video.py`（Python と ffmpeg だけ、動画生成は使わない）。
  * 時刻：演奏 MIDI と同じ `build_midi.TempoMap` を使い、音の時刻 = `TempoMap.t(拍) − 0.35 秒`（mix.py が頭の無音を 0.35 秒切る分）。A26 の音で強い入り 15 か所を測ると、音の立ち上がりは計算より中央値 27 ms 後（1 コマ 33 ms 以内）。
  * 小節線：ページの画像（`source/score/pages_300dpi/hi-2〜9.png`、1 ページ 1 段・5 小節、最後のページは 6 小節）から自動で拾う。スキャンの傾きで上下が最大 7 px ずれるので、縦線も小節線に合わせて少し傾ける。
  * 小節の中：縦線は等速ではなく、音符の列を通る。列は書き起こし（`transcription/`）の全パートの音符と休符の始まり。位置は、その拍に何か書かれている段（16 段）だけで音符のインクを探し、間隔の目安（長さの 0.6 乗）と合わせて動的計画法で決める。最初は全段まとめて探していたため、1 パートだけの音が強い和音に引っ張られてずれていた（3 ページ目の 8 小節で約 50 px など）。段ごとにして直した。
  * 確認用：`python score_video.py debug` で、列と小節線を描いたページ画像が `renders/video/debug/` に出る。
* 見た目：
  * 2 ページの見開き（2・3、4・5、6・7、8・9）。今の小節を薄い黄色にし、赤い縦線が動く。
  * 最初の 3 秒は表紙。見開きが変わるときは 0.25 秒で重ねて切り替える。最後の 2 秒で暗くなる。
* 出力（`renders/video/`、リポジトリには入れない）：
  * `Jerusalem_A26_score_2160p.mp4`（4K、2 分 29 秒、42 MB）
  * `Jerusalem_A26_score_1080p.mp4`（1080p、21 MB）
  * 音は A26（`Jerusalem_mix_a26t2.wav`）を 3 秒遅らせたもの（相互相関で 3.000 秒を確認）。AAC 320 kbps。
* 他の版の音で作るとき：`python score_video.py render --mix <タグ>`。

## 40. 編曲した総譜を作り、スコア動画をそれに替える

2026-12-07。39 節の動画を見て：「表紙は元のままでもいいけれど、私たちは編曲したので、その楽譜を新しく作って、それで動画を」。

* 総譜：`scripts/arranged_score.py` → `score/Jerusalem_arranged.musicxml`、`.mscz`、`.pdf`。
  * 中身は録音で鳴っているもの。`build_midi.load_score` の後に `apply_arrangement` を通した声部（旋律のトランペット 1・ホルン 1、「Countenance」の木管とホルン 3 の重ね、ピッコロ、オルガン、チューバ）。それに colour.py のハープ（1 番の和音、23 小節のグリッサンド、36・41 小節）と打楽器を加えた。
  * 合唱は録音に入れていない（mix.py `--exclude Choir`）ので、総譜にも入れない。
  * 実音表記（Score in C）。ピッコロとコントラバスだけ、普通どおりオクターブ移して書く。
  * 2 人で 1 段のパート（Fl、Ob、Cl、Bn、Hn 1・2、Hn 3・4、Tp、Tb、Va、Vc）：
    * その小節で 1 人だけが吹くときは 1 声で書く。
    * リズムが同じなら和音で書く。
    * 違うときは上下 2 声に分ける。
  * オルガンの手鍵盤は C4 を境に右手と左手に分ける。ペダルは 3 段目。ハープも C4 で分ける。
  * 打楽器：吊りシンバル（ロールとクレッシェンド、到着点に向かう）、打楽器 1 段（シンバル・トライアングル・大太鼓・タムタムを段の位置と符頭で書き分ける）、チューブラーベル。
  * 音名の書き方（シャープかフラットか）は、書き起こしの実音のパートが各小節で使っている書き方に合わせた。
  * 強弱、クレッシェンド・デクレッシェンド、アクセント・テヌート・スタッカート、スラー、フェルマータ、トリル、テンポの言葉（Slow but with animation、poco rit.、Tempo I°、Allargando、Ritenuto）は書き起こしから写した。
* 清書：MuseScore Studio 4.7.7 のコマンドライン（`mscore -S score/score_style.mss`）。
  * A3 縦、1 ページ 5 小節（Parry と同じ区切り、最後は 6 小節）、全 8 ページ。
  * そのページで休みだけの段は隠す。段の数は最多で 26 段（36〜41 小節）。
  * 1 度目は 36〜41 小節で弦がページからはみ出したので、打楽器 4 つを 1 段にまとめ、全体を少し小さくした（譜線の間隔 1.3 mm）。
  * ハープのグリッサンドは、下の段の D3 から上の段の D6 へ段をまたぐ線で書いた。始めは段をまたぐ指定が読み込まれず、線が消えていた。
* 縦線の位置：MuseScore が書き出す音符の位置（`.spos`）と小節の枠（`.mpos`）を使う。
  * 単位は 300 dpi の画像で 1/48 px。画像に重ねて一致を確かめた。
  * 時刻は使わず、各小節の音符の順番を MusicXML の始まりの位置と照らし合わせて拍にする。MuseScore はフェルマータで時間を延ばすので、時刻をそのまま使うと 39 小節がずれる。
  * 拍を `TempoMap` で音の時刻にするのは 39 節と同じ。全 41 小節で、音符の数と始まりの位置の数が一致した。
* 表紙：新しく作った（「JERUSALEM」、作詞・作曲、「Full score」、加えたパートの説明）。
* 出力（`renders/video/`）：
  * `Jerusalem_A26_arranged_score_2160p.mp4`（4K、2 分 29 秒、22 MB）
  * `Jerusalem_A26_arranged_score_1080p.mp4`（14 MB）
  * 音は 3.000 秒遅れで A26 と一致。
  * Parry のスキャン版は `--score parry` で作れる（39 節の動画）。
