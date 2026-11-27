# クラッシュ調査レポート (2026-11-27)

調査範囲: `~/Library/Logs/DiagnosticReports/` の .ips 全件、`/Library/Logs/DiagnosticReports/`、macOS 統合ログ (ReportCrash, 06:30–08:54)、
メインセッションのレンダーログ、研究セッション 2 本 (`research/kontakt_sso/`, `research/ssd_plugins/`) のスクリプトとログ。
本番スクリプト・出力は一切変更していません（診断のみ）。作業ファイルは `research/crash_check/` だけに書きました。

## 結論

1. **「Python quit unexpectedly」の原因は本番パイプラインではなく、研究セッション 2 本のプラグイン試験です。**
   今日の `python3.13` クラッシュレポートは 21 件（このほか `auvaltool` 2 件・`mscore` 2 件）。
   **Spitfire BBC SO を読み込んでいたプロセスは 0 件**（全レポートの使用イメージを確認）。
2. **本番の出力は無傷です。** `midi/jobs.json` の 28 ジョブすべての WAV が正常（NaN/Inf なし、無音なし、長さ OK）。
   最新ミックス・マスターも問題なく読めます。
3. 「プラグイン終了時（teardown）のクラッシュ」という疑いは、**BBC SO については否定**しました（下記 §3）。
   終了時クラッシュが 1 件ありますが、それは Kontakt 8 の研究スクリプトで、書き出し済みの結果には影響していません。
4. 本番スクリプトの修正は不要です。

## 1. クラッシュの内訳（25 件・時刻は JST、全件 `research/crash_check/crash_table.md` に一覧）

| グループ | 件数 | 時刻 | プロセス / 親 | クラッシュ箇所 | 原因 |
|---|---|---|---|---|---|
| A. `MSP` プラグイン（VSCO2 Orchestra / Iowa Piano / Sketching Orchestra の VST2）のヒープ破壊 | **18** (python3.13) | 08:49:32–08:56:13 | `python3.13` ← `run_probe.py`（ssd_plugins セッション）。プラグインは `/private/tmp/.../scratchpad/vsco2*/` のコピー | `MSEUtil::ReadStringFromFile` / `MInstrument::Load` / `juce::String` 生成中の `malloc_zone_error`（SIGABRT）。1 件は終了時の `~MInstrument`、1 件は SIGILL（abort 経由） | SSD 上のプラグインファイルが破損しており（兄弟ノート `ssd-plugins-corruption-heads-up.md`）、壊れた長さ値を読んでヒープが壊れる。**試験の目的そのもの**（`run_probe.py` が 1 件ずつ別プロセスで試し、ハングは監視役が kill） |
| B. Kontakt 7/8 の ProductScan スレッド abort | **4** (python3.13 ×2: 08:24:35 / 08:30:09、auvaltool ×2: 08:34:22 / 08:34:33) | 08:24–08:34 | `probe_kontakt.py 8` / `probe_kontakt.py 7`（kontakt_sso セッション）、`auvaltool`（ssd_plugins セッション） | `boost::filesystem::create_directories` が例外 → `std::terminate` → abort | `/Users/Shared/Native Instruments` の所有者が **uid 502**（旧環境の名残、実ユーザーは 501）で書き込み不可 → Kontakt が `installed_products` を作れず起動時に必ず abort。auval のログに `Permission denied "/Users/Shared/Native Instruments/installed_products"` が出ており確定。kontakt_sso セッションが 08:36 に `redirect.dylib`（DYLD 差し込み）で回避済みで、**それ以降この型のクラッシュはなし** |
| C. Kontakt 8 の終了時 SIGSEGV | **1** | 08:51:30（起動 08:51:06） | `krun.sh` 経由の `load_test.py`（kontakt_sso） | `exit()` → `QApplication::~QApplication` → `qAccessibleCleanup` で NULL 参照 | Kontakt 内蔵 Qt の終了処理の不具合（ヘッドレス実行で QApplication が無い状態を踏む）と思われる。`load_test.log` / `load_test.wav` / `after_load.state` は **08:51:29 に書き込み済み**で、結果は無傷 |
| D. `mscore` の crashpad 子プロセス | **2** | 07:55:25 / 07:55:26 | `/Applications/MuseScore 4.app`（親は launchd） | `crashpad::DoubleForkAndExec` → `LogMessage` FATAL（"crashed on child side of fork pre-exec"） | `MuseScore 4.app` は 07:55:22 に更新された（現在 4.7.7）。その直後の起動で、クラッシュ報告ヘルパ（crashpad_handler）を exec する前に落ちたと推定（スタックと asi から）。**mscore 本体の描画ではない。** 以降の Muse 描画（08:11〜08:44）では再発なし |

