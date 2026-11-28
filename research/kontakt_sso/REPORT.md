# Kontakt 版 Spitfire Symphony Orchestra Discover（SSO Discover）調査報告

調査日：2026-11-27　対象：`/Volumes/Logitec1TB-SSD/Spitfire/Spitfire Symphony Orchestra - Discover/`
Kontakt 8.7.2（VST3）、DawDreamer 0.9.0（共有 venv）、Intel iMac / macOS 26。数値はすべてこの Mac での実測です
（「マニュアル」とあるものは Spitfire 公式マニュアルの記載）。

**追記（2026-11-28）**：ユーザーが SSO Discover を認証し、Kontakt 8 を 8.14.1 に更新した。Kontakt に SSO の 16 楽器を読み込ませて state を保存し、
GUI なしでの再読込と実測を行った。結果は **§8**（下の要約表は認証前の内容。§8 が優先）。

**認証後の要約（§8）**

| 問い | 答え |
|---|---|
| SSO の state を GUI なしで再読込できるか | **できる**。Kontakt が保存した暗号化 state を別プロセスで読み込み、16 チャンネルすべてが鳴った（load 約 5 秒、実時間の約 40 倍）。 |
| ティンパニのロール | **無い**。サンプルは単打だけ（15 音 × 7 層）。同じ強さの連打は同じサンプル（ラウンドロビン無し）なので、連打で作るロールは機械的になる。 |
| CC1 は強弱層のクロスフェードか | **金管ははっきり音色が変わる**（Horns a2 で 1.4 kHz 以上の比率が CC1 10→127 で −55 → −17 dB）。木管は中程度、**弦は小さい**（帯域ごとの変化 3〜6 dB、音量は +8〜21 dB）。CC11 は音量だけ（スペクトル変化 0.0 dB）。 |
| ロングの立ち上がり（−10 dB） | Vn 70 ms、Va 101、Vc 134、Cb 293、Horns a2 87、木管 33〜88、Tp 44 ms。**BBC（Vn 219 ms）よりかなり速い**。 |
| Horns a2 / ソロ木管 / ハープ | どれも使える。ロングは 3〜4 層。ハープは 4 層、ベロシティで鳴り分ける。 |
| 決定性 | 2 プロセスの描画はビット単位では一致しない。ただし差は −81 dB（聴こえない）。 |

## 0. 結論（要約）

| 問い | 答え |
|---|---|
| 1. 登録・ライセンス | **未登録・未認証**。Native Access の認証トークン（RAS3）が無く、ライブラリの登録（plist / installed_products / pal.db）も無い。Kontakt は 7・8 とも **Player 版**（無料）。このままでは暗号化された楽器を読めず、読めてもデモモード（15 分で音が止まる）。ユーザーが Native Access で「Add Serial」→「Add Product」を行う必要がある（§1）。 |
| 2. GUI なしで動くか | **Kontakt 8 自体は GUI なしで動く**。DawDreamer に読み込め、状態（state）の復元と描画ができる。Kontakt の state は .nkm（マルチ）と同じ形式。暗号化されていない楽器なら、マルチをスクリプトで組み立てて鳴らせた（Piano Uno で、2 回の描画がビット単位で一致、40/40 音、実時間の約 40 倍）。ただし **SSO の楽器は暗号化されている**ため、SSO 用の state は Kontakt 自身に一度保存させるしかない（認証後に GUI で 1 回だけ。`ksso.py capture`）。 |
| 3. 中身 | 弦セクション（Vn a16 / Va a12 / Vc a10 / Cb a8）は Long・Pizz・Spicc・Tremolo のみで **レガート無し**。**Violins 2 は無い**。Horns は **a2**（BBC は a4）。レガートは 3 つの Performance パッチ（Solo Violin、Horn Solo、Cor Anglais）だけ。マニュアルでは **CC1 は収録したダイナミクス層のクロスフェード**（BBC Discover は実測で音量だけ）、CC11 は音量。奏法切替はキースイッチ / UACC（CC32）/ 固定（Articulation lock）。CC1 による音色変化、立ち上がり、決定性の **SSO での実測は認証が済むまでできない**。 |
| 4. 判定 | 弦と金管を BBC から置き換える候補にはなる（サンプル量は 5.3 GB と BBC Discover の約 24 倍、ダイナミクスが本物の層）。しかし「レガートが無い」「Vn II が無い」点は BBC と同じか悪い。必要な作業は §5。**まず認証と、試作スクリプトによる実測が先**。 |

## 1. 登録・ライセンスの状態（読み取りのみ）

| 確認したもの | 結果 |
|---|---|
| `.nicnt`（ProductHints） | 製品名 "Spitfire Symphony Orchestra - Discover"、UPID 0e288df4-…、SNPID **8H4**、AuthSystem **RAS3**、Kontakt 7.6.0 以上、NKS 対応、Kontakt Player 用（nativeContent=true） |
| `/Library/Preferences/com.native-instruments.Spitfire Symphony Orchestra - Discover.plist` | **無い**（Native Access が登録時に作る。BBC SO と Factory Selection などにはある） |
| `~/Library/Application Support/Native Instruments/Service Center/pal.db`（Native Access のインストール記録） | 467 件中に **SSO Discover は無い** |
| `/Users/Shared/Native Instruments/installed_products/*.json` | 12:03 以降 Kontakt が 10 製品分を書き出したが **SSO Discover は無い** |
| `/Users/Shared/Native Instruments/Native Access/ras3/*.jwt`（製品ごとの認証トークン） | 15 製品（Komplete Start 相当：Kontakt 6/7/8、Factory Selection、Play Series 等）。**SSO Discover（0e288df4…）のトークンは無い** |
| Kontakt のエディション | トークンのシリアル先頭が Kontakt 8 = **KP8**、Kontakt 7 = **KP7**、Kontakt 6 = K6P → いずれも **Player 版** |
| `NativeAccess.xml` | 2,630 製品のカタログ（所有の有無は含まない）。SSO Discover の項目はある |
| ダウンロード元 | ライブラリは Native Access の既定の場所（`/Volumes/Logitec1TB-SSD/Native Instruments/Content`、空）ではなく Spitfire App の場所にあり、日付は 2025-12-01 08:07–08:11（BBC SO の直後）→ **Spitfire App でダウンロードしただけで、Native Access での登録が済んでいない** |

