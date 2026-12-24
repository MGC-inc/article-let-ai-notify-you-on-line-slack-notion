# 料金ページを毎朝見に行くより、値段が変わった日だけLINEしてもらうほうがいい

ほとんどの日は、昨日と同じ値段です。見に行く役はClaudeに代わってもらい、自分は届いた日だけ読みます。

この記事に合わせて用意したものです。記事:https://ai-sns-site.pages.dev/a/let-ai-notify-you-on-line-slack-notion

## 試す

Claude Code か Codex に、こう頼んでください。

> https://github.com/MGC-inc/article-let-ai-notify-you-on-line-slack-notion を読んで、何ができるか説明してから、例を動かして見せて。

## 入っているもの

| どこ | 何 |
|---|---|
| [`kawatta-hi-dake/`](kawatta-hi-dake/) | 変わった日だけ知らせる見本 |
| [`data/where-to-run.csv`](data/where-to-run.csv) | 迷ったら、まん中の列だけ見る。/loopの話は、このすぐ下で |
| [`sources.md`](sources.md) | 記事に出てきた事実の出典 |

ふだん使っているCLIの一式は [one-chat-kit](https://github.com/MGC-inc/one-chat-kit) にあります。MITライセンス。使ってみて分かったことがあれば、Issues に書いてもらえるとうれしいです。