合計: Python 21 + auvaltool 2 + mscore 2 = 25 件（レポートの数は研究セッションが動いている間は増え続けます）。

**07:00〜08:24 に Python のクラッシュはありません。** この間（メインセッションの BBC/VPO3/Muse レンダーが走っていた時間帯）に
ユーザーが見たダイアログは、Python ではなく他アプリのものです:
`Brave Browser` ×5 (07:04–07:06)、`browser-ax` (07:05)、`com.apple.AuthenticationServices.Helper` ×2 (07:48, 08:16)、`MTLCompilerService` (08:21)、`mscore` ×2 (07:55)。
`python3.13` の最初のレポートは 08:24:42（Kontakt 8 の試験）です。
macOS 統合ログ（ReportCrash）でも、06:30〜08:54 に処理された python3.13 のクラッシュは 16 件で、すべて 08:24 以降でした（.ips と一致）。

### 本件とは無関係だが目立つもの
- `AdskLicensingService`（Autodesk ライセンス常駐、root）が **今朝 06:39 から再起動ループでクラッシュし続けています**
  （統合ログで 814 回以上、`/Library/Logs/DiagnosticReports/` に 32 件保持）。
  `EXC_GUARD`（`mach_msg_trap() ... not allowed on this platform`）で macOS 26 との非互換のように見えます。
  root のデーモンなのでダイアログは出ませんが、ログとCPUを少し使っています。Autodesk 製品を使わないなら無効化／削除を検討してください（私は触っていません）。

## 2. 本番レンダーとの時刻照合

| 本番側の動き（ログの最終更新時刻） | その時間帯の Python クラッシュ |
|---|---|
| `run_vpo_repro` 07:23、`run_hybrid_t1` 07:27、`mix_t2/t3` 07:30/07:32、`run_bbc_t1` 07:35、`restore_hybrid` 07:36、`run_hybrid_final` 07:42 | なし |
| `run_muse_t1` 08:11、`restore_hybrid2` 08:12、`run_muse_t2` 08:17、`restore_hybrid3` 08:18、`run_muse_t3` 08:21 | なし（08:21 の `MTLCompilerService` のみ） |
| `run_D_final` 〜08:26 | 08:24:35 に Kontakt 8 試験のクラッシュが**重なっただけ**（レポートの使用イメージは `dawdreamer.so` + `Kontakt 8.vst3` で、BBC SO なし。親は `probe_kontakt.py`） |
| 全ジョブ WAV の最終書き込み 08:35:17–08:35:52（BBC 18 ジョブ＋Muse＋VPO3）、`mix_t4` 08:38、`mix_t5` 08:43 | なし |
| （参考）研究セッションの動き: `probe_kontakt.py` 08:24、Kontakt 7 試験 08:30、auval 08:34、`redirect.dylib` 08:36、`load_test` 08:51、VSCO2 総当たり `run_probe.py` 08:48–08:56 | クラッシュはこの時刻と 1 対 1 で対応（親プロセス・使用イメージ・`vsco2_*.json` の `exit -6` が一致） |

本番ログ（`run_*.log`, `restore_hybrid*.log`, `mix_t*.log`, `an_t*.log`）には crash / abort / error / Traceback / BrokenProcessPool の行はありません。

## 3. 疑い「DawDreamer + Spitfire の終了時クラッシュ」の検証

- 25 件のレポートのどれにも `BBC Symphony Orchestra.vst3` のイメージは載っていません。
- **最小再現**（`bbc_exit_test.py`、`scripts/bbc.py` の `render_midi` をそのまま import して使用。本番スクリプトは未変更）:
  - 単独プロセス ×3: `bbc_violin1` を 4 s ウォームアップ + 2 s 描画 → 通常のインタプリタ終了。**3 回とも終了コード 0、新しい .ips なし**。
  - `ProcessPoolExecutor(2)` ×2 回（各 4 ジョブ: violin1 / cello / horn / trumpet、`render.py` と同じ作り）→ プール通常終了。**2 回とも終了コード 0、新しい .ips なし**。
  - 計 11 回のプラグイン生成と破棄で、出力は有限値・非無音。
  - 試験中に新しい .ips が 2 件増えましたが（`085556`, `085613`）、どちらも読み込みイメージは `MSP` で BBC SO なし、親は ssd_plugins の `run_probe.py`（`python3`）です。
    私の 5 回の実行はすべて親が `zsh`・終了コード 0 で、プラグインは BBC SO のみなので、私のプロセスのものではありません。
