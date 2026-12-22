# ことせかい 声カタログ

[ブラウザで一覧・試聴](https://limura.github.io/NovelSpeaker-VoiceCatalog/) ・
[ことせかい](https://github.com/limura/NovelSpeaker) ・ [他のアプリ向けの個別ファイルを取得（GitHub Releases）](https://github.com/limura/NovelSpeaker-VoiceCatalog/releases/tag/voice-catalog-20261223)

Irodori-TTSとchibi-ttsの合成音声を試聴し、ことせかい やその他の対応ソフトウェアに取り込んで読み上げに使用できます。Irodori-TTSの主モデル本体・教師音声・制作データは収録していません。chibi-ttsは声ごとの追加学習済み単独話者GGUFモデルを配布します。実在の人物へのなりすましや、聞き手を誤認させる用途には使わないでください。

音声生成：[Irodori-TTS（Aratako）](https://github.com/Aratako/Irodori-TTS) ／ 実行：[speech.cpp](https://github.com/nyosegawa/speech.cpp)

chibi-tts追加学習済みモデル：[chibi-tts（simulacra-inc）](https://github.com/simulacra-inc/chibi-tts) ／ [Apache-2.0](site/licenses/chibi-tts/LICENSE.txt) ／ [出典・変更内容](site/licenses/chibi-tts/NOTICE.txt)。モデル重みのライセンスはカタログの利用案内とは別です。

共通配布仕様：[CHIBI-CATALOG.md](CHIBI-CATALOG.md)。

## 更新

公開用に書き出した `site/` を確認して `main` へpushした後、Actionsの「音声カタログを公開」を手動で実行します。検証に成功した場合だけ、Pagesに反映します。声を差し替える場合は新しいIDにし、改名・説明変更ではIDと声データを維持します。発話結果が同一である単独話者化などの形式変更では、声のIDは維持し、GGUFのハッシュとURLを更新します。
