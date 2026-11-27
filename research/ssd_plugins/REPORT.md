# SSD 上の未使用プラグイン：インストールとヘッドレス動作テスト

対象: `/Volumes/Logitec1TB-SSD/VST/` にあった音源プラグイン
実施日: 2026-11-27
テスト環境: Intel iMac (x86_64)、DawDreamer 0.9.0（`_env.nosync/venv`）

## 結論（先に要点）

- **ヘッドレスで使えるのは 4 つ**です。Iowa Piano (VST2)、VS Upright Piano (VST2)、Sketch Chromatic Perc (VST3)、Sketch Piccolo (VST3、修復版) です。
- **SSD 上のファイルがかなり壊れています。** ファイルの前半は正しいのに、ある位置から末尾までが別のデータに置き換わっています。再読込しても同じ結果なので、読み込みエラーではなく保存されている中身の破損です。
  - VSCO2 Orchestra は 24 楽器中 23 楽器が読めません。
  - Sketching Orchestra は 23 楽器中 21 楽器が読めません。
  - インストール作業の問題ではありません。
- 壊れたプラグインは、ホスト（Cubase など）のスキャンを止めたりクラッシュさせたりします。そのため、一度コピーしたあと**撤去しました**。SSD 上の元ファイルには一切手を加えていません。
- **Iowa Piano は 1 オクターブ低く鳴ります**（A4 のキーで 220 Hz）。制作で使うときは MIDI ノートを **+12** してください。
- AU 版（.component）はコピーしましたが、macOS が登録しないため現状は使えません。同じバイナリの VST2 版が動くので、ヘッドレス用途では VST2 を使えば足ります。

## 一覧表

| プラグイン | 形式 | インストール先 | ヘッドレス読込 | 発音 | パッチ選択 | 問題点 |
|---|---|---|---|---|---|---|
| Iowa Piano | VST2 | `~/Library/Audio/Plug-Ins/VST/Iowa Piano.vst` | ○（初回 22 秒、2 回目以降 約 3 秒） | ○ | 不要（1 楽器のみ） | **1 オクターブ低い**。キー A#0〜G#1 は無音。+12 すれば A0〜C8 の全音域が出る（キー 120 まで鳴ることを確認済み）。SSD 上の展開済みフォルダは壊れていたため、無傷の `Iowa_Piano.vst.zip` から展開した。 |
| Iowa Piano | AU | `~/Library/Audio/Plug-Ins/Components/Iowa Piano.component` | ×（AU として登録されない） | － | － | `auval -v aumu Vddv BIGC` の結果は「didn't find the component」。ファイル自体は zip と完全一致で無傷。 |
| VS Upright Piano 1 (Versilian) | VST2 | `~/Library/Audio/Plug-Ins/VST/VSUpright_v1_AU.vst` | ○（約 1〜5 秒） | ○ | 不要（1 楽器のみ） | 問題なし。A0〜C8 全鍵が鳴り、音程は ±10 cent 以内。 |
| VS Upright Piano 1 | AU（同じバンドルのコピー） | `~/Library/Audio/Plug-Ins/Components/VSUpright_v1_AU.component` | ×（AU として登録されない） | － | － | Iowa の AU と同じ理由。 |
| VSCO2 Orchestra | VST2 | **撤去済み**（一度コピーしたが外した） | × | Xylophone のみ ○ | 下記の注を参照 | 24 楽器中 23 楽器が壊れている。読込時に「サンプルの場所を指定」ダイアログを出して止まる（11 楽器）か、クラッシュする（12 楽器）。正常なプレイヤーに差し替えても治らないので、サンプル側の破損。 |
| Sketch Chromatic Perc | VST3 | `~/Library/Audio/Plug-Ins/VST3/Sketch Chromatic Perc.vst3` | ○（約 2〜6 秒） | ○（C3〜F6） | 不要（1 楽器のみ） | 問題なし。 |
| Sketch Piccolo | VST3（**修復版**） | `~/Library/Audio/Plug-Ins/VST3/Sketch Piccolo.vst3` | ○（約 1〜3 秒） | ○（F5〜C8） | 不要（1 楽器のみ） | 元のプレイヤーのバイナリが壊れていたため、同じセットに入っている正常なプレイヤーに差し替えた（下記）。サンプルは元のまま。G#7 だけ周りより約 12 dB 小さい。 |
| Sketch の残り 21 楽器 | VST3 | **インストールしていない、または撤去済み** | × | × | － | 下の表を参照。 |
| PianoOne | Windows 用 VST (.dll) | インストールしていない | － | － | － | Mac では使えない。 |
| Neo Piano mini | － | もともと `/Library/Audio/Plug-Ins` に入っている | 未テスト（対象外） | － | － | .pkg は実行していない。 |

