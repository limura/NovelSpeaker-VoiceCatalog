# chibi-tts 共通音声カタログ仕様 (v1)

対象: ことせかい、CaptionSpeaker、TabSpeech。
同じカタログで同じ話者の Irodori-TTS 音声と chibi-tts 音声を管理する。
既存の schemaVersion=1 を維持し、未知のエンジンを無視できる後方互換の追加フィールドとする。

> 公開 URL: https://limura.github.io/NovelSpeaker-VoiceCatalog/catalog.json
> chibi-tts 試聴ページ: https://limura.github.io/NovelSpeaker-VoiceCatalog/?engine=chibi-tts（既定URLはIrodori-TTS）
> chibi-tts は2026年12月22日公開。12月23日に各GGUFを単独話者化。旧モデルと同じ3文のWAVを全59声で比較し完全一致を確認。

## データ形式

既存の `voices[]` の `id` (小文字UUID)、`name`、`description`、
`attributes` (voice_role, voice_features, age_impression, gender_impression)、`terms` は共有する。
`engines.irodori-tts`、従来の `referenceWav` は変更しない。
chibi 対応済みの声だけに `engines["chibi-tts"]` を追加する。

### chibi-tts エンジン

| フィールド | 型と意味 |
|---|---|
| model.url | 相対URL。assets/{catalogID}/chibi-model-{sha256先頭16桁}.gguf |
| model.bytes | ファイルのバイト数。正の整数、上限16 MiB |
| model.sha256 | ファイル全体のSHA-256、小文字64桁 |
| model.format | 固定文字列 chibi-tts-gguf/1（GGUF v3、chibi内部layout 2） |
| model.voiceID | GGUF内部の正確な話者ID。英数字・ハイフン・アンダースコア、1〜64文字。catalogIDとは別 |
| model.minimumRuntime | 最小ランタイムバージョン。現行モデルは 0.1.0 |
| previewAudio.url | 相対URL。assets/{catalogID}/chibi-preview-{sha256先頭16桁}.wav |
| previewAudio.bytes / sha256 | 試聴WAVのバイト数（上限16 MiB）とSHA-256 |
| license.id | Apache-2.0 |
| license.url | licenses/chibi-tts/LICENSE.txt |
| license.notice | licenses/chibi-tts/NOTICE.txt |
| rightsStatus | approved のみ取り込み可。声全体の terms.status も approved 必須 |
| provenance | baseModel, baseRevision, teacherModel, teacherReferenceModel, sourceVoiceSHA256, candidateTrainingSentences, acceptedTrainingSentences, additionalSteps, quantization, checkpointSHA256 |

モデル、WAV、ライセンスはすべてカタログ JSON を基準とする同一オリジン内の相対パス。
URLのクエリ、フラグメント、別オリジン、絶対パス、空セグメント、ドットセグメント、バックスラッシュ、パーセントエンコードでの脱出やリダイレクトを拒否する。
モデル/WAVのパスに含まれる先頭16桁のハッシュと宣言値も照合する。
本文テキスト・キャプションをサーバへ送らず、音声合成は各クライアント内で実行する。

### 実例

下記は実際に生成された女性 高齢2のエンジン情報。

```json
{
  "id": "59cbc335-c3f6-48e5-acaf-74081d643096",
  "name": "女性 高齢2",
  "engines": {
    "chibi-tts": {
      "license": {
        "id": "Apache-2.0",
        "notice": "licenses/chibi-tts/NOTICE.txt",
        "url": "licenses/chibi-tts/LICENSE.txt"
      },
      "model": {
        "bytes": 3098560,
        "format": "chibi-tts-gguf/1",
        "minimumRuntime": "0.1.0",
        "sha256": "eaa9a12efe754d075ead54ccaf98c96c1a03244dffa8537bfa1d8be36ed846cd",
        "url": "assets/59cbc335-c3f6-48e5-acaf-74081d643096/chibi-model-eaa9a12efe754d07.gguf",
        "voiceID": "catalog-elder"
      },
      "previewAudio": {
        "bytes": 232492,
        "sha256": "18b5c0077e3943252e24a7eabef3c9e4efe682d92c4ce2c5c27a834af079278b",
        "url": "assets/59cbc335-c3f6-48e5-acaf-74081d643096/chibi-preview-18b5c0077e394325.wav"
      },
      "provenance": {
        "acceptedTrainingSentences": 688,
        "additionalSteps": 1000,
        "baseModel": "https://huggingface.co/simulacra-inc/chibi-tts",
        "baseRevision": "0742bc4f0a53d39597806fc383bbac3ead26c267",
        "candidateTrainingSentences": 700,
        "checkpointSHA256": "5680b2ae19c240fdff78bc0fc789bf8d27445c61e2a0a561eb09c5f2f8bd9d34",
        "quantization": "Int4",
        "sourceVoiceSHA256": "3d6c44c8c0863367d21e2c95e50438e50f1e6fb55e934ededa59a40c24aa9f25",
        "teacherModel": "https://huggingface.co/Aratako/Irodori-TTS-v4.1-Small",
        "teacherReferenceModel": "https://huggingface.co/Aratako/Irodori-TTS-v4.1-Small-MF"
      },
      "rightsStatus": "approved"
    }
  }
}
```