Kontakt 8 本体の文字列から確認した、未認証時の扱い：
「This library is not yet activated, therefore you can only use it in demo mode. … Would you like to activate the library now?」
「Audio stops after 15 minutes」。暗号化された楽器は、登録で渡される鍵が無いと復号もできない。

**ユーザーが行うこと**（Spitfire の公式手順）：

1. シリアル番号を確認する。Spitfire の「download ready」メール、または Product Hub（<https://www.spitfireaudio.com/pages/product-hub>）にある。FAQ によれば SSO Discover はメール購読者向けの無料製品。
2. Native Access（Native ID でログイン）で左下の **Add Serial** → シリアルを貼る → Add Serial。
3. Library 表示で **Add Product** → `/Volumes/Logitec1TB-SSD/Spitfire/Spitfire Symphony Orchestra - Discover` を選ぶ → Add Product。

私は Native Access にログインせず、登録やライセンスにも触れていません。

## 2. 途中で見つかった問題（解決済み）：`/Users/Shared/Native Instruments` の所有者

* Kontakt 7/8 は起動時に `/Users/Shared/Native Instruments/installed_products` を作る。この Mac ではフォルダの所有者が **uid 502**（移行の名残）だったため作れず、
  `boost::filesystem::create_directories: Permission denied` で **プロセスごと落ちた**（DawDreamer でも auvaltool でも。DAW でも同じだったはず）。
* 調査中は `redirect/redirect.dylib`（DYLD 割り込み）で、このパスと Kontakt のユーザー設定などを `research/kontakt_sso/fake_home` に振り替えて回避した。
* **12:03 にユーザーが `chown -R sohma "/Users/Shared/Native Instruments" "/Users/Shared/NI Resources"` を実行**し、現在は振り替えなしでも Kontakt 7/8 が起動する（crash_check セッションが確認済み）。

## 3. Kontakt 8 を DawDreamer で GUI なしに動かす

### 3.1 読み込み

* `make_plugin_processor` で Kontakt 8.vst3 を読める。初回 11.6 秒、2 回目以降は約 1.3 秒。出力 64 チャンネル、パラメータ 4,145 個（名前は `#000`… の汎用名）。空の状態は 5,097 バイト。
* Kontakt には GUI の無いホスト用の経路（`NI::AB::InterfaceVST3Headless`）がある。`setState` → `BInstrument::setChunkHeadless` → `BEngine::LoadPatchMem` と進む。
  読み込みに失敗すると、状態を保留して（`cacheDelayedChunk`）モーダルの警告を出す：
  「One or more Kontakt instances cannot be recalled correctly, perhaps due to missing content. Please open any Kontakt instance in your host …」
  Python ホストにはウィンドウもイベントループも無いので、この警告は **永久に待ち続ける**。そこで `redirect/alert.m` が `-[NSAlert runModal]` を差し替える。文面はログに残し、2 番目のボタン（「いいえ」「後で」）を返す。何かを有効化したり解除したりはしない。
* Python の終了時に Kontakt が Qt の後始末で落ちる（SIGSEGV、終了コード 139。出力はそれまでに書き終わっている）。そのたびに「Python が予期せず終了しました」のダイアログが出ていた。
  `kexit.py`（atexit から `os._exit`。未処理の例外があれば 1、なければ 0 で終える）を、Kontakt を読み込むすべてのスクリプトに入れた。
  12:23 の確認では、6 種類の実行（lldb 経由と、わざと失敗させた実行を含む）で終了コードは想定どおり（0 または 1）。新しいクラッシュレポートは出なかった。

### 3.2 state の形式（解析結果）

* JUCE の `VC2!` + XML。`<IComponent>` の中身は NI のコンテナ（hsin/DSIN）で、**.nkm（マルチ）ファイルと同じ構造**：
  root `0x76` → ラッパー `0x75` → Kontakt プリセット `4KIN/3` → `DSIN 0x74`（プリセットチャンク：FastLZ 圧縮。Player 用ライブラリは**暗号化**）
  → 展開すると Kontakt 本来のチャンク列：Bank `0x03` | `0x0f02`（**state にだけある**。.nkm には無い）| ファイル名表 `0x4b`。
* Bank の中：… | `0x37`（プログラム一覧）→ スロット `0x29` → [`0x2b`, `0x47`, `0x36` = 個数 + Program 本体]。.nki の中身は Program `0x28` | `0x47` | ファイル名表 `0x4b`。
* 解析と組み立ての道具：`nitree.py`（構造の表示）、`fastlz.py`、`kmulti.py`、`kstate.py`、`build_multi.py`。Kontakt 自身のエラー文字列は `kdebug.sh`（lldb で `BEngine::s_strChunkLoadError` を読む）で確認した。

### 3.3 試験の結果

| 読み込ませた state | 結果 |
|---|---|
| Kontakt 自身が保存した空の state | 復元できた |
| .nki のプリセットをそのまま state に入れたもの（SSO Violins、Factory Selection の Muted Trumpet、Kontakt の Empty.nki） | 拒否（警告）。マルチの位置に楽器を置く形は不可 |
| 付属のマルチ .nkm（Piano Uno の Jazzz / Akku）をそのまま state にしたもの | `unexpected data chunk (file corrupt)`（状態コード 3）。原因は .nkm に `0x0f02` が無いこと |
| Jazzz に空 state の `0x0f02` を挿入 | **復元できた**（Kontakt が 2 スロットを認識し、再保存した state も変わる）。ただし無音。Kontakt 8 の Tools（Chords）を使うマルチで、GUI なしでは Tools が動かない可能性（未確認） |
| **自作のマルチ**（空の Bank + スロット 1 に `Piano Uno.nki` の Program + ファイル名表） | **鳴った**。2 つのプロセスで描画して**ビット単位で一致**、40 音中 40 音が鳴り、22 秒を 0.53〜0.57 秒で描画（実時間の約 40 倍）、立ち上がり +1 ms（サンプルの頭）。`load_state` が戻った時点で先読みは済んでいて、待ち時間は不要 |
| Cubase の `Across_the_stars.cpr` にあった Kontakt 8.2.1 の state 2 つ | マルチ全体が暗号化されていた。復元は状態コード 11 で失敗。使っているライブラリがこの Mac に無いためと思われるが、**未確定** |