### Sketching Orchestra の内訳（23 楽器）

Sketch の各バンドルには、どの楽器にも同じプレイヤーのバイナリが入っているはずです。そこで、4 つの完全一致のコピーを「正常品」とみなして比べました。

| 状態 | 楽器 | 結果 |
|---|---|---|
| プレイヤー正常（8 個）。そのまま VST3 としてテスト | Chromatic Perc | ○ インストール済み |
| | Flute、Timpani、Trombone Two、Viola Section | × サンプル指定ダイアログで停止 → 撤去 |
| | Horn、Upright 1、Violin | × クラッシュ → 撤去 |
| プレイヤー破損（15 個）。正常なプレイヤーに差し替えてテスト（テスト専用のコピーで実施） | Piccolo | ○ インストール済み（修復版） |
| | Bassoon、Cello Section、Double Bass、Harp、Oboe、Organ、Piano、Trombone、Trumpet、Tuba、Violin Section | × サンプル指定ダイアログで停止 |
| | Clarinet、Organ Soft、Percussion | × クラッシュ |

### VSCO2 Orchestra の内訳（24 楽器を 1 楽器ずつ分けてテスト）

- **○**: x - Xylophone（実音は 1 オクターブ上。木琴として正しい）
- **× サンプル指定ダイアログ**: a Violin、c Viola Section、e Double Bass、f Trumpet、g Horn、j Tuba、l Flute、n Clarinet、o Bassoon、s Organ Soft、t Harp
- **× クラッシュ**: b Violin Section、d Cello Section、h Trombone、i Old Trombone、k Piccolo、m Oboe、p Piano、q Upright 1、r Organ、u Percussion、v Marimba、w Glockenspiel

## 基本テストの数値

テスト内容は、C4・G4・C5 をベロシティ 40 と 90 で鳴らし（各 0.45 秒、0.5 秒間隔）、3 秒間をレンダリングするものです。数値はメイン出力のチャンネル 0-1 で測りました。

| プラグイン | 最大ピーク | RMS | vel 40 のピーク | vel 90 のピーク | 無音か |
|---|---|---|---|---|---|
| Iowa Piano (VST2) | -12.5 dBFS | -27.0 dBFS | 約 -27 dB | 約 -13 dB | 無音ではない |
| VS Upright (VST2) | -13.4 dBFS | -28.3 dBFS | -24〜-27 dB | -13〜-14 dB | 無音ではない |
| Sketch Chromatic Perc (VST3) | -15.7 dBFS | － | -30〜-33 dB | -16〜-19 dB | 無音ではない |
| Sketch Piccolo (VST3) ※C4〜C5 は音域外なので C6・G6・C7 で実施 | -23.3 dBFS | -36.7 dBFS | -38〜-45 dB | -23〜-30 dB | 無音ではない |
| （参考）VSCO2 Xylophone | -14.0 dBFS | － | 約 -29 dB | 約 -14 dB | 無音ではない |

基本テストのほかに、以下も確認しました。

- **全鍵スイープ**: A0〜C8 の全半音を、ベロシティ 30・70・110 で鳴らしました。音程推定（オクターブは区別しない）で、鳴った音の 90 % 以上が正しい音程でした。ノイズのような音や、特定の音だけ極端に小さいといった異常は、上の表に書いたもの以外ありませんでした。
- 打楽器（Chromatic Perc）は音の成分が整数倍に並ばないため、音程推定は参考程度です。

## ヘッドレスで使うときの注意

- すべて **Maize Sampler Player** というエンジンで作られた音源です。
  - VST2 版は外部から操作できるパラメータが 0 個です。
  - VST3 版のパラメータ 2081 個は、Bypass と MIDI CC の代理パラメータだけです。
  - つまり音色を変えるパラメータはありません。1 バンドル = 1 楽器なので、パッチを選ぶ必要はありません。
- 出力は 16〜32 チャンネルありますが、音が出るのは 0-1 だけです。`get_audio()[:2]` で取り出してください。
- DawDreamer 0.9.0 は VST2 も読めます。

