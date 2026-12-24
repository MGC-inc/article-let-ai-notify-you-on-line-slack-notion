'''お知らせを、LINE・Slack・Notionに送る。

鍵はファイルに書かず、環境変数から読む。画面にも記録にも、鍵は出さない。
'''
import json
import os
import urllib.error
import urllib.request

GAMEN = '画面だけ'
# 届け先ごとに要る環境変数
KAGI = {
    'LINE': ('LINE_TOKEN', 'LINE_USER_ID'),
    'Slack': ('SLACK_WEBHOOK_URL',),
    'Notion': ('NOTION_TOKEN', 'NOTION_PAGE_ID'),
}
SAKI = (GAMEN, *KAGI)


class OkurenaiError(Exception):
    '''送れなかったとき。次に何をすればよいかを言葉で持つ。'''


def tsukuru(saki, kagi, text):
    '''届け先に合わせた送り方を作る。'''
    if saki == 'LINE':
        url, method = 'https://api.line.me/v2/bot/message/push', 'POST'
        headers = {'Authorization': 'Bearer ' + kagi['LINE_TOKEN']}
        body = {'to': kagi['LINE_USER_ID'],
                'messages': [{'type': 'text', 'text': text[:4900]}]}
    elif saki == 'Slack':
        url, method, headers = kagi['SLACK_WEBHOOK_URL'], 'POST', {}
        if not url.startswith('https://hooks.slack.com/'):
            raise OkurenaiError(
                'SLACK_WEBHOOK_URL が、Slackの送り先の形ではありません。'
                'https://hooks.slack.com/ で始まるURLを入れてください。')
        body = {'text': text}
    else:
        page = kagi['NOTION_PAGE_ID']
        if not page.replace('-', '').isalnum():
            raise OkurenaiError(
                'NOTION_PAGE_ID には、ページのURLの最後にある32文字だけを入れてください。')
        url, method = f'https://api.notion.com/v1/blocks/{page}/children', 'PATCH'
        headers = {'Authorization': 'Bearer ' + kagi['NOTION_TOKEN'],
                   'Notion-Version': '2022-06-28'}
        body = {'children': [{
            'object': 'block', 'type': 'paragraph',
            'paragraph': {'rich_text': [
                {'type': 'text', 'text': {'content': text[:1900]}}]}}]}
    headers['Content-Type'] = 'application/json'
    return urllib.request.Request(
        url, data=json.dumps(body, ensure_ascii=False).encode('utf-8'),
        headers=headers, method=method)


NAOSHIKATA = {
    'LINE': 'トークンとユーザーIDを写し間違えていないか、'
            '作ったアカウントを自分のLINEで友だちに追加したかを確かめてください。',
    'Slack': 'URLを写し間違えていないか、'
             'Slackの管理画面でそのURLが消えていないかを確かめてください。',
    'Notion': '鍵とページのIDを写し間違えていないか、'
              '接続の「Access」でそのページを選んだかを確かめてください。',
}


def okuru(saki, text, env=None):
    '''一通送る。送れなければ OkurenaiError。'''
    if saki == GAMEN:
        return
    env = os.environ if env is None else env
    kagi = {na: env.get(na, '').strip() for na in KAGI[saki]}
    tarinai = [na for na, atai in kagi.items() if not atai]
    if tarinai:
        raise OkurenaiError(
            f'{saki}に送るための {" と ".join(tarinai)} が入っていません。'
            '環境変数に入れてから動かしてください。')
    try:
        with urllib.request.urlopen(tsukuru(saki, kagi, text), timeout=20):
            pass
    except urllib.error.HTTPError as e:
        e.close()
        raise OkurenaiError(
            f'{saki}に断られました（{e.code}）。{NAOSHIKATA[saki]}') from None
    except (OSError, ValueError):
        raise OkurenaiError(
            f'{saki}につながりませんでした。ネットにつながっているか、'
            'クラウドで動かしているなら、通信してよい相手に'
            '送り先が入っているかを確かめてください。') from None