**暗号化について（重要）**：SSO の .nki の Program チャンクは暗号化されていて、FastLZ では展開できない。暗号化ライブラリの楽器を含むマルチは、Kontakt が**マルチ全体を暗号化して**保存する（Cubase の state で確認）。
したがって **SSO 用の state はスクリプトでは作れない**。認証後に Kontakt 自身に一度保存させる必要がある。その state を GUI なしで再読込できるかは、認証後に最初に確かめる項目。

**Kontakt 8.14.1 での再確認（2026-11-28 07:20）**：ユーザーが Native Access で Kontakt 8 を 8.14.1 に更新した（上の試験は更新前の版）。8.14.1 でも次が通った。
* 空の state（更新前に保存したもの）の復元。
* 自作 Piano Uno マルチの復元と発音（`ksso.py test`、ピーク 0.090）。
* `det_test.py` の 2 回の描画がビット単位で一致し、**更新前の描画（`det_pu_1.wav`）ともビット単位で一致**した。40 音中 40 音が鳴り、実時間の約 35 倍。
* 終了コードはすべて 0 で、新しいクラッシュレポートは出ていない（37 件のまま）。

新しく出るようになったログ `PresetSlotManager::selectSlot: slot not found` は、結果に影響しない。

## 4. SSO Discover の中身（ファイルの読める部分と公式マニュアル）

| セクション | パッチ | 奏法 |
|---|---|---|
| Symphonic Strings | Violins 1 (a16)、Violas (a12)、Celli (a10)、Basses (a8) — 各「All techniques」 | Long、Short Pizzicato、Short Spiccato、Tremolo（**レガート無し、Violins 2 無し**） |
| Solo Strings | Solo Violin - Performance | パフォーマンス・レガート |
| Symphonic Brass | Horns (a2)、Trumpets (a2)、Tenor Trombones (a2)、Bass Trombone Solo、Tuba Solo | Long、Short Staccato |
| | Horn Solo - Performance | パフォーマンス・レガート |
| Symphonic Woodwinds | Flute、Oboe、Clarinet、Bassoon（各 Solo）、Piccolo、Bass Clarinet | Long、Short Staccato |
| | Cor Anglais - Performance | パフォーマンス・レガート |
| その他 | Mixed / Woodwind Ensembles（Orchestrator Long/Short）、打楽器、ハープ、ピアノ | — |

* 製品版 SSO にしか無い奏法も UI には「DEMO NOTE」として表示されるが、選ぶと 1 音しか鳴らない（マニュアル）。
* **コントローラ**（マニュアル）：
  * **Dynamics（CC1）**：「収録したダイナミクス層をクロスフェードする」→ BBC Discover（実測で音量だけ、音色は不変）より有利な可能性。
  * **Expression（CC11）**：音量。
  * **Vibrato**：senza から molto へのクロスフェード。
  * **Release**：リリーストリガーの量。
  * **Tightness**：音の頭を削って立ち上がりを速くする（BBC ではホストから操作できなかった）。
  * Performance パッチには **Bow Emph.**（レガート時のボウの強調）。
* **奏法の切替**：キースイッチ（赤い鍵盤。複数押すと重ねられる）、**UACC**（CC32。v2 規格で Long 一般 = 1、Legato 一般 = 20 など）、UACC KS（1 つの鍵盤をベロシティで）、**Articulation locked**、Articulation Mapper（CC 範囲、ベロシティ、演奏速度による切替。レガート判定の既定は音の間隔 0〜250 ms）。
* **マイク**：Close / Tree / Ambient / Outrigger（弦は Leader も）。奏法ごとのミックス切替あり。録音は AIR Lyndhurst Hall。
* サンプル量：全体 5.3 GB（Violins 494 MB、Violas 384、Celli 400、Basses 140、Horns a2 146 MB）。**BBC SO Discover は全体で 221 MB**。
* **SSO では未測定**：CC1 によるスペクトル重心の変化、−10 dB までの立ち上がり、決定性、Tightness の効果。認証後に `ksso.py` と `bbc.measure_timing` 相当の手順で測る。

## 5. 判定：BBC SO Discover の弦・ホルンを置き換えられるか

**有望な点**

* ダイナミクスが本物の層のクロスフェード（マニュアル）。サンプル量は 24 倍、マイク位置を選べる。
* 立ち上がりを Tightness で詰められる。
* Kontakt の描画は決定的で速い（Piano Uno で実測）。

**弱い点**

* セクション弦のレガートは**無い**（BBC Discover と同じ）。
* **Violins 2 が無い**。Vn I と Vn II の両方を同じパッチで鳴らすと、BBC のときと同じくユニゾンで同じサンプルが重なる。
* Horns が **a2**（BBC は a4）。ホルンの旋律には Horn Solo のレガートが使える。
* 使えるようにするまでに、ユーザーの操作が要る。

**必要な作業（順番）**（2026-11-28 時点。1〜3 は済み、結果は §8）

1. ~~ユーザー：Native Access で SSO Discover を認証・登録する~~ → 済み。
2. ~~GUI で 1 回だけ state を作る~~ → 済み（`states/sso_main.state`、16 楽器、§8.1）。
3. ~~GUI なしでの再読込と、CC1・CC11・立ち上がり・決定性の実測~~ → 済み（§8.2〜8.7）。**残り**：楽器ごとのキースイッチの位置（`sso_ks_probe.py`）、全音域の抜けの確認、ショート奏法の立ち上がり。
4. 採用するなら：`sources.py` に新しい音源として足す。DYLD 変数はプロセス起動時にしか効かないので、ジョブごとにサブプロセスで `krun.sh` 経由で起動し、`os._exit(0)` で終える。
5. 注意：別セッションの報告では、この SSD の古いファイル（2016〜2021 年の VST）が壊れていた。SSO のサンプルには照合用のハッシュが無いので、読み込みと全音域の描画で確かめる。

## 8. 認証後の実測（2026-11-28、Kontakt Player 8.14.1）

### 8.1 state の作成（GUI 1 回）

* `ksso.py capture` で Kontakt の画面を開いた。画面操作ツールは Python のプロセスを扱えない（アプリ識別子が無い）。そこで小さな起動用アプリ `KSSOHost.app` を作り、同じプロセスに識別子 `local.research.kssohost` を付けた。中身は `redirect/kssohost.c` で、`krun.sh ksso.py …` を exec するだけ。
* Kontakt の画面は Qt 製でアクセシビリティ情報が無く、裏から操作できなかった。ユーザーの許可を得て画面全体を操作し、ブラウザの SSO Discover から 16 楽器を読み込み、MIDI チャンネルを割り当てた（設定ファイルは `krun.sh` で `fake_home/` に振り替え済み）。
* 保存：`states/sso_main.state`（4.4 MB、マルチ全体が暗号化）。奏法の切替方式は既定のキースイッチのまま。