```python
import dawdreamer as daw
eng = daw.RenderEngine(44100, 512)
p = eng.make_plugin_processor("iowa", "/Users/sohma/Library/Audio/Plug-Ins/VST/Iowa Piano.vst")
p.add_midi_note(60 + 12, 90, 0.0, 1.0)   # Iowa Piano は +12 すると正しい高さになる
eng.load_graph([(p, [])])
eng.render(3.0)
audio = eng.get_audio()[:2]
```

- **複数楽器が入ったバンドル（VSCO2 Orchestra）での楽器の選び方**（将来、正常な VSCO2 を入手し直したとき用）
  - 読込時の既定の楽器は、`Contents/Resources` にある `.mse` ファイルのうち、**ディレクトリの並び順で最初のもの**です。名前順ではなく APFS 上の並び順で、VSCO2 では Clarinet が最初に来ます。
  - **MIDI のプログラムチェンジは効きません**（`pc_test.py` で確認）。
  - プラグインの保存状態（`save_state`）には、選ばれている `.mse` のファイル名が平文で入っています。そのため、GUI（`open_editor`）で一度楽器を選んで `save_state` し、以後は `load_state` で呼び出す方法が使えるはずです。これは未検証です。
  - 一番確実なのは、「`.mse` を 1 つだけ入れたバンドル」を楽器ごとに作る方法です。今回のテストでもこの方法を使いました（APFS のクローンを使えばディスク容量はほとんど増えません）。
- 楽器のサンプルが見つからないと、プラグインはフォルダ選択ダイアログを出して止まります。無人で実行するときは、`run_probe.py` のように監視して止める仕組みをつけてください。

## AU が登録されない件

- Iowa / VS Upright の `.component` は、Info.plist に AudioComponents の項目がありません。古い Carbon 方式（`MSP.rsrc` の `thng` リソース）だけで自分を登録するタイプです。
- `/Library` に入っている同じタイプ（ESL RomPlay、Yamaha REV-X など）は登録されています。しかし、ユーザー側のフォルダ（`~/Library`）に入れたものは登録されませんでした。sudo を使わない方針なので、`/Library` へは入れていません。
- 確認方法: 一度ログアウトしてログインし直したあと、`python3 -I research/ssd_plugins/list_au.py` を実行してください。一覧に `BIGC` / `VERS` が出れば登録されています。
- `auval -a` と `auval -s aumu` は使わないでください。全プラグインを起動するため、Yamaha REV-X のライセンス確認ダイアログで止まったり、Kontakt 8 でクラッシュしたりします。
- ヘッドレス用途には同じバイナリの VST2 版があるので、実際に困ることはありません。

## SSD のファイル破損について（根拠）

- **Iowa Piano.vst（展開済みフォルダ）**: 無傷の `Iowa_Piano.vst.zip` と比べました。4 KiB 単位で、MSP バイナリは 29 %、858 MB の `.mse` は 98 % が食い違っていました（`.mse` は 14.5 MB 目から先がすべて別データ）。`Iowa Piano.component` の方は zip と完全に一致しました。
- **Sketch のプレイヤーバイナリ**: 23 個とも同じサイズ（44,032,256 バイト）で、本来はすべて同一のはずです。15 個は x86_64 のコード部分が壊れていました。残り 8 個も、i386 部分の後ろ側が壊れていました。
- **zip ファイル**: Sketching Orchestra の zip 5 個、PianoOne.zip、Neo_Piano_mini_Mac.zip は展開できません。zip は目録（中央ディレクトリ）をファイルの末尾に持っていますが、その末尾が別のデータになっていました。ほかのファイルと同じ「後半が別データに置き換わる」破損で目録が消えたと考えられ、ダウンロードが途中で切れたとは限りません。Iowa の zip 2 個だけは無傷でした。
- **SSD の状態**: APFS で、USB 接続のため SMART 情報は取れません。ファイルの日付は 2016〜2021 年で、昔のコピー時に壊れた可能性があります。SSD の他のフォルダは調べていません。
- **原因（推定）**: どのファイルも「ある位置まで正しく、そこから末尾まで別データ、ファイルサイズは元のまま」という形で壊れています。
  - これは、ファイルの大きさや配置の情報は書かれたのに、中身の一部が実際には書き込まれなかったときの典型的な壊れ方です。たとえば大量コピーの途中や直後に、取り出し操作をせず抜いた・電源が落ちた・スリープした場合です。書かれなかった部分には、以前その場所にあった別ファイルのデータが残ります。
  - フラッシュメモリの劣化なら、ふつうは読み取りエラーや散発的なビット化けになり、このようにきれいに「後半だけ」壊れることは少ないです。
  - 作成日時は元の日付（2014〜2021 年）がコピーで引き継がれているため、いつ壊れたかは特定できませんでした。VST フォルダ自体は 2021-07-10 に作られ、Sketching Orchestra の zip もその日のダウンロードです。
  - 同じ元ファイルから来た Iowa Piano の .component は無傷で .vst は壊れていたので、壊れ方はファイルごとにまちまちです。
