# 出典

- まとめの表の「自分のファイルが使えるか」の答え。公式の比較表では、クラウドは使えない、デスクトップアプリの予定と/loopは使える。パソコンの電源が要るのもアプリの予定と/loopだけ。2026年12月24日に確認。
  https://code.claude.com/docs/en/scheduled-tasks
- クラウドの予定はPro、Max、Ultra、Team、Enterpriseの有料プランで使える。動いた分は、そのアカウントの使用量に数えられる。2026年12月24日に確認。
  https://code.claude.com/docs/en/routines
- クラウドの予定は claude.ai/code/routines で New task から作る。Claude Codeで /schedule と打ち、言葉で頼んでも作れる。作ったあと、詳しい画面の「Run now」を押すと、時間を待たずにすぐ一回動く。
  https://code.claude.com/docs/en/routines
- クラウドの予定は、用意された頻度から選ぶと自分の地域の時刻で入るが、五つの記号だけで書くと世界標準時になる。日本は9時間進んでいるので、0 8 * * * は日本の17時になる。/loopは動かしているパソコンの時刻で動く。
  https://code.claude.com/docs/en/routines
- デスクトップアプリの予定は、アプリが開いていてパソコンが起きているときだけ動く。眠っていた回は飛ばされ、起きたあとに過去7日で逃した分のうち最新の1回だけを動かす。
  https://code.claude.com/docs/en/desktop-scheduled-tasks
- LINEで自分に送るのに用意するものは、公式アカウント、Messaging APIを有効にすること、チャネルアクセストークン（鍵）、宛先のユーザーID。LINEが公開しているAI用の接続プログラムの説明でも、この順で用意するよう書かれている。
  https://raw.githubusercontent.com/line/line-bot-mcp-server/main/README.ja.md
- SlackのURLの作り方。Slackのアプリを作り、OAuth & Permissionsで incoming-webhook の権限を足し、Install Appの画面から入れて、知らせるチャンネルを選ぶ。Slack公式のGitHub資料で確認。
  https://raw.githubusercontent.com/slackapi/slack-github-action/main/docs/sending-data-slack-incoming-webhook.md
- プログラムからNotionに書くには、notion.so/profile/integrations で内部用の接続を作って鍵を受け取り、Accessタブで書かせたいページを選ぶ。Notion公式のGitHub資料で確認。その資料のプログラム自体は、もう手入れされていない。
  https://raw.githubusercontent.com/makenotion/notion-mcp-server/main/README.md
- クラウドの鍵は「Network secrets」に入れられる。指定した相手への通信にだけ付き、保存後は値を見られない。環境変数は、その環境を使う人なら誰でも読める。Pro以上の有料プランで使える。
  https://code.claude.com/docs/en/cloud-environments
- クラウドの標準の設定では通信先が限られ、許可済みの一覧に api.line.me、hooks.slack.com、api.notion.com は入っていない。使う送り先は「Allowed domains」に足す。つないであるコネクターは足さなくてよい。
  https://code.claude.com/docs/en/cloud-environments
- 雨の題材の取得元の候補はOpen-Meteo。個人の非商用なら鍵なしで無料。降水確率を1時間ごとに出している（0.1mmを超える雨の確率）。日ごとの値は24時間分のまとめなので、朝だけ見たいなら1時間ごとの値を使う。
  https://raw.githubusercontent.com/open-meteo/open-meteo/main/README.md
- クラウドの実行結果の「成功」は終わり方を示すだけで、頼んだ仕事ができたことの証明ではない。動いた記録を開いて確かめる。
  https://code.claude.com/docs/en/routines
- クラウドは毎回まっさらな写しから始まる。前回の値を覚えておくには、Notionなど外の場所に残す必要がある（後半は公式の説明からの判断）。
  https://code.claude.com/docs/en/cloud-environments