- 以上から、BBC SO をヘッドレスで読み込む本番経路には、終了時クラッシュは再現しません（少なくともこの環境と状態では）。
- 注意点: 本番と同じ 6 並列 × 18 ジョブの全量レンダーは「本番スクリプトを実行しない」制約のため再実行していません。
  ただし 08:35 の全量レンダー（BBC 18 ジョブを含む）の間にもクラッシュレポートは出ていません。
- 終了時クラッシュ自体はグループ C（Kontakt 8）で 1 件ありました。形はあなたの疑い通り「出力を書いた後に落ちる」ですが、BBC SO ではありません。

## 4. 出力の健全性（`check_outputs.py` / `scan_wavs.py`、読み取り専用）

- `midi/jobs.json` の **28 ジョブすべて** `_render_cache.nosync/jobs/*.wav` が存在。
  44.1 kHz・2ch・float。NaN/Inf は **0 個**、ピーク −26.0〜−1.5 dBFS で無音なし。
  長さは BBC 18 ジョブが `end` + 4.00 s（= `BBC_TAIL_S`）、他は `end` + 1.3〜3.0 s（尾の分）で、短いものはありません。
  発音区間の終端も `end` 付近まで届いており、途中切れの形跡はありません（例: `va.2` end 77.12 s → 発音は 80.5 s まで）。
- `renders/Jerusalem_mix_muse_t5.wav`（141.43 s, ピーク −2.1 dB, RMS −18.9 dB）、`renders/Jerusalem_mix_hybrid_B.wav`（141.58 s, −1.6 dB）、
  `Jerusalem_master.wav`（141.58 s, PCM_24, ピーク −1.6 dB, RMS −18.9 dB）はすべて全体を読めて、有限値です。
- 追加で `renders/*.wav` 16 本と `stems_muse_t5/`・`stems_final/` の 26 本、計 42 ファイルを全読みして異常 0 件。
- 詳細: `research/crash_check/outputs_check.json`。
- 補足（クラッシュとは無関係）: `jobs/` の WAV は 08:35 の最後の全量レンダー（Muse 構成）で、マスターは 07:41 の hybrid 系ミックスです。

## 5. 提案（いずれも未適用）

1. **Kontakt 7/8（グループ B）— 根本対策は 1 回だけの手動コマンド**（`redirect.c` の注釈と同じ。権限が要るのでユーザー実行）:
   ```bash
   sudo chown -R "$(whoami)" "/Users/Shared/Native Instruments"
   ```
   これで `krun.sh` / `redirect.dylib` なしでも Kontakt の起動時 abort は出なくなるはずです（未実行・未検証）。確認は `/bin/ls -ldn "/Users/Shared/Native Instruments"` が 501 になること。
2. **Kontakt 8 の終了時クラッシュ（グループ C）** — 研究用 `load_test.py` / `poll_load.py` などの末尾で、出力を flush した後に `os._exit(0)` を呼ぶのが最小修正。
   本番スクリプトには不要（BBC SO では再現せず）。
3. **MSP クラッシュ（グループ A）** — 試験の想定内の失敗です。ダイアログがうるさい間だけ、ユーザー判断で
   ```bash
   defaults write com.apple.CrashReporter DialogType none
   ```
   と設定し、終わったら
   ```bash
   defaults delete com.apple.CrashReporter DialogType
   ```
   で戻せます（レポートの .ips は引き続き残ります）。または ssd_plugins セッションが終わるのを待つ。私は設定を変えていません。
   プラグインの実体は SSD 上で破損しているので、兄弟ノートのとおり別ソースとのハッシュ比較をお勧めします。
4. **mscore（グループ D）** — 対応不要（入れ替え直後の 2 回のみ）。再発したら `crashpad_handler` の実行権・隔離属性（`xattr`）を確認。
5. **本番（`render.py` / `bbc.py` / `calibrate.py` / `muse.py`）** — 変更不要。「`os._exit(0)` を足す」「明示的にプラグインを解放する」は、今回は根拠がないので提案しません
   （効果が確認できていない変更を本番に入れない方が安全です）。

## 6. 追記（12:05）: ユーザーの承認を得て実施した対策と、その結果