- APFS はファイルの中身にチェックサムを持たないため、ディスクユーティリティの First Aid ではこの種の破損は見つかりません。
- 正常な VSCO2 と Sketching Orchestra を使いたい場合は、配布元から入手し直す必要があります（今回はダウンロードしていません）。

## 入手し直すべきか（2026-11-28 調査）

- 壊れていた VSCO2 Orchestra.vst と Sketching Orchestra は、どちらも BigCat という第三者が VSCO 2 CE のサンプルを Maize 形式に詰め直したものでした。配布元の Versilian 自身も、この BigCat 版を推奨していません（[配布ページ](https://versilian-studios.com/vsco-community/)）。**このプラグイン版を取り直す必要はありません。**
- SSD の `ダウンロード/VSCO2_Orchestra.vst.zip`（1.79 GB）も、同じ破損で展開できませんでした。
- 取り直すなら、配布元公式の **VSCO 2 CE の SFZ 版**の方が適しています。
  - 入手先: [github.com/sgossner/VSCO-2-CE](https://github.com/sgossner/VSCO-2-CE)。所有者は Sam Gossner / Versilian Studios LLC、ライセンスは CC0、バージョンは 1.1.0（2019-01-17）。
  - 中身: SFZ 75 個、WAV 3,168 個、約 3.0 GB。sfizz でそのまま鳴らせるので、Maize の「サンプル指定ダイアログ」問題は起きません。
- プロジェクトの VPO3 には、このうち 7 楽器（Glock、Cello Section、Harp、Solo Contrabass、Solo Violin、Viola Section、Flute。108 MB）がすでに入っています。
- 新たに加わる主なものは、**`TimpaniRolls.sfz`（ティンパニのロール）**、金管（Horn のミュート、Trumpet のミュート、Trombone、Tuba）、木管（Oboe、Clarinet、Bassoon、Piccolo）、弦楽アンサンブルの奏法別音源、Organ（ペダル付き）、Tubular Bells です。
  - 別セッションの調査（library-survey）では「ティンパニのロールの有無は未確認」とされていましたが、VSCO 2 CE には含まれていることが分かりました。
- GitHub の API で各 WAV のハッシュ（git blob SHA-1）が取得できます。ダウンロード後に全ファイルを照合すれば、この SSD に正しく書き込まれたかを確認できます。

## VSCO 2 CE（SFZ 版）を入手・確認した結果（2026-11-28、ユーザー承認のうえで実施）

- **入手元**: `https://github.com/sgossner/VSCO-2-CE/archive/refs/tags/1.1.0.zip`
  - タグ 1.1.0 はコミット `2809277` を指します。最新の SFZ ブランチとの違いは README.md だけなので、内容は最新です。
  - ダウンロードしたファイルは 2,297,598,334 バイト（約 2.3 GB）でした。
- **置き場所**: `/Volumes/Logitec1TB-SSD/Music/VSCO-2-CE-1.1.0/`
  - ライブラリ本体はフォルダ直下にあり、展開後 5.2 GB です（下の zip を含む）。
  - 元の zip は `_download/VSCO-2-CE-1.1.0.zip` に残してあります。
  - プロジェクトの `libraries/` には何も追加・変更していません。
- **zip の検査**: `unzip -t` で異常なし。実行ファイルは含まれていません（中身は WAV・SFZ・テキスト・ARIA 用の .ariax と、デモ用の mp3/rar/zip が少し）。
- **全ファイルの照合**: GitHub の一覧（3,273 ファイル、3,088 MiB）と、大きさと git ハッシュを全件比べました（`verify_git_tree.py`、結果は `probes/vsco2ce_verify.txt`）。**3,273 件すべて一致**し、欠けているファイルも余分なファイルもありませんでした。
  - 注意: 照合は書き込み直後で 11 秒しかかかっておらず、メモリ上のキャッシュから読んだ可能性があります。SSD に実際に正しく残っているかを確かめるには、SSD を抜き差しするか再起動したあとで、同じコマンドをもう一度実行してください。

```bash
python3 -I /Volumes/Logitec1TB-SSD/Music/Jerusalem_Orchestra/research/ssd_plugins/verify_git_tree.py /Volumes/Logitec1TB-SSD/Music/Jerusalem_Orchestra/research/ssd_plugins/vsco2ce_1.1.0_tree.json /Volumes/Logitec1TB-SSD/Music/VSCO-2-CE-1.1.0
```

- **sfizz での発音テスト**: プロジェクトの `_tools.nosync/bin/sfizz_render` で、75 個の SFZ をすべて鳴らしました（`sfz_probe.py`、結果は `probes/vsco2ce_sfz_probe.txt` と `probes/vsco2ce_sfz_summary.json`）。
  - 全 75 個が**エラー・警告なしで読み込まれ、音が出ました**。
  - 各楽器の音域で正しい音程が出ています（オクターブ違いは同じとみなして判定）。ノイズのような音は、打楽器の GM-StylePerc 以外にはありませんでした。
  - 主な楽器の音域（ベロシティ 90、3 半音ごとのスイープで確認）:

| 楽器 | 鳴った音域 |
|---|---|
| TimpaniRolls | C2〜D#4 |
| Timpani | C2〜F#4 |
| Tuba | F#1〜D#4 |
| Trombone | C2〜A4 |
| Trumpet | 〜D#6 |
| FHorn | 〜F#5 |
| Contrabass | C1〜D#4 |
| OrganPedal | C2〜A4 |
| TubularBells | 〜A7 |
| UprightPiano | A0〜C8 |

  - 表で下限を書いていない楽器は、スイープの直前に鳴らした音の残響が最低音（A0）の区間に入ってしまうため、下限を正確には測れていません。
  - ティンパニのロールは、音程の自動判定ができないため、音程は確認できていません。
- **使い方**: sfizz に `/Volumes/Logitec1TB-SSD/Music/VSCO-2-CE-1.1.0/<楽器>.sfz` を渡すだけです。プラグイン版と違い、ダイアログで止まることはありません。
  - `*-KS.sfz` は、低い音域のキースイッチで奏法を切り替えるタイプです。奏法ごとに分かれた SFZ（Sus / Stac / Pizz / Trem など）を使う方が扱いやすいです。入手し直したら、`run_probe.py` で同じテストを再実行できます。

## 元に戻す方法

インストールしたものを削除するコマンド（SSD 上の元ファイルには影響しません）:

```bash
rm -rf ~/Library/Audio/Plug-Ins/VST/"Iowa Piano.vst" ~/Library/Audio/Plug-Ins/VST/VSUpright_v1_AU.vst
```

```bash
rm -rf ~/Library/Audio/Plug-Ins/Components/"Iowa Piano.component" ~/Library/Audio/Plug-Ins/Components/VSUpright_v1_AU.component
```

```bash
rm -rf ~/Library/Audio/Plug-Ins/VST3/"Sketch Chromatic Perc.vst3" ~/Library/Audio/Plug-Ins/VST3/"Sketch Piccolo.vst3"
```

その他の注意点:

- Maize Sampler Player は、初めて読み込んだ楽器名と時刻を `~/Library/Application Support/Maize Sampler Player/pluginsettings.dat` に記録します。テストの際に自動で書き込まれました。
- 撤去したもの（VSCO2、Sketch 7 個）と修復テスト用のコピーは、セッション用の一時フォルダに置いていましたが、すでに消えています。必要なら SSD から再コピーできます。

## このフォルダのファイル

| ファイル | 内容 |
|---|---|
| `probe_plugin.py` | プラグイン 1 個を読み込み、パラメータ一覧を取り、ノートを鳴らしてピーク・RMS・音程・ノイズらしさを測り、WAV を書き出す |
| `run_probe.py` | `probe_plugin.py` を子プロセスで動かす。ダイアログやタイムアウトで止まったら数秒以内に終了させ、そのときのスタックを `probes/*.hang.txt` に保存する |
| `summarize.py` | `probes/*.json` を表にまとめる |
| `list_au.py` | 登録されている AU を、起動せずに一覧表示する |
| `pc_test.py`、`make_pc_midi.py` | プログラムチェンジで楽器が切り替わるかのテスト |
| `diffruns.py`、`msecross.py`、`entropy_profile.py` | 破損を調べるためのツール（ブロック単位の差分、VSCO2 と Sketch の比較、エントロピー分布） |
| `probes/` | 各テストの JSON・ログ・ダイアログで止まったときのスタック、`auval` の出力、要約テキスト |
| `renders/` | 短いテスト音（16 MB） |
