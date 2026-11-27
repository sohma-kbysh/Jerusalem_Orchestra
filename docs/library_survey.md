# 無料で使える高品質オーケストラ音源の調査（BBC SO Discover 級）

調査日：2026-11-28　対象プロジェクト：`/Volumes/Logitec1TB-SSD/Music/Jerusalem_Orchestra`

## 0. 前提と読み方

* **読み取りと検索だけ**を行った。ダウンロード、インストール、購入、サインイン、登録、ライセンスの変更は一切していない。
  Native Access にも Muse Hub にもログインしていない。HALion / VST Sound のコンテンツは（保護されている可能性があるため）ファイル名を見ただけで、中身は取り出していない。
* 環境：Intel iMac（x86_64）、macOS 26（Darwin 25.6）、Kontakt 7/8 は **Player 版**、描画は DawDreamer（VST3）と sfizz（SFZ）。
* 印の意味：**【実機】** この Mac で確認、**【Web】** 公式ページや記事の記載、**【未確認】** 読めなかった、または確かめられなかった。
* **品質評価の限界**：BBC SO Discover と同じ条件で聴き比べた独立レビューは見つからなかった（VI-Control に Berlin Free Orchestra と BBCSO Discover の比較スレッドがあるが、403 で読めなかった）。
  下の「品質評価」は、仕様（ダイナミクス層、ラウンドロビン、マイク）と、紹介記事・レビューの言葉に基づく。**最終判断は同じフレーズを各音源で鳴らして耳で比べること。**

---

## 1. 結論（まず読む部分）

### 1.1 最初の一手：すでに SSD にある SSO Discover を認証する

`/Volumes/Logitec1TB-SSD/Spitfire/Spitfire Symphony Orchestra - Discover`（5.3 GB、Kontakt Player 用）は**ダウンロード済みで、未登録**。
追加のダウンロードは要らない。ユーザーが Native Access で **Add Serial → Add Product** を行えば使えるようになる（手順は `research/kontakt_sso/REPORT.md` §1）。
BBC SO Discover の弱点（強弱でサンプルが変わらない、立ち上がりが遅い）に対して、SSO Discover は**ダイナミクスが収録した強弱層のクロスフェード**（CC1、最大 4 層。公式マニュアルと Spitfire の比較表の記載で、この Mac ではまだ実測していない）で、弦・金管・木管・ティンパニ・ハープが 1 つで揃う。
弱点：セクション弦にレガートが無い、Violins 2 が無い、Horns は a2。

### 1.2 セクション別の推奨 3 つ（試す順）

| セクション | 1 位 | 2 位 | 3 位 | 補足 |
|---|---|---|---|---|
| **弦** | **SSO Discover**（導入済み・要認証）。Vn a16 / Va a12 / Vc a10 / Cb a8、Solo Violin のレガート | **Berlin Free Orchestra**（Orchestral Tools、SINE Player、約 3 GB）。弦はアンサンブルとソロ、強弱 2 層まで | **LUX Orchestral Strings Elements**（Sonuscore、Kontakt Player）。5 部、4 奏法、製品版と同じ録音 | 現行の BBC SO Discover 弦と VPO3 は継続可。Muse Strings は未導入で MuseScore 専用のため後回し |
| **木管** | **SSO Discover** のソロ木管（Flute / Oboe / Clarinet / Bassoon / Piccolo / Bass Clarinet、Cor Anglais のレガート）。Parry の譜は各 2 本なので、ソロを 2 つ立てれば「実際の人数」になる | **Berlin Free Orchestra** のソロ（Bass Clarinet と Contrabassoon を含む。個々の楽器名は未確認） | **The Orchestra Elements**（Sonuscore、約 4 GB）の木管 8〜12 奏法 | すでに Muse Woodwinds（MuseScore 描画）と BBC SO a3 も試作済み（制作ノート 13 節） |
| **金管** | **SSO Discover**（Horns a2、Trumpets a2、Tenor Trombones a2、Bass Trombone / Tuba ソロ、Horn Solo のレガート） | **Berlin Free Orchestra** の金管（アンサンブルとソロ。強弱 2 層まで） | **The Orchestra Elements** の金管 8〜9 奏法 | 現行の BBC SO Discover 金管（Horns a4）は人数の点で SSO より有利 |
| **打楽器・ティンパニ・ハープ** | **SSO Discover**（Timpani、Harp、Celeste、Glockenspiel、Tubular Bells ほか） | **VCSL / VSCO 2 CE**（CC0、SFZ）。VCSL にティンパニ 2 セットと Concert Harp。sfizz で完全にヘッドレス | **BBC SO Discover**（導入済み。Timpani は Short Hits のみ＝ロール無し、Harp、Celeste） | **ティンパニのロールの有無は SSO・VCSL・VSCO とも未確認**。本曲はロールを使うので、最初に確かめる |