| ch | 楽器 | ch | 楽器 |
|---|---|---|---|
| 1 | Violins - All techniques | 9 | Bassoon Solo |
| 2 | Violas | 10 | Tuned - Timpani |
| 3 | Celli | 11 | Other - Harp |
| 4 | Basses | 12 | Trumpets a2 |
| 5 | Horns a2 | 13 | Tenor Trombones a2 |
| 6 | Flute Solo | 14 | Horn Solo - Performance |
| 7 | Oboe Solo | 15 | Tuba Solo |
| 8 | Clarinet Solo | 16 | Bass Trombone Solo |

### 8.2 GUI なしでの再読込（最大の未知数だった点）

**できた**。`./krun.sh sso_measure.py check` を新しいプロセスで実行した結果：

* `load_state` は 5.2 秒。待ち時間なしで 16 チャンネルすべてが鳴った（ピーク −12〜−33 dBFS）。
* 警告ダイアログは出ず、終了コードは 0、クラッシュレポートも出ていない。

認証済みライブラリの暗号化 state は、Kontakt が自分で保存したものなら GUI なしで読める。

### 8.3 CC1 と CC11（`sso_measure.py cc`、`sso_timbre.py`）

条件：ロングを 2.6 秒、velocity 90。音が落ち着いた 1.0〜2.4 秒を解析した。

* 「高域比率」は 1.4 kHz 以上の帯域が全体に占める割合（dB）。
* 「最大帯域変化」は、自分の総エネルギーで正規化したオクターブ帯域スペクトルを CC1 40 と 127 で比べた最大の差。音量だけを変える操作なら 0 dB になる。

| 楽器 | 音量 CC1 10→127 | 高域比率 CC1 10 / 40 / 70 / 100 / 127 (dB) | 最大帯域変化 CC1 40→127 | CC11 32→127 |
|---|---|---|---|---|
| Violins | +14.1 dB | −6.4 / −6.9 / −7.5 / −7.6 / −7.5 | 3.2 dB | 音量 12 dB、スペクトル変化 0.0 |
| Violas | +8.5 | −8.2 / −7.8 / −6.0 / −4.8 / −4.7 | 4.4 | 同上 |
| Celli | +12.4 | −15.1 / −15.2 / −15.5 / −15.6 / −15.5 | 2.6 | 同上 |
| Basses | +20.9 | −35.1 / −34.6 / −34.2 / −30.4 / −31.2 | 5.9 | 同上 |
| **Horns a2** | +17.4 | **−55.5 / −41.5 / −31.8 / −20.7 / −17.3** | **37.1** | 同上 |
| Flute | +18.2 | −22.1 / −9.5 / −9.4 / −10.6 / −10.2 | 11.6 | 同上 |
| Oboe | +15.6 | −18.2 / −16.0 / −15.8 / −18.4 / −18.4 | 3.8 | 同上 |
| Clarinet | +14.4 | −16.8 / −6.1 / −7.6 / −5.8 / −5.0 | 6.9 | 同上 |
| Bassoon | +18.2 | −31.6 / −30.8 / −31.3 / −29.4 / −29.6 | 4.0 | 同上 |
| **Trumpets a2** | +19.1 | −13.2 / −9.2 / −3.9 / −4.6 / −3.9 | **27.0** | 同上 |
| **Tenor Trombones a2** | +20.9 | −47.9 / −38.9 / −25.2 / −13.9 / −13.8 | **27.6** | 同上 |
| **Tuba** | +21.2 | −62.5 / −60.3 / −59.0 / −40.0 / −37.5 | **23.5** | 同上 |
| **Bass Trombone** | +18.7 | −46.8 / −36.3 / −24.9 / −21.8 / −20.2 | **16.2** | 同上 |

* **金管**：CC1 で本物の強弱層が入れ替わる。p では丸く、ff では明るい。BBC Discover は音量しか変わらなかったので、ここが最大の違い。
* **木管**：Flute と Clarinet は CC1 10→40 で明るくなる。それより上は主に音量。Oboe と Bassoon は変化が小さい。
* **弦**：層のクロスフェードはあるが（音色の変化 3〜6 dB）、音色差は小さい。音量の変化が主。サンプル名で見ると、弦のロングは pp / mf / ff の 3 層。
* **CC11**：どの楽器も純粋な音量（スペクトル変化 0.0 dB）。

### 8.4 ロングの立ち上がり（`sso_measure.py onset`、BBC の `measure_timing` と同じ方法）

条件：CC1 100、velocity 80、3 音の中央値。値は持続音のレベルまで −20 / −10 / −6 dB に達する時間。

| 楽器 | −20 dB | −10 dB | −6 dB |
|---|---|---|---|
| Violins | 37 ms | **70 ms** | 122 ms |
| Violas | 48 | 101 | 119 |
| Celli | 56 | 134 | 190 |
| Basses | 110 | 293 | 343 |
| Horns a2 | 40 | 87 | 117 |
| Horn Solo (Performance) | 28 | 67 | 94 |
| Flute / Oboe / Clarinet / Bassoon | 9 / 53 / 24 / 27 | 46 / 88 / 33 / 36 | 55 / 177 / 44 / 51 |
| Trumpets a2 / Tenor Trombones a2 | 12 / 69 | 44 / 138 | 76 / 209 |
| Tuba / Bass Trombone | 5 / 35 | 26 / 47 | 47 / 63 |

比較：BBC SO Discover は Violins I が −10 dB に 219 ms、−6 dB に 408 ms、Celli は −6 dB に 510 ms（`scripts/bbc.py` の記録）。
SSO の上 3 部の弦は −10 dB まで 70〜134 ms で、**BBC の 1/2〜1/3**。Basses だけは遅い（293 ms）。いまの BBC の描画で必要な「立ち上がりの補正」と「前倒し」は、SSO ではほぼ要らないか、ずっと小さくて済む。

### 8.5 ティンパニとハープ（`sso_measure.py perc`）