| 対象 | 原因 | 実施したこと | 確認結果 |
|---|---|---|---|
| `AdskLicensingService`（root デーモン） | 2019 年の AutoCAD for Mac 2020（ログに `ACDMAC2020JA`）が残した Autodesk Licensing 9.1.0.86。AutoCAD 本体はもう入っておらず、macOS 26 では起動のたびに `EXC_GUARD` で落ちる。`KeepAlive` のため約 10 秒おきに再起動していて、09:12 の再起動後もループしていた（今日は 814 回以上、launchd の `runs = 736`） | `sudo launchctl bootout` と `sudo launchctl disable`（12:03:05）。ファイルは消していない | launchd がサービスを削除し、disabled に登録済み（再起動後も起動しない）。最後のクラッシュは 12:02:58 で、それ以降なし |
| `/Users/Shared/Native Instruments`・`/Users/Shared/NI Resources` | 所有者が uid 502（このMacに存在しないユーザー。移行の名残）で書き込み不可。Kontakt 7/8 が `installed_products` を作れずに abort していた | `sudo chown -R sohma`（12:03） | 両フォルダとも uid 501 になり、中身も全部移った。書き込みテストも成功。**`redirect.dylib` なしで Kontakt 8 / 7 を DawDreamer に読み込み → 1 秒描画 → 終了コード 0、クラッシュレポートなし**（`kontakt_start_test.py`） |

元に戻す方法（Autodesk）:
`sudo launchctl enable system/com.autodesk.AdskLicensingService` のあと
`sudo launchctl bootstrap system /Library/LaunchDaemons/com.autodesk.AdskLicensingService.plist`。
完全に削除したい場合は、Autodesk の公式アンインストーラーを使ってください。

### Kontakt 8 の「終了時」クラッシュ（kontakt_sso セッション）→ 12:19 以降は解消

**12:24 追記:** kontakt_sso セッションが `research/kontakt_sso/kexit.py` を追加しました。
これは atexit で stdout/stderr を flush してから `os._exit` するもので、Kontakt を読み込むスクリプト 8 本すべてが最初に `kexit.install()` を呼びます。
私の確認では、最後の Python クラッシュは 12:19:18（修正前の実行）で、それ以降は 0 件です。Autodesk の最後のクラッシュは 12:02 のままです。
注意点: `kexit` は捕捉されない例外のときだけ終了コード 1 にします。スクリプトが `sys.exit(2)` のように明示的に 0 以外を返しても、終了コードは 0 になります。

以下は修正前の記録です。


- 09:01 以降に増えた Python クラッシュ 8 件（09:01, 09:02, 11:15 ×3, 11:55, 11:57, 11:59）は、**すべてグループ C と同じ型**です。
  `exit()` → Kontakt 8 の `~QApplication` → `qAccessibleCleanup` で SIGSEGV になる。
  出所は `krun.sh` / `kdebug.sh` 経由で動く kontakt_sso セッションの試験スクリプトです。
- 直し方: そのセッションの各スクリプトの末尾で、出力を flush したあと `os._exit(0)` を呼ぶ。C++ の静的デストラクタを飛ばせます。
  `kontakt_start_test.py` で、この形なら Kontakt 7/8 とも終了コード 0 でクラッシュしないことを確認しました。
- そのセッションには 2 回メッセージで依頼済みです（11:17, 12:05）。他セッションが編集中のファイルなので、私は直接書き換えていません。
- **本番に Kontakt を組み込む場合**（`render.py` の ProcessPoolExecutor のワーカー）も、同じ理由で終了時に落ちます。
  ワーカー関数の中で結果を返す前に終わらせることはできません。プールを使わず、1 ジョブ 1 プロセスのサブプロセスにして、最後に `os._exit(0)` を呼ぶのが安全です。

### 参考（未対応・現状は無害）

uid 502 の所有のまま残っているフォルダが他にもあります:
`/Library/Application Support/Waves`、`/Library/Audio/Plug-Ins/WPAPI`、`/Users/Shared/Adobe/*`、`/Users/Shared/Canon_Inc_IC/*`、`/Users/Shared/UnrealEngine/Launcher` など。
今日はこれらが原因のクラッシュは出ていません。Waves プラグインで設定やライセンスが保存されないなどの症状が出たら、同じ `chown` が効きます。

## 付録: 作ったファイル（すべて `research/crash_check/` 内）

- `parse_ips.py` … .ips の要約（時刻・親・例外・フレーム・読み込みイメージ）
- `summarize_reports.py` → `crash_table.md` … 全件の分類表と件数
- `check_outputs.py` → `outputs_check.json` … ジョブ WAV とミックス/マスターの検査
- `scan_wavs.py` … 任意の WAV の全読み検査
- `bbc_exit_test.py` + `out/` … BBC SO の終了時クラッシュ再現試験（ログと短い WAV）
- `fix_sudo.sh` … 承認済みの 2 つの管理者操作の内容と、元に戻す方法の控え。実際には外付け SSD 上のファイルを root から読めなかったため、同じコマンドを osascript で直接実行した
- `kontakt_start_test.py` … chown 後に Kontakt 7/8 が `redirect.dylib` なしで起動できるかの確認（`os._exit(0)` で終了）