合唱とオルガンは現状の VPO3 合唱、VCSL Pipe Organ、Burea Church で足りている。追加するなら The Orchestra Elements の Choir / Harp（未試聴）。

### 1.3 見送るもの（理由は §4）

* **Muse Strings / Muse Choir**：Muse Sounds は **MuseScore Studio の中でしか鳴らせない**（公式 FAQ）。この Mac には Muse Strings は未導入（空フォルダだけ）。Muse Hub のサインインに過去に失敗している。
* **Vienna の無料バンドル**：Big Bang Orchestra Free Basics などの小品集で、iLok アカウントとニュースレター登録が要る。
* **ProjectSAM The Free Orchestra**：映画向けのクラスターやスタッカートが中心で、讃美歌編曲には向かない。
* **NI Symphony Essentials Collection**：有料（$399）。ここでは候補に入れない。

---

## 2. この Mac にすでにあるもの

### 2.1 プラグイン

| プラグイン | 場所と形式 | 中身・用途 |
|---|---|---|
| **BBC Symphony Orchestra** | `/Library/Audio/Plug-Ins/{VST3,Components,VST}`。x86_64 と arm64 のユニバーサル【実機】 | **BBC SO Discover**。サンプルは `/Volumes/Logitec1TB-SSD/Spitfire/Spitfire Audio - BBC Symphony Orchestra`（229 MB）。`bbc.py` が NKS の状態から GUI なしで鳴らす（実績あり）。2026-11-28 に 1.10.0 → **1.15.0** に更新（Spitfire App 3.4.17 の Repair）。全 29 パートを描き直して旧版の描画と一致（相関 1.0000、差は -150 dB 以下）を確認し、以後は最新版を使う。1.10.0 の控えは `~/Music/Plugin rollback/` |
| **Kontakt 7 / Kontakt 8**（および旧 Kontakt） | VST3 / AU。**Player 版**（KP7 / KP8）【実機・kontakt_sso 調査】 | 管弦楽のライブラリは **SSO Discover だけ**（2026-11-28 に Native Access で登録済み。Kontakt 8 は 8.14.1、Native Access は 3.26.0） |
| **LABS** | VST3 / AU / VST2、`LABS.app` | LABS Strings、Strings 2、Frozen Strings、Scary Strings、Choir、Amplified Cello Quartet、ピアノ類（SSD に 3.3 GB）。演出用で、フル編成の代わりにはならない |
| **sforzando** | VST3 / AU / VST2、`sforzando.app` | SFZ プレーヤー。本プロジェクトは `sfizz_render` を使う |
| **UVI Workstation** | AU / VST、`UVIWorkstation.app` | `/Library/Application Support/UVISoundBanks` にあるのは `Falcon Preset Tour.ufs` だけ（管弦楽なし。他の場所のバンクは探していない） |
| **RomPlay 2**（Maize Sampler 系、`com.maizesoft.MSP`） | VST3 / AU / VST2 | 旧 Maize 形式用。`~/Library` に Sketch Piccolo、Sketch Chromatic Perc。SSD の `VST/` の Sketching Orchestra と VSCO2 Orchestra は**破損**（ssd-plugins セッションの所見）で、当てにできない |
| **HALion Sonic SE / Groove Agent SE** | `/Library/Application Support/Steinberg/Components/*.vst3`（`/Library/Audio/Plug-Ins/VST3` ではない） | 内蔵は GM 系の HS Strings 01、HS Brass 01、HS Winds 01、HS Choir 01、HS Pipe Organ 01、HS Trumpet / Trombone など【実機・ファイル名のみ】。BBC SO 級ではないと見る（聴いていない） |
| Padshop、Retrologue、Reaktor、Piapro Studio、VOCALOID5、Synthesizer V ほか | — | シンセと歌声合成。オーケストラには使わない |

### 2.2 コンテンツ