* **ティンパニ**：
  * サンプル目録（`.nkc` の名前）では `Timp_hit` だけで、15 音 × 7 層。**ロールのサンプルは無い**。マリンバとヴィブラフォンにはロールがある。
  * velocity 16→127 で、ピークは −45 → −9 dB、スペクトル重心は 300 → 1,300 Hz。音色の違う強弱層がある。
  * 同じ velocity の 8 連打では、2 打目以降の頭 30 ms の相関が 0.98〜0.999 で、**ラウンドロビンは無い**。
  * 秒 16 打の連打でロールを作ると、頭が揃わず（ピークのばらつき 23 dB）、機械的になる。
  * → **ロールは SSO Discover では作れない**。今の VPO3 のロール層を使い続けるか、VCSL などを試す。
* **ハープ**（Other - Harp）：
  * サンプル名では Harp_Norm が p / mf / f / ff の 4 層。
  * velocity 16→127 でピークは −58 → −18 dB。
  * 同じ velocity の連打は同じサンプル（相関 1.000）。

### 8.6 奏法の切替（キースイッチ、`sso_ks_probe.py`）

切替方式は既定のキースイッチのままで、GUI なしでも MIDI ノートで切り替わる。Violins（ch 1）で、キー k を押してから試験音を鳴らした結果：

* 0 = **Long**（持続）
* 8 = 短い音（持続 −27 dB、重心 2.0 kHz → **Spiccato** と推定）
* 15 = 短く暗い音（重心 1.1 kHz → **Pizzicato** と推定）
* 22 = 持続（**Tremolo** と推定）
* その他のキーは**無音**：製品版にしか無い「DEMO NOTE」奏法。

キーの位置は楽器ごとに違うはずなので、使う前に `sso_ks_probe.py` で楽器ごとに確かめる。または GUI で UACC（CC32）にして保存し直す。

### 8.7 決定性

`sso_measure.py det` で、16 チャンネル 48 音の同じ列を 2 つのプロセスで描画した。

* **ビット単位では一致しない**。差の RMS は信号の −81 dB、差のピークは −93〜−119 dBFS で、聴こえない大きさ。
* Piano Uno（暗号化なし）はビット単位で一致したので、Spitfire のスクリプト側の微小な揺らぎと思われる（未確認）。
* キャッシュを比較に使うなら、完全一致ではなく許容誤差で比べる必要がある。

### 8.8 サンプル目録から分かる強弱層（`out/sso_articulations.txt`）

`.nkc` に UTF-16 で残っているサンプル名から数えた。数が 1〜4 の項目は製品版の DEMO NOTE 用。

| 楽器 | 層 |
|---|---|
| Violins / Violas / Celli のロング（vib / nonvib） | pp / mf / ff の 3 層 |
| Basses のロング | p / mf / f |
| Spiccato | 3〜4 層、RR 2〜4 |
| Horns a2 のロング | pp / mp / mf / ff の 4 層、RR 2 |
| Trumpets / Tenor Trombones / Bass Trombone のロング | 4 層 |
| Tuba のロング | 3 層 |
| ソロ木管のロング | pp / mf / ff の 3 層 |
| 弦セクションの `leg-ints` | ff の 1 層だけで約 20 音程。DEMO NOTE 用で、セクションのレガートは使えない |

### 8.9 この曲（Jerusalem）での判定

1. **ティンパニのロール**：SSO Discover には無い。ロールは今の VPO3 のまま（または VCSL を試す）。単打には SSO も使える（7 層）。
2. **CC1 の強弱**：金管では本物。ホルン、トランペット、トロンボーンの p〜ff を CC1 で描けるのは BBC Discover に対する大きな改善。弦では効果が小さく、音色はほぼ同じで音量が変わる。
3. **立ち上がり**：弦（Vn / Va / Vc）と金管、木管が BBC より速い。いま後処理で補っている「遅い立ち上がり」の問題は SSO ではほぼ解消する（Basses を除く）。
4. **Horns a2、ソロ木管、ハープ**：
   * Horns a2：4 層で CC1 の音色変化が最も大きい。人数は a2 なので、a4 相当には 2 回重ねるか BBC と併用する。
   * ソロ木管：Fl / Ob / Cl / Bn とも 3 層で、立ち上がりが速い。Parry の譜の各 2 本は、ソロのパッチを 2 つ立てれば実際の人数になる。
   * ハープ：4 層。
5. **GUI なしの運用**：可能。`states/sso_main.state` を読むだけで 16 楽器が使える。奏法はキースイッチ（MIDI ノート）で切り替える。

### 8.10 画面やポインターを奪わずに state を作る（2026-11-28 08:00 頃に検証）

ユーザーから「画面全体やポインターを奪わず、ウィンドウ内で完結する操作にしたい」と要望があったので試した。

* **できる操作**：`KSSOHost.app` で開いた Kontakt のウィンドウには、画面操作ツールの裏から操作する方式（`app_*`）で次の操作が届いた。どれもウィンドウを前に出さず、ポインターも動かさない（操作の前後でシステムのポインター位置を確認した）。
  * ライブラリのタイルをクリックする
  * プリセット一覧をスクロールする
  * プリセットをダブルクリックして楽器を読み込む
  * 左上の閉じるボタンを押す（→ state が保存される）
* **アクセシビリティ情報は不要**：Kontakt は相変わらず何も公開していないが（要素 0 個）、座標指定のクリックがそのまま届く。Qt のアクセシビリティを有効にする環境変数は効果が無く、不要だった。
* **できない操作**：別ウィンドウとして開くもの。MIDI チャンネルのプルダウンメニューや、初回起動時の「What's New」の表示がこれに当たり、裏からのクリックもキー入力も拒否される。最初の試行で拒否されたのは「What's New」が出ていたため。
* **自動割り当ては効かない**：Kontakt の設定 `midiChannelAssignmentK76` を 0 にしても 1 にしても（振り替え先の `fake_home/` の設定だけで試し、試験後に元に戻した）、ブラウザのダブルクリックで読み込むと MIDI は Omni のままだった。

**結論：楽器 1 つにつき state 1 つ（MIDI は Omni）にすれば、画面を奪わずに作れる。**

