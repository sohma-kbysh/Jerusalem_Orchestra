# Kontakt 版 Spitfire Symphony Orchestra Discover（SSO Discover）調査報告

調査日：2026-11-27　対象：`/Volumes/Logitec1TB-SSD/Spitfire/Spitfire Symphony Orchestra - Discover/`
Kontakt 8.7.2（VST3）、DawDreamer 0.9.0（共有 venv）、Intel iMac / macOS 26。数値はすべてこの Mac での実測です
（「マニュアル」とあるものは Spitfire 公式マニュアルの記載）。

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

**必要な作業（順番）**

1. ユーザー：Native Access で SSO Discover を認証・登録する（§1）。
2. ユーザー（1 回だけ、GUI）：`./krun.sh ksso.py capture sso_violins` などを実行し、開いた Kontakt の画面に .nki をドラッグする。奏法を固定（Articulation lock）するか UACC にし、マイクを決めてウィンドウを閉じる。対象は Vn / Va / Vc / Cb / Horns a2 / Horn Solo、必要なら Tp / Tb。
3. 私：保存された state を GUI なしで再読込できるか確認する（ここが最大の未知数）。そのうえで CC1 と音色、CC11、立ち上がり、決定性、全 1,276 音の抜けを BBC と同じ方法で測る。
4. 採用するなら：`sources.py` に新しい音源として足す。DYLD 変数はプロセス起動時にしか効かないので、ジョブごとにサブプロセスで `krun.sh` 経由で起動し、`os._exit(0)` で終える。
5. 注意：別セッションの報告では、この SSD の古いファイル（2016〜2021 年の VST）が壊れていた。SSO のサンプルには照合用のハッシュが無いので、読み込みと全音域の描画で確かめる。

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

## 7. 調査中にこのフォルダの外で起きた変更（報告）

調査の初期、振り替えを入れる前（08:36〜08:51）に Kontakt 8 を起動したため、Kontakt が初回起動時の通常の動作として次を作った・書き換えた：

* `~/Library/Application Support/Native Instruments/Kontakt 8/`（komplete.db3、user_config.db3、default/ など）を新規作成。移動しようとしたが権限で拒否されたので、そのまま残してある。
* `~/Library/Preferences/com.native-instruments.Kontakt 8.plist` を新規作成（既定値のみ）。
* `~/Library/Caches/Kontakt 8/` を新規作成。
* Native Access の `pal.db` の `inst_state` に Kontakt 8 付属コンテンツの 9 行を追加。
* `~/Library/Application Support/Native Instruments/Shared/favorites.db3` の -wal / -shm を作り直した（SQLite の通常処理。本体は不変）。

08:52 以降の私の試験は、これらをすべて `fake_home/` に振り替えている。12:03 に作られた `~/Library/Application Support/Native Instruments/Kontakt 7/` と `/Users/Shared/Native Instruments/installed_products/` は、ユーザーの chown の直後に振り替えなしで Kontakt を起動した確認の実行で作られたもの（crash_check セッションのメモによる。私の実行は振り替え付き）。
Kontakt と Native Access の設定、プラグイン設定、`scripts/` `midi/` `renders/` `stems/` `docs/` `libraries/` には手を入れていない。

情報源：[SSO Discover インストール手順](https://support.spitfireaudio.com/en/articles/12769367-how-do-i-install-spitfire-symphony-orchestra-discover)、[SSO Discover FAQ](https://support.spitfireaudio.com/en/articles/12808705-spitfire-symphony-orchestra-discover-faq)、[ユーザーマニュアル PDF](https://www.spitfireaudio.com/cdn/shop/files/Spitfire_Symphony_Orchestra_Discover_User_Manual_243f9566-7728-418c-bff3-7de6bf0d37a3.pdf)、[製品ページ](https://www.spitfireaudio.com/products/spitfire-symphony-orchestra-discover)