| 場所 | 中身 |
|---|---|
| `/Volumes/Logitec1TB-SSD/Spitfire/` | BBC SO（229 MB）、LABS（3.3 GB）、**Spitfire Symphony Orchestra - Discover（5.3 GB、2026-11-28 に登録済み）** |
| `/Users/Shared/` の NI ライブラリ | Kontakt Factory Selection（Band / Synth / Urban Beats / Vintage / World。**Orchestral カテゴリは無い**）、Play Series Selection（Analog Dreams、Ethereal Earth、Hybrid Keys）、Expansions Selection、Kinetic Treats ほか。管弦楽なし |
| Muse Hub（`~/Library/Application Support/Muse Hub/Downloads/Instruments`） | Muse Woodwinds（17 種、4.4 GB）、Muse Harp（158 MB）、Free Vienna Bass Trombones a9（40 MB）。**Muse Strings は空フォルダのみで未導入**【実機】 |
| `Jerusalem_Orchestra/libraries/` | VPO3（698 MB）、VCSL_PipeOrgan、Burea_Church（Grand Orgue 形式、1.5 GB）、GeneralUser GS、`BBCSO_states/` |
| `/Library/Application Support/Steinberg/Content/` | HALion / Groove Agent / VST Sound（合計約 24 GB）。大半はドラム、ループ、シンセ |

### 2.3 セクション別の現状

| 区分 | 使える音源（この Mac） | 状態・弱点 |
|---|---|---|
| 弦 | BBC SO Discover（5 部）、VPO3、HS Strings | Discover は強弱で音色が変わらず、立ち上がりが遅い（制作ノート 12 節）。SSO Discover は 2026-11-28 に登録済み（測定は kontakt-sso-check セッション） |
| 木管 | VPO3、BBC SO Discover a3、Muse Woodwinds | VPO3 が現行。Muse は MuseScore 経由で、CC やヒューマナイズが効かない |
| 金管 | BBC SO Discover、VPO3、VSL Bass Trombones a9（Muse） | Discover は強弱で音色が変わらない |
| ティンパニ・打楽器 | VPO3 のティンパニ（ロール層）、BBC SO Discover（Timpani **Short Hits のみ**、Marimba / Xylophone / Glockenspiel / Tubular Bells） | BBC にはロールが無い。Spitfire の比較表は Discover に打楽器を載せていないが、手元の NKS には入っている【実機】 |
| ハープ | BBC SO Discover（Harp and Celeste、Short Sustained）、Muse Harp | — |
| 合唱・オルガン | VPO3 合唱、LABS Choir、VCSL Pipe Organ、Burea Church | — |

---

## 3. 候補一覧

### 3.1 内容・ライセンス・サイズ・品質