* 手順：`open -n KSSOHost.app --args capture <名前>` → SSO Discover のタイルをクリック → 一覧をスクロール → 楽器をダブルクリック → 閉じる。
* 描画では Kontakt を楽器ごとに 1 インスタンス立て、それぞれの state を読む（stem を楽器ごとに出す今の構成と合う）。
* 試作：`states/sso/bass_clarinet.state`、`states/sso/piccolo.state`。どちらも新しいプロセスで GUI なしで鳴った（`sso_state_probe.py`）。
  * Bass Clarinet：MIDI 36〜55 で −23〜−28 dBFS
  * Piccolo：MIDI 79〜96 で −23〜−31 dBFS。72 は音域外
* 16 楽器を 1 つにまとめた `states/sso_main.state` は、チャンネルの割り当てにメニュー操作が要るため、作り直すなら画面全体の操作が要る。いまの state はそのまま使える。

**全 33 楽器の state を作成（2026-11-28 08:05〜08:25、すべて裏からの操作）**

`states/sso/` に、SSO Discover のプリセット 33 個すべてを 1 楽器ずつ保存した（MIDI は Omni）。

| 分類 | state |
|---|---|
| 弦 | violins, violas, celli, basses, solo_violin |
| 木管 | piccolo, flute, oboe, cor_anglais, clarinet, bass_clarinet, bassoon, woodwind_ensembles |
| 金管 | horns_a2, horn_solo, trumpets_a2, tenor_trombones_a2, bass_trombone, tuba |
| 打楽器・鍵盤 | timpani, glockenspiel, xylophone, marimba, vibraphone, tubular_bells, celeste, grand_piano, harp, drums_high, drums_low, metal, toys |
| アンサンブル | mixed_ensembles |

* **手順の道具**：
  * `next_capture.sh <名前>`：前の画面が閉じて保存されるのを待ち、次の画面を開いてウィンドウ番号を出す。
  * `redirect/kwin`：Kontakt の画面のウィンドウ番号を調べる。
  * あとはタイルのクリック → 一覧のスクロール（1 段で約 40 px）→ ダブルクリック → 閉じる、の 3 回の操作で 1 楽器。
* **途中で見つかった制約**：裏からのクリックは、Kontakt のウィンドウが**他のアプリのウィンドウに隠れていると拒否される**。ユーザーが Brave をほぼ全画面で前面に出したとき、Celli で止まった。別の Space に置かれたときも同じ。
* **対策（ユーザーの了承済み）**：
  * `redirect/alert.m` に `KSSO_FLOAT=1` の機能を足した。Kontakt の画面を 1 秒ごとに `-orderFrontRegardless` で前に出す。アプリはアクティブにならず、キーボードとポインターはユーザーのまま。
  * `next_capture.sh` はこの設定付きで起動する。
  * 先に試した `NSFloatingWindowLevel` は、画面操作ツールの一覧からウィンドウが消えるので使えなかった。
* **確認**：`sso_verify_all.sh` で、33 個すべてを新しいプロセスで GUI なしに読み込み、MIDI 24〜96 を 6 半音おきに鳴らした（結果は `out/sso_verify_all.txt`）。
  * **33 個すべてが鳴った**。ピークは −8〜−26 dBFS。クラッシュレポートは出ていない。
  * 弦 3 部は 2/13 音しか鳴らなかったが、これは試験の最初の音 MIDI 24 がキースイッチで、製品版専用（無音）の奏法に切り替わったため。MIDI 36 から鳴らし直すと音域内はすべて鳴った：Violins 60〜90、Violas 48〜90、Celli 36〜78。
  * 打楽器（drums / metal / toys）は特定の鍵盤にだけ音があるので、鳴った音の数が少ないのは正常。

### 8.11 キースイッチと MIDI で操作できる項目（2026-11-28 09 時台、GUI なしで測定）

**キースイッチ**（`sso_ks_map.py`、`sso_ks_check.py`。C-2 = 0）：

* 判定のしかた：キーを押したあと試験音を 2 つ（5 度離して）鳴らし、2 つとも鳴ればそのキーは Discover の奏法と判定した。製品版にしかない「DEMO NOTE」の奏法は、プレビューの 1 音しか鳴らないか、無音になる。
* 間のキーはどれも DEMO NOTE 用。
* 結果は `out/ksmap/*.json` と `run.log`。

| 楽器 | Long | Short（Spiccato / Staccato） | Pizzicato | Tremolo |
|---|---|---|---|---|
| Violins | 0 | 8 | 15 | 22 |
| Violas / Celli | 0 | 7 | 14 | 21 |
| Basses | 0 | 5 | 11 | 16 |
| Flute | 0 | 7 | | |
| Piccolo | 0 | 6 | | |
| Oboe | 0 | 5 | | |
| Clarinet | 0 | 3 | | |
| Bass Clarinet | 0 | 2 | | |
| Bassoon | 0 | 6 | | |
| Horns a2 | 0 | 5 | | |
| Trumpets a2, Tenor Trombones a2, Bass Trombone, Tuba | 0 | 4 | | |

* **キースイッチが無いパッチ**：Horn Solo / Solo Violin / Cor Anglais（Performance パッチ）、Timpani、Harp、鍵盤打楽器。
* **ティンパニの鍵盤のずれ**：実音 P を鳴らすには鍵盤 P + 12 を押す。鍵盤 48〜72 が実音 C2〜C4。鍵盤 84〜109 は同じサンプルの繰り返し（二本指で叩くための配置）で、ロールの代わりにはならない（相関 0.99）。

**CC**（`sso_cc_probe.py`。Violins と Horns a2 で、各 CC を 0 と 127 にして比べた）：

| CC | 働き |
|---|---|
| CC1 | Dynamics |
| CC7 | 音量 |
| CC11 | Expression。音量だけ |
| CC17 | Release（127 でリリースが長い） |
| CC21 | Vibrato（Violins で揺れの幅 +16 cent） |
| CC23 | 既定値が 127 の音量型のつまみ（100 で −5 dB、0 で無音）。送らなければ影響は無い |

* Tightness を動かす CC は見つからなかった。

## 9. 本番用の描画モジュール `scripts/sso.py`（2026-11-28、親セッションの依頼）

親セッション（Jerusalem 本体）の依頼で、`scripts/sso.py`（新規）と `libraries/SSO_states/`（17 楽器の state と `calib.json`）を作った。既存の `scripts/` は変更していない。コミットもしていない。

**API**（`scripts/` から import する。bbc.py と同じ使い方）：