## クライアントの共通取り込み手順

1. カタログJSONをHTTPSで取得し、schemaVersion=1, publicationStatus=published を検証。
   未知・未対応のエンジンを無視し、chibi-ttsのない声はchibiの選択肢に表示しない。
2. model.format、minimumRuntime（セマンティックバージョン比較）、両方の承認状態、全エンジン固有フィールドを検証。
   不正な項目は取得しない。
3. 一覧には name, description, attributes を用いる。
   試聴は previewAudio を取得する。ハッシュとサイズを検証する。従来のreferenceWavはIrodori-TTS用であり、chibiの試聴に使わない。
4. 初回取り込み時にApache-2.0全文と出典・変更内容を取得して提供する。
   利用案内（なりすまし等の注意）とモデルライセンスを混同しない。
   オフラインでもインポートしたモデルのライセンスを参照できるよう保持する。
5. 選択されたモデルだけをダウンロードし、長さとSHA-256を検証する。読み込み前にGGUF種別/ランタイム互換性を検証し、
   実際の内蔵話者一覧に model.voiceID が存在することを確認する。
6. カタログから取り込む時は **指定した1話者だけ** を登録する。
   現行の配布モデルは目的の1話者だけを含む。旧3話者モデルの yamato/mio も引き続き登録しない。
   ユーザーが直接GGUFを指定する通常のインポートは従来どおり全話者を表示してよい。
7. 同一カタログID・同一モデルSHA・同一voiceIDの再取り込みは冪等とする。
   ファイル保持はSHA-256で重複を避け、表示名はユーザが変更できる。メタデータの更新だけで音声モデルを強制更新しない。
   カタログ更新で取り込み済みの声を勝手に消したり別の声に置き換えない。
8. エラーやキャンセルでは既存登録を保持し、途中のモデルを登録しない。

Chrome拡張では共有chibiライブラリにこの取り込みを実装する。
Manifest V3のservice worker、拡張機能のページ等でfetchし、必要な場合だけ
`https://limura.github.io/*` をhost_permissions/optional_host_permissionsで許可する。
JSONとGGUF/WAVはデータであり、JS/WASMランタイムは引き続き拡張機能に同梱し、遠隔コードを実行しない。
モデルの保存先（IndexedDB等）は利用側で管理する。
Chrome拡張の個別実装間で形式を派生させない。

## 配布側の更新（ローカル管理用）

学習完了レポート、同一モデルを用いた発話QA、元音声SHA、GGUFの話者メタ情報を照合してから公開用ファイルを生成する。

```sh
python3 scripts/add_chibi.py --training-root /path/to/ChibiCatalogTraining --voice <catalog-uuid>
# --voice は繰り返せる。--all-ready は完成レポートすべてを準備する。
python3 scripts/validate.py
python3 -m unittest discover -s scripts -p 'test_*.py'
```

実行はローカルの公開用作業ツリーを生成するだけ。サイトの公開はしない。
公開前に、生成された声を試聴し、利用条件・出典・追加学習の表示と端末での取り込みを確認する。
既存の声が別のGGUFに差し替わることを防ぐため、同一IDのモデル更新は自動で拒否する。単独話者化など同一音声の形式変更は、元の話者埋め込みと位相ノイズ設定・共有重みを保ち、音声の完全一致を確認する明示的な移行として行う。新規公開時も単独話者GGUFを用意し、検証する。