| 名前 | 収録 | ライセンス（個人の音楽制作） | サイズ | 品質評価（出典は §4） |
|---|---|---|---|---|
| **SSO Discover**（導入済み） | 44 楽器・74 奏法。弦、木管、金管、打楽器、ハープ、ピアノ。ソロ 11、レガート 3 | 無料（メール購読者向け）。インストールは同時 2 台まで。商用可否の文言は読めず【未確認】 | 5.68 GB（実機 5.3 GB） | ○ 第一印象の記事は好評。ダイナミクスは最大 4 層・RR 最大 2（BBC は 1 層）。独立した聴感比較は無い |
| **BBC SO Discover**（現行） | 弦 5 部、木管 a3、金管、ティンパニ、ハープ、鍵盤打楽器、ピアノ | 無料（2022-07 から即時ダウンロード） | 約 0.2〜0.36 GB | ◎ Sound On Sound「knocked it out of the park」。1 層・RR なし・1 マイク |
| **Berlin Free Orchestra** | ソロ 20、アンサンブル 13、67 奏法、レガートソロ 4。弦、木管、金管、打楽器（ハープと合唱は記載なし） | OT の標準 EULA。作品の制作は妨げないと読める。無料版固有の条項は読めず【未確認】 | 6.4 GB 未圧縮、導入後約 3 GB | ○ 仕様は有望（OT の Berlin 系）。2 層・RR 2 だが、フォーラムに「同じ音が出るだけ」との指摘。独立レビューなし |
| **LUX Orchestral Strings Elements** | 5 部の弦。sustain、spiccato、tremolo、sul pont. tremolo | 商用の映画・TV・ゲームで使える（Sonuscore の FAQ） | 記載なし【未確認】 | ○ 製品版 LUX と同じ録音・ミックス（Production Expert）。奏法は 4 つだけ、レガートなし |
| **The Orchestra Elements** | 弦、金管、木管、ハープ、合唱、打楽器。30 プリセット | 同上 | 約 4 GB | ○ 「最も充実した無料のオーケストラ音源の 1 つ」（Bedroom Producers Blog）。アルペジエータやパターン中心のプリセットも多い |
| **VSCO 2 CE** | 弦、木管、金管、打楽器、鍵盤（ハープ、ティンパニの有無は読めず） | **CC0** | 2.3〜3 GB | △ 作者自身が「穏やかな曲向き、やや緩い」と記述。VPO3 に一部取り込み済み |
| **VCSL** | 打楽器（ティンパニ 2 セット、Glockenspiel、Marimba、Xylophone、Tubular Bells）、Concert Harp、パイプオルガンほか。弦・金管・木管のセクションは無い | **CC0** | 約 5 GB（楽器ごとに 20〜75 MB の wav） | △ 音程の正確さと一貫性を重視。多くは RR 1、ベロシティ 2〜3 層 |
| **Sonatina Symphonic Orchestra** | 弦、金管、木管、ティンパニ、鍵盤打楽器、ハープ、合唱、パイプオルガン | CC Sampling Plus 1.0 | 1.39 GB | △ 2011 年の 16 bit / 44.1 kHz。VPO3 に取り込み済み |
| **Philharmonia / Iowa MIS** | 単音の録音（全楽器） | 自由に使える。単体のサンプルとして再配布するのは不可（Philharmonia）／制限なし（Iowa） | — | △ VPO3 が取り込み済み。単体で使うメリットは小さい |
| Muse Strings / Muse Choir | Muse Hub 上に「無料」の表示（Web 検索の要約）。内容と条件は読めず【未確認】 | **MuseScore Studio 内のみ**（公式 FAQ） | 記載なし | △ 品質の独立評価なし |
| VSL 無料バンドル | Big Bang Orchestra Free Basics、Celestial Strings、Angelic Choir、Harp Glissandos ほか小品 | 記載なし【未確認】 | 3.4 GB | × 部分的な素材集 |
| ProjectSAM The Free Orchestra | 映画向けの弦スタッカート、金管クラスター、打楽器。パッチ 14〜16 | 「Kontakt Player のライセンス付き」。個人・商用の文言は読めず | 約 1 GB | × 用途が違う |
| LABS（導入済み） | 演出用の弦、合唱、ピアノ | 無料。条件は読めず【未確認】 | SSD に 3.3 GB | × フル編成の代用にならない |
| Kontakt Factory Selection 2（Komplete Start） | Orchestral、Choir カテゴリあり。楽器名は読めず【未確認】 | 無料 | Komplete Start 全体で 17 GB | △ 導入済みの Factory Selection（v1）には Orchestral が無い |

### 3.2 技術面（Python でのヘッドレス描画、アカウント）

ヘッドレスの印：**◎** この環境で実績あり、**○** 可能性が高いが 1 回の GUI 作業か検証が要る、**△** 未検証。

| 名前 | 形式・プレーヤー | ヘッドレス描画 | アカウント・ユーザーの作業 |
|---|---|---|---|
| SSO Discover | Kontakt 7.5.2〜8.x の Player（VST3 / AU）。Intel は macOS 11〜15 と記載（この Mac は 26） | **○** Kontakt 8 は DawDreamer で GUI なしに動く【実機】。ただし SSO は暗号化されており、**認証後に Kontakt 自身で 1 回 state を保存**する必要がある。保存した state を GUI なしで読み直せるかは未検証 | Native Access（Native ID）で Add Serial → Add Product。**ユーザーの作業** |
| BBC SO Discover | Spitfire 専用プラグイン（VST3 / AU） | **◎** `bbc.py` | 導入済み |
| Berlin Free Orchestra | SINE Player（VST3 / AU / VST / AAX）。macOS 10.15 以上、Intel i5 以上、ARM 対応。macOS 26 の記載は無い | **△** 楽器の選択は GUI。state を保存して読み直せるか、起動にネット接続が要るかは記載なし。フォーラムに「Dorico で終了時にクラッシュ」の報告 | Orchestral Tools のアカウントを作り、SINE から My Licenses で取得。**ユーザーの作業** |
| LUX Elements / Orchestra Elements | Kontakt Player（LUX は 7.10.9 以上、Orchestra Elements は 6.7.1 以上、macOS 12 以上） | **○** SSO と同じ方法（暗号化の可能性が高く、1 回の GUI で state 保存が要る） | Sonuscore のアカウント（$0 で注文）＋ Native Access。**ユーザーの作業** |
| VSCO 2 CE / VCSL / Sonatina | SFZ（sforzando と sfizz でテスト済みと作者が記載） | **◎** `sfizz_render`（VPO3 と同じ流儀） | なし。ダウンロードだけ（許可が要る） |
| Muse Strings / Choir | MuseSampler（独自形式）。MuseScore Studio 専用 | **△** `mscore -o out.wav` のみ（木管で実績あり）。CC やヒューマナイズは効かず、記譜の強弱で演奏される | Muse Hub のサインイン（過去に証明書エラー）。**ユーザーの作業** |
| VSL 無料バンドル | Vienna Synchron Player。macOS 12 以上 | **△** iLok のライセンス認証（iLok Cloud は常時接続が必要） | VSL のログイン、ニュースレター、iLok。**ユーザーの作業** |