* `PRESETS`：31 個。`sso_<楽器>` がロング、`sso_<楽器>_stacc` がショート。
  * 楽器は violins / violas / celli / basses / flute / piccolo / oboe / clarinet / bassoon / horns_a2 / trumpets_a2 / tenor_trombones_a2 / bass_trombone / tuba。
  * ほかに sso_horn_solo / sso_timpani / sso_harp。
* `render_job(preset, midi, out_wav, end_s, tail_s=3.0) -> peak`：
  * ジョブ MIDI（1 トラック、120 bpm / 960 tpq）を、`krun.sh` 経由の別プロセスで描画する。
  * キースイッチを t = 0 に足し、ティンパニは鍵盤を +12 ずらす。
  * 出力は 44.1 kHz ステレオ float の WAV（end_s + 尾 3 秒）。
  * `ProcessPoolExecutor` から呼べる。
* `level_to_cc(preset, level_db, pitch=None) -> (cc1, cc11)`
* `level_to_vel(preset, level_db, pitch=None) -> velocity`
* `uses_velocity(preset)`
* `advance_ms(preset)`
* `ff_level_dbfs(preset)`
* 確認用のコマンド：`python scripts/sso.py info` と `python scripts/sso.py test [-jN] [preset…]`

**強弱の扱い**（`sso_calibrate.py`：楽器ごとに 5 音高、ショートは 4 回、ロングは 2 回の打鍵の平均）：

* **ロング**：CC1 が強弱の層を切り替えながら音量も変える（CC1 0〜127 で 12〜42 dB）。velocity は効かない。
  * `level_to_cc` は「CC1 だけで目標の音量に届く値」を選ぶので、層が強弱記号に合う。足りない分や余る分は CC11 で調整する。
  * Violas / Celli / Piccolo の pp は、CC1 = 0 でもまだ大きすぎるので CC11 で下げる。
* **ショート、ティンパニ、ハープ**：velocity が層と音量を決め、CC1 は効かない。`level_to_vel` で velocity を決め、残りを CC11 で調整する。
* **CC11**：どのパッチでも 20·log10(v/127)。ハープだけ 40·log10(v/127)。
* **層をまたぐ所の音量の落ち込み**（ファゴット、フルート、チューバ、ホルンで 1〜3 dB）は、右から取った最小値で曲線を単調にして扱っている。ff は必ず CC1 = 127 になる。
* **音高の指定**：層の音量は音高で数 dB 変わる。`pitch` を渡すと、その音高の曲線を補間して使う。

**自己試験**（`out/sso_selftest.log`。校正に使っていない音高で pp / mf / ff を鳴らし、ff との差を測った）：

* 31 プリセットのほとんどで目標 ±3 dB に収まった。
* 外れが大きいもの：Bassoon ロングの pp（−11.8、目標 −17.5）、Violas ロングの pp と mf（+3.9 / +3.2 dB）、ショートの一部（±3〜4 dB）。
* 2 プロセス並列で 31 件を 89 秒。1 件あたり 5〜6 秒で、うち約 4.5 秒は Kontakt の起動。
* 実際のジョブ `bn.1`（142.5 秒）は 8.2 秒で描画できた。

**立ち上がり**（`advance_ms`。ロングは CC1 64、5 音高の中央値で、−10 dB までの時間）：

| 楽器 | ロング (ms) | ショート (ms) |
|---|---|---|
| Violins | 75 | 41 |
| Violas | 122 | 37 |
| Celli | 132 | 32 |
| Basses | **231** | 37 |
| Flute | 43 | 41 |
| Piccolo | 56 | 27 |
| Oboe | 92 | 27 |
| Clarinet | 25 | 31 |
| Bassoon | 38 | 12 |
| Horns a2 | 89 | 20 |
| Horn Solo | 22 | |
| Trumpets | 33 | 18 |
| Tenor Trombones | 78 | 34 |
| Bass Trombone | 68 | 50 |
| Tuba | 43 | 40 |
| Timpani | | 28 |
| Harp | | 16 |

* 強弱と音高でばらつく。たとえば Violins は pp 190 / mf 125 / ff 55 ms、Celli と Tenor Trombones は 150〜280 ms。

**並列実行**：

* 1 プロセスあたりメモリは最大 1.4 GB、CPU は 1 コア未満。
* 2 並列で、結果が単独で実行したときとビット単位で一致することを確かめた。
* 3 並列以上は試していない（この Mac は 40 GB で 16 スレッド。4 並列までなら余裕があると思われる）。
* 複数のプロセスが同じ振り替え先の設定（`fake_home/`）を書いても壊れなかった（`plutil -lint` で OK）。

**制約**：

* ティンパニのロールが無い。ラウンドロビンも無い。
* Basses のロングは立ち上がりが遅い（約 230 ms）。
* セクションのレガートが無い。Violins 2 が無い。Horns は a2。
* 2 つのプロセスで描画した結果はビット単位では一致しない（差は −81 dB）。
* Tightness は CC から操作できない。
* state は Kontakt 8.14.1 と、この Mac の SSO の認証に依存している。Kontakt を更新したら `sso_verify_all.sh` で確かめる。
* 動かすには `research/kontakt_sso/` の `krun.sh` / `redirect.dylib` / `kexit.py` が要る。

**途中の誤りの訂正**：

* 校正の途中で、「並列で描画するとサンプルの読み込みが間に合わず音が抜ける」と疑った。実際は `sso_calibrate.py` に 2 楽器を渡したとき、1 つ目の楽器のエンジンを使い回していたのが原因だった。2 つ目の Horns は Violins の音で測られていた。
* 1 プロセス 1 楽器に直したあとは、並列でも単独でも結果が一致する。

## 6. ファイル（すべて `research/kontakt_sso/`）

| ファイル | 内容 |
|---|---|
| `ksso.py` | **試作**：`capture`（GUI で 1 回だけ state を作る）、`test`、`render`、`render_midi()` |
| `krun.sh` | `redirect.dylib` を挟んで Python を起動する（警告の自動応答、テスト中の設定書き込みの振り替え） |
| `redirect/redirect.c`, `redirect/alert.m`, `redirect/redirect.dylib` | パスの振り替え、ファイル操作のログ、NSAlert の自動応答 |
| `nitree.py`, `fastlz.py`, `kmulti.py`, `kstate.py`, `nkm_state.py`, `build_multi.py` | NI コンテナの解析、展開と再圧縮、マルチの組み立て |
| `kdebug.sh`, `kdbg.py` | lldb で Kontakt の読み込みエラー文字列と状態コードを取る |
| `probe_kontakt.py`, `load_test.py`, `poll_load*.py`, `play_test.py`, `det_test.py` | 試験用スクリプト |
| `states/pianouno_multi.state` | 自作マルチの state（GUI なしで鳴ることの証明） |
| `out/det_pu_*.wav` | 決定性試験の描画（Piano Uno） |
| `out/cpr_state_*.bin`, `states/cpr_ats_*.state` | Cubase プロジェクトから読み出した Kontakt の state（プロジェクト本体は変更していない） |
| `out/sso_manual.txt` | 公式マニュアル PDF から取り出したテキスト（参照用） |
| `kexit.py` | Kontakt を読み込むスクリプトの終了処理（`os._exit`。終了時のクラッシュを避ける） |
| `KSSOHost.app`, `redirect/kssohost.c` | 起動用アプリ。Kontakt の画面を開く Python プロセスにアプリ識別子を付け、画面操作ツールから扱えるようにする。使い方：`open -n KSSOHost.app --args capture <name>` |
| `states/sso_main.state` | **SSO Discover 16 楽器の state**（Kontakt が保存したもの。チャンネル割り当ては §8.1） |
| `sso_measure.py` | SSO の実測：`check` / `cc` / `onset` / `perc` / `det` |
| `sso_timbre.py` | CC1 / CC11 のオクターブ帯域スペクトル比較 |
| `sso_ks_probe.py` | キースイッチの位置を GUI なしで探す |
| `out/sso/*.wav`, `out/sso/*.json` | 実測の描画と数値 |
| `out/sso_sample_names.txt`, `out/sso_articulations.txt` | `.nkc` から読んだサンプル名と、奏法・強弱層・RR の集計 |
| `states/sso/*.state`, `sso_state_probe.py` | **SSO Discover 全 33 楽器の state**（1 楽器ずつ、MIDI は Omni。画面を奪わずに作成、§8.10）と、その確認用スクリプト |
| `next_capture.sh`, `redirect/kwin`, `redirect/kwin.swift` | 裏からの操作で state を作るための補助：前の画面が保存されるのを待ち、次の画面を最前面に開いてウィンドウ番号を出す |
| `sso_verify_all.sh`, `out/sso_verify_all.txt` | 全 state を GUI なしで読み込んで鳴らす確認と、その結果 |
| `sso_ks_map.py`, `sso_ks_map_all.sh`, `sso_ks_check.py`, `out/ksmap/` | キースイッチと鳴る鍵盤の地図（§8.11） |
| `sso_cc_probe.py`, `out/ksmap/*_cc.json` | どの CC が何を動かすか（§8.11） |
| `sso_calibrate.py`, `out/calib_all.log`, `out/sso_selftest.log` | `scripts/sso.py` 用の音量と立ち上がりの校正、自己試験の結果（§9） |
| `next_view.sh`, `ksso.py view` | state を表示だけする（画面のロック中や、state を先に読み込んだ表示では画像が取れなかった） |
| （外）`scripts/sso.py`, `libraries/SSO_states/` | 本番用の描画モジュールと、17 楽器の state と `calib.json`（§9。親セッションの依頼で新規作成） |
| `states/ax_probe.state` | 裏からの操作を試したときの副産物（Bass Clarinet、Omni） |
| `out/kontakt8_fakeprefs_backup.plist` | §8.10 の試験の前に取った `fake_home/` の設定の控え（試験後にこれで元に戻した） |

## 7. 調査中にこのフォルダの外で起きた変更（報告）

調査の初期、振り替えを入れる前（08:36〜08:51）に Kontakt 8 を起動したため、Kontakt が初回起動時の通常の動作として次を作った・書き換えた：

* `~/Library/Application Support/Native Instruments/Kontakt 8/`（komplete.db3、user_config.db3、default/ など）を新規作成。移動しようとしたが権限で拒否されたので、そのまま残してある。
* `~/Library/Preferences/com.native-instruments.Kontakt 8.plist` を新規作成（既定値のみ）。
* `~/Library/Caches/Kontakt 8/` を新規作成。
* Native Access の `pal.db` の `inst_state` に Kontakt 8 付属コンテンツの 9 行を追加。
* `~/Library/Application Support/Native Instruments/Shared/favorites.db3` の -wal / -shm を作り直した（SQLite の通常処理。本体は不変）。

08:52 以降の私の試験は、これらをすべて `fake_home/` に振り替えている。12:03 に作られた `~/Library/Application Support/Native Instruments/Kontakt 7/` と `/Users/Shared/Native Instruments/installed_products/` は、ユーザーの chown の直後に振り替えなしで Kontakt を起動した確認の実行で作られたもの（crash_check セッションのメモによる。私の実行は振り替え付き）。
Kontakt と Native Access の設定、プラグイン設定、`scripts/` `midi/` `renders/` `stems/` `docs/` `libraries/` には手を入れていない。

**2026-11-28 の実測で起きた外部の変更**（すべて Kontakt の通常動作。`out/fileops.log` で確認）：

* SSO Discover の `Samples/*.nkc`（サンプルの場所のキャッシュ）11 個を、Kontakt が 07:23〜07:35 に書き直した。サンプル本体（`.nkx`）は変わっていない。
* `Piano Uno 1.0.nkc` を 07:20 に書き直した（8.14.1 での再確認のとき）。
* `~/Library/Application Support/Native Instruments/Shared/favorites.db3` の -wal / -shm を更新した。本体は 2022 年のまま。
* Kontakt のブラウザが、他のライブラリの画像などを `/var/folders/…/T/` の一時フォルダに展開した。
* ほかのユーザー設定は `fake_home/` に振り替えた。Kontakt を 8.14.1 に更新したのはユーザー（Native Access）。

情報源：[SSO Discover インストール手順](https://support.spitfireaudio.com/en/articles/12769367-how-do-i-install-spitfire-symphony-orchestra-discover)、[SSO Discover FAQ](https://support.spitfireaudio.com/en/articles/12808705-spitfire-symphony-orchestra-discover-faq)、[ユーザーマニュアル PDF](https://www.spitfireaudio.com/cdn/shop/files/Spitfire_Symphony_Orchestra_Discover_User_Manual_243f9566-7728-418c-bff3-7de6bf0d37a3.pdf)、[製品ページ](https://www.spitfireaudio.com/products/spitfire-symphony-orchestra-discover)