---

## 4. 各ライブラリのノート

### 4.1 Spitfire Symphony Orchestra: Discover（SSO Discover）

* **収録**：44 楽器・74 奏法（GearNews は 73）、ソロ 11（Violin、Piccolo、Flute、Clarinet、Oboe、Cor Anglais、Bassoon、Bass Clarinet、Horn、Trombone、Tuba）、レガートは 3 つ。AIR Lyndhurst で録音した製品版 SSO（101 楽器・600 奏法以上・367 GB）の抜粋。
  手元のファイルでは Symphonic Strings（Violins / Violas / Celli / Basses）、Symphonic Brass、Symphonic Woodwinds、Symphonic Percussion（Timpani、Harp、Celeste、Glockenspiel、Marimba、Tubular Bells、Vibraphone、Xylophone、Drums High / Low、Metal、Toys、Grand Piano）、Mixed Ensembles【実機】。
* **BBC SO Discover との違い**（Spitfire の比較表）：ダイナミクスは最大 4 層（BBC は 1 層）、ラウンドロビンは最大 2（BBC は 1）、レガート 3（BBC は無し）、ソロ 11、サイズ約 5.68 GB（BBC は約 0.36 GB）。
* **ライセンス**：無料（メール購読者向け）、1 人につき同時 2 台まで。個人・商用の文言は読めなかった（商品ページは HTTP 429）。
* **サインイン**：Spitfire App で取得 → Native Access で Kontakt 8 Player を入れ、Add Serial / Add Product。
* **この曲での注意**（`research/kontakt_sso/REPORT.md` §4〜5）：弦セクションは Long / Pizz / Spicc / Trem でレガート無し、Violins 2 無し。Horns a2。CC1 は強弱層のクロスフェード（マニュアル）。Tightness、立ち上がり、決定性は**認証後に実測する**。
* **品質評価**：Bedroom Producers Blog は試聴して「sounds incredible」、GearNews は 4.5 / 5 と好意的。いずれも第一印象で、BBC SO Discover との比較は無い。
* 出典：[FAQ](https://support.spitfireaudio.com/en/articles/12808705-spitfire-symphony-orchestra-discover-faq)、[インストール手順](https://support.spitfireaudio.com/en/articles/12769367-how-do-i-install-spitfire-symphony-orchestra-discover)、[BBC SO との違い](https://support.spitfireaudio.com/en/articles/12808999-what-s-the-difference-between-bbc-symphony-orchestra-and-spitfire-symphony-orchestra-discover)、[Bedroom Producers Blog](https://bedroomproducersblog.com/2025/11/11/spitfire-symphony-orchestra-discover/)、[GearNews](https://www.gearnews.com/spitfire-symphony-orchestra-sounds-presets-synths/)

### 4.2 BBC Symphony Orchestra Discover（現行）

* 2022-07 から即時ダウンロードで無料（[Sound On Sound](https://www.soundonsound.com/news/spitfires-bbcso-discover-now-instantly-free)）。Core と Professional は有料で、ここでは扱わない。
* 仕様：1 層、RR なし、1 マイクの混合、レガートなし、ソロなし（[Spitfire の比較表](https://www.spitfireaudio.com/pages/product-comparison)、[Sound On Sound のレビュー](https://www.soundonsound.com/reviews/spitfire-audio-bbc-symphony-orchestra-discover)）。
* 評価：Sound On Sound は「knocked it out of the park」。ただし Core や Pro の繊細さは出ない、低弦に弓ノイズがある、とも書く。[SoundGirls](https://soundgirls.org/review-of-bbc-symphony-orchestra-discover/) も好意的。
* 手元の NKS から見た打楽器：Timpani は「Short Hits Discover」だけ、ハープは「Short Sustained」【実機】。

### 4.3 Berlin Free Orchestra（Orchestral Tools、SINE Player）

* **収録**：「complete symphony orchestra」。ソロ 20、アンサンブル 13、67 奏法、レガートソロ 4、強弱 2 層・RR 2 まで（弦と金管）、打楽器（ピッチあり・なし）、補助楽器に Bass Clarinet、Contrabassoon、Tubular Bells、Vibraphone。ミックス済みの 1 マイク。ハープと合唱の記載は無し。
  Bedroom Producers Blog は「34 楽器」と書き、20 + 13 = 33 と合わない（[KVR](https://www.kvraudio.com/product/berlin-free-orchestra-by-orchestral-tools)、[BPB](https://bedroomproducersblog.com/2025/03/20/orchestral-tools-berlin-orchestra/)）。
* **サイズ**：6.4 GB 未圧縮、導入後約 3 GB。
* **ライセンス**：無料版固有の条項は読めなかった。標準 EULA（[全文](https://www.orchestraltools.com/legal/license-agreement)）では、ソフトウェア自体の商業利用は不可だが「作品（work product）には適用しない」とある（§3(2)）。§4 は楽器の AI 学習への利用を禁止する。
* **SINE Player**：VST3 / AU / VST / AAX、macOS 10.15 以上、Intel Core i5 以上、ARM 対応（[get-sine](https://www.orchestraltools.com/store/get-sine)、v1.4.5）。macOS 26 の記載は無い。
* **サインイン**：Orchestral Tools のアカウントを作り、SINE の My Licenses から取得（[無料楽器の案内](https://www.orchestraltools.com/free-virtual-instruments)）。
* **ヘッドレス**：未検証。楽器と音色の選択は GUI。ホストからの state 保存と復元、起動時のネット接続の要否は、どのページにも記載が無かった。まず**ユーザーが SINE を GUI で一度開き、DawDreamer での state 復元を試す**必要がある。
* **品質評価**：独立レビューは見つからなかった。Steinberg フォーラムでは「無料版の 'Up to 2' は全強弱で同じ音が出るだけ」との指摘がある（[スレッド](https://forums.steinberg.net/t/orchestral-tools-berlin-free-orchestra/979636)）。VI-Control の比較スレッドは [403 で読めなかった](https://vi-control.net/community/threads/new-berlin-free-orchestra-vs-bbcso-discover.161666/)。
* 同じ SINE で無料のもの：Helix（弦アンサンブル）、Lucent（フルート）、Layers（和音生成）など（[一覧](https://www.orchestraltools.com/free-virtual-instruments)）。内容は未確認。

### 4.4 Sonuscore の無料版（LUX Orchestral Strings Elements、The Orchestra Elements）

* **LUX Orchestral Strings Elements**：1st / 2nd Violins、Violas、Celli、Basses。奏法は sustain、spiccato、tremolo、sul ponticello tremolo の 4 つ。製品版と同じ録音・ミックス。Kontakt Player 7.10.9 以上、RAM 8 GB。
* **The Orchestra Elements**：製品版 The Orchestra Complete の縮小版。弦 23〜25、金管 8〜9、木管 8〜12 奏法（記事により数が違う）、ハープ、合唱、打楽器。約 4 GB、Kontakt / Player 6.7.1 以上、macOS 12 以上。
* **ライセンス**：「Sonuscore の楽器で作った音声は著作権使用料なしで、商業の映画・TV・ゲーム・広告に使える」（公式ページの FAQ）。登録は Native Access 経由。
* **品質評価**：Bedroom Producers Blog が「one of the most complete orchestral freebies」。ただしプリセットにはアルペジエータとパターンが多く、手動演奏向けの素の奏法の質は聴かないと分からない。BBC SO Discover との比較記事は無い。
* 出典：[Sonuscore の無料楽器ページ](https://www.sonuscore.com/?p=284114)、[Production Expert](https://www.production-expert.com/production-expert-1/sonuscores-free-kontakt-instruments-are-well-worth-installing)、[Sound On Sound](https://www.soundonsound.com/news/sonuscore-introduce-free-orchestra-elements)、[Bedroom Producers Blog](https://bedroomproducersblog.com/2024/07/12/sonuscore-orchestra-elements/)

### 4.5 VSCO 2 Community Edition / VCSL / Sonatina（SFZ、sfizz でそのまま描画できる）

* **VSCO 2 CE**：CC0（[GitHub](https://github.com/sgossner/VSCO-2-CE)、[Versilian](https://versilian-studios.com/vsco-community/)）。フォルダは Brass、Keys、Percussion、Strings、Woodwinds など。SFZ は release 1.1.0、約 2.3 GB。作者は「穏やかなオーケストラに向くが、やや緩い」と書く。
* **VCSL**：CC0（[GitHub](https://github.com/sgossner/VCSL)、[Versilian](https://versilian-studios.com/vcsl/)）。**ティンパニ 2 セット、Concert Harp、Glockenspiel、Vibraphone、Marimba、Xylophone、Tubular Bells**、バスドラ、スネアなど。多くは RR 1、ベロシティ 2〜3 層。管弦楽の弦・金管・木管のセクションは無い。
* **Sonatina Symphonic Orchestra**：CC Sampling Plus 1.0（[GitHub](https://github.com/peastman/sso)）。Timpani、Concert Harp、混声合唱、パイプオルガンを含む。stereo、16 bit、44.1 kHz。CC1 と CC21 を使う。
* ライセンスの要点は、制作ノート 4 節にある VPO3 の記述（作った音楽に制限なし）と同じ。サンプルの再配布には条件がある。
* **ティンパニのロール**：どの SFZ に入っているか、ダウンロード後に SFZ を開いて確認する（今回は読めなかった）。
* 一覧：[sfzinstruments の Orchestra](https://sfzinstruments.github.io/orchestra/)（Sonatina 1.39 GB、VPO 618 MB、VSCO 2 CE 2.3 GB。Garritan 系は有料）。

### 4.6 Muse Sounds（Muse Hub）

* **ライセンス**：公式 FAQ「They are not compatible with DAWs, plugins or other playback technologies. You cannot load MuseSounds in other programs.」（[What are MuseSounds?](https://support.musehub.com/en/articles/15070615-what-are-musesounds)）。Pro の FAQ には商用利用可とあるが、無料版の条項は見つからなかった（[Pro の FAQ](https://support.musehub.com/en/articles/15070610-musesounds-pro-frequently-asked-questions)）。
* 無料の Muse Strings と Muse Choir は、Muse Hub の商品ページの要約（検索結果）に出てくる。ページ本体は 403 で読めず、内容、サイズ、macOS と Intel の要件は未確認。
* この Mac の Muse Hub は Muse Woodwinds、Muse Harp、Vienna Bass Trombones だけで、Muse Strings は空フォルダ【実機】。MuseScore Studio のコマンドラインで描画する方式は木管で使用済み（制作ノート 13 節）。弦に使うのは、BBC の弦と同じ手間でさらに制御が減るため、優先度は低い。

### 4.7 見送ったもの

* **VSL 無料バンドル**（[公式](https://www.vsl.co.at/products/free/bundle)）：中身は Big Bang Orchestra Free Basics、Space Organ、Angelic Choir、Fujara Flute、Violin Runs、Celestial Strings、Harp Glissandos、Small Percussion など。Vienna Assistant、ニュースレター、iLok（Cloud は常時接続）が要る。
* **ProjectSAM The Free Orchestra**（[KVR](https://www.kvraudio.com/product/the-free-orchestra-by-projectsam)、[bestservice](https://www.bestservice.com/en/the_free_orchestra.html)）：Kontakt Player 6.2.1 以上、約 1 GB。映画向けの素材。
* **NI Symphony Essentials Collection**：有料（$399）（[NI](https://www.native-instruments.com/products/symphony-essentials-collection)）。
* **NI Komplete Start の Kontakt Factory Selection 2**：Orchestral / Choir カテゴリがあるが、楽器の内容は読めなかった（[NI サポート](https://support.native-instruments.com/support/solutions/articles/69000880011-native-instruments-what-is-komplete-start-)）。
* **UVI Workstation**（無料プレーヤー）：無料の弦は VirHarmonic の Violin / Cello（2016 年、ソロ）だけ（[Bedroom Producers Blog](https://bedroomproducersblog.com/2016/04/27/virharmonic-cello-freebie/)）。
* **8Dio**：Kontakt の製品版が要る（Player はデモモードで 15 分）（[FAQ](https://8dio.com/a/faqs)）。Heavyocity と Soundiron の無料の弦・管・木管は見つからなかった。
* NI の記事に出る Alpine Project（無料の弦・金管・木管、金管が良いと評価）、Sketching Chamber Orchestra（Big Cat、VSCO2 CE ベース、製品版 Kontakt 用）、Sonokinetic Vivace Legacy、Strezov のミニマリスト・ヴァイオリンは、**ページ本体を読んでいない**（[NI の一覧](https://www.native-instruments.com/blogs/blog/free-cinematic-sound-libraries)、[NI の 5 選](https://www.native-instruments.com/blogs/blog/5-free-orchestral-scoring-libraries-for-kontakt)）。

---

## 5. ヘッドレス描画の方針

1. **SFZ（VCSL、VSCO 2 CE、Sonatina）**：`render.py` の既存の sfizz の経路にプリセットを足すだけ。決定的で、GUI は要らない。
2. **Kontakt Player のライブラリ（SSO Discover、Sonuscore）**：`research/kontakt_sso/` の成果を使う。Kontakt 8 は DawDreamer で GUI なしに動き、暗号化されていない楽器では描画が 2 回ともビット単位で一致した。
   - 認証後に、ユーザーが **1 回だけ GUI で**楽器を読み込み、奏法を固定して state を保存する（`krun.sh ksso.py capture …`）。
   - 保存した state を GUI なしで読み直せるかが、最初の確認事項。
   - Kontakt 8 は終了時に SIGSEGV を出すので `os._exit(0)` で抜ける。ProcessPool に入れず、1 ジョブ 1 プロセスにする（crash_check の所見）。
3. **SINE（Berlin Free Orchestra）**：未検証。state の保存と復元、起動時のネット接続を、ダウンロード後に最初に試す。うまくいかなければこの音源は候補から外す。
4. **MuseScore CLI（Muse）**：既存の `muse.py`。

---

## 6. 次の手順

| 順 | 作業 | 誰が |
|---|---|---|
| 1 | Native Access で SSO Discover を Add Serial / Add Product（追加のダウンロード無し） | **ユーザー** |
| 2 | 認証後、`ksso.py capture` で state を保存し、ロール、CC1 の音色変化、立ち上がり、決定性を実測（kontakt_sso セッションの続き） | ユーザーの GUI 1 回＋スクリプト |
| 3 | 必要なら次のダウンロードを許可する。**許可が出るまで何も取得しない** | **ユーザー** |
| 3a | Berlin Free Orchestra：SINE Player 1.4.5（.pkg）と楽器 約 3 GB。Orchestral Tools のアカウントが要る | ユーザー（サインイン） |
| 3b | LUX Orchestral Strings Elements と The Orchestra Elements：約 4 GB 以上。Sonuscore のアカウントと Native Access が要る | ユーザー（サインイン） |
| 3c | VCSL と VSCO 2 CE（SFZ、約 2.3 GB と約 5 GB）。ティンパニのロールとハープが目的なら VCSL の該当楽器だけでもよい | 許可があればスクリプトで取得 |
| 4 | 冒頭 3 小節など同じフレーズを各音源で鳴らし、BBC SO Discover と聴き比べる | スクリプト＋ユーザーの耳 |

## 7. 確認できなかったこと・注意

* **読めなかったページ**：Spitfire の SSO Discover 商品ページ（HTTP 429）、musehub.com（403）、MuseScore のフォーラム（403）、VI-Control（403）、NI の Symphony Essentials と Komplete Start（429）。Orchestral Tools の Berlin Free Orchestra と Helix の商品ページは JavaScript だけで中身が無かった。
* **未確認の事実**：Berlin Free Orchestra の個々の楽器名と、ハープ・合唱の有無。SSO Discover、VCSL、VSCO 2 CE のティンパニのロール。Muse Strings と Muse Choir の内容と無料の条件。SSO Discover の商用利用の文言。LABS のライセンス。Pianobook の管弦楽ライブラリ。
* **数字の食い違い**：BBC SO Discover のサイズは 0.24 GB（Spitfire の比較表）、約 0.36 GB（サポート記事）、約 200 MB（2022 年の記事）、実機は 229 MB（ピアノ 57 MB を含む）。SSO Discover の奏法は 74 と 73。
* **macOS 26 との相性**：SSO Discover の公式要件は Intel で macOS 11〜15 まで。SINE は 10.15 以上とだけ書かれている。実際に Kontakt 8 が動くことは `kontakt_sso` で確認済みだが、SINE は未確認。
* **SSD の破損**：ssd-plugins セッションが `/Volumes/Logitec1TB-SSD/VST/` の多数のファイルの静かな破損を報告している。新しく大きなサンプルを置くときは、ダウンロード元との照合（ハッシュ）をすすめる。
* 日付は調査日のもの。無料配布の条件は変わることがある。
