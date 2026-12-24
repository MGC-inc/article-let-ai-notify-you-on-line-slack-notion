import contextlib
import io
import json
import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError, URLError

import kawattara
import okuru

KOKO = Path(__file__).resolve().parent
KINYOU = datetime(2026, 12, 25, 8, 0)
DOYOU = datetime(2026, 12, 26, 8, 0)
NICHIYOU = datetime(2026, 12, 27, 8, 0)

SETTEI = {
    '見るファイル': 'hyou.txt',
    '見たい数字の前の言葉': 'スタンダードプラン 月額',
    '私がすること': 'プランを見直してください。',
    '見る場所': 'https://example.com/price',
    '動いている知らせの曜日': '日',
}


class KawattaraTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.settei()
        self.hyou('1,200円')

    def settei(self, **kae):
        (self.base / 'settei.json').write_text(
            json.dumps({**SETTEI, **kae}, ensure_ascii=False), encoding='utf-8')

    def hyou(self, nedan):
        (self.base / 'hyou.txt').write_text(
            f'ライトプラン 月額 500円\nスタンダードプラン 月額 {nedan}\n',
            encoding='utf-8')

    def oshirase(self):
        path = self.base / 'kiroku' / 'oshirase.txt'
        return path.read_text(encoding='utf-8') if path.exists() else ''

    def ugokasu(self, now=KINYOU, **kw):
        return kawattara.ugokasu(self.base, now, **kw)

    def yobu(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            bangou = kawattara.main(list(argv), self.base)
        return bangou, out.getvalue(), err.getvalue()

    def test_日曜でなければはじめての日と変わらない日は知らせない(self):
        self.assertEqual(self.ugokasu()[0], 0)
        self.assertEqual(self.ugokasu(DOYOU)[0], 0)
        self.assertEqual(self.oshirase(), '')

    def test_変わった日に三つをそろえて一回だけ知らせる(self):
        self.ugokasu()
        self.hyou('1,500円')
        self.ugokasu(DOYOU)
        text = self.oshirase()
        self.assertIn('1,200 から 1,500 に変わりました', text)
        self.assertIn('すること：プランを見直してください。', text)
        self.assertIn('見る場所：https://example.com/price', text)
        self.ugokasu(DOYOU)
        self.assertEqual(self.oshirase(), text)

    def test_書き方だけの違いは変わったことにしない(self):
        self.ugokasu()
        for nedan in ('1200円', '１，２００円', '1,200.0円'):
            self.hyou(nedan)
            self.ugokasu()
        self.assertEqual(self.oshirase(), '')

    def test_日曜は変わらなくても動いていると知らせる(self):
        self.ugokasu()
        self.ugokasu(NICHIYOU)
        self.assertIn('ちゃんと動いています', self.oshirase())
        self.assertIn('何もしなくて大丈夫です', self.oshirase())

    def test_はじめての回が日曜なら覚えたうえで動いていると知らせる(self):
        bangou, gamen = self.ugokasu(NICHIYOU)
        self.assertEqual(bangou, 0)
        self.assertIn('はじめて見たので、この数字を覚えました', gamen)
        self.assertIn('ちゃんと動いています', gamen)
        self.assertIn('ちゃんと動いています', self.oshirase())
        self.assertNotIn('変わりました', self.oshirase())
        self.hyou('1,500円')
        self.ugokasu(NICHIYOU)
        self.assertIn('1,200 から 1,500 に変わりました', self.oshirase())

    def test_日曜でも見られなければ動いているとは言わない(self):
        self.ugokasu()
        (self.base / 'hyou.txt').unlink()
        self.assertEqual(self.ugokasu(NICHIYOU)[0], 1)
        self.assertIn('見つかりません', self.oshirase())
        self.assertNotIn('ちゃんと動いています', self.oshirase())

    def test_見られない日をはさんでも前の値を忘れない(self):
        self.ugokasu()
        (self.base / 'hyou.txt').unlink()
        self.ugokasu()
        self.hyou('1,500円')
        self.ugokasu(DOYOU)
        self.assertIn('1,200 から 1,500 に変わりました', self.oshirase())

    def test_試しは知らせるが前の値を変えない(self):
        self.ugokasu()
        mae = (self.base / 'kiroku' / 'mae.json').read_bytes()
        self.ugokasu(tameshi=True)
        self.assertIn('【試し】', self.oshirase())
        self.assertEqual((self.base / 'kiroku' / 'mae.json').read_bytes(), mae)

    def test_知らせを書けなければ次の回にもう一度知らせる(self):
        self.ugokasu()
        self.hyou('1,500円')
        jama = self.base / 'kiroku' / 'oshirase.txt'
        jama.mkdir()
        with self.assertRaises(OSError):
            self.ugokasu()
        jama.rmdir()
        self.ugokasu()
        self.assertIn('1,200 から 1,500 に変わりました', self.oshirase())

    def test_毎回の判断が記録に残る(self):
        self.ugokasu()
        self.ugokasu(DOYOU)
        lines = (self.base / 'kiroku' / 'ugoita.txt').read_text(
            encoding='utf-8').splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn('見た数字：1,200', lines[1])
        self.assertIn('お知らせは出していません', lines[1])

    def test_CSVの隣のますとくっつけない(self):
        (self.base / 'uriage.csv').write_text(
            '品物,個数,金額\n合計,12,300\n', encoding='cp932')
        self.settei(**{'見るファイル': 'uriage.csv', '見たい数字の前の言葉': '合計'})
        self.assertIn('見た数字：12\n', self.ugokasu()[1])

    def test_見るものを替えたら覚え直す(self):
        self.ugokasu()
        self.settei(**{'見たい数字の前の言葉': 'ライトプラン 月額'})
        self.assertIn('はじめて見た', self.ugokasu()[1])
        self.assertEqual(self.oshirase(), '')

    def test_言葉が短すぎるときは長くするよう伝える(self):
        self.settei(**{'見たい数字の前の言葉': '月額'})
        bangou, gamen = self.ugokasu()
        self.assertEqual(bangou, 1)
        self.assertIn('長くしてください', gamen)

    def test_言葉や数字が無いときは次にすることを伝える(self):
        self.hyou('お問い合わせください')
        self.assertIn('数字がありません', self.ugokasu()[1])
        self.settei(**{'見たい数字の前の言葉': '年額'})
        self.assertIn('写してください', self.ugokasu()[1])

    def test_読めない種類のファイルは保存し直すよう伝える(self):
        self.settei(**{'見るファイル': 'hyou.xlsx'})
        bangou, gamen = self.ugokasu()
        self.assertEqual(bangou, 1)
        self.assertIn('保存し直し', gamen)

    def test_前の値の記録が壊れていたら直し方を伝える(self):
        self.ugokasu()
        (self.base / 'kiroku' / 'mae.json').write_text('{', encoding='utf-8')
        bangou, gamen = self.ugokasu()
        self.assertEqual(bangou, 1)
        self.assertIn('mae.json を消して', gamen)

    def test_設定の間違いは直す所を伝える(self):
        self.settei(**{'動いている知らせの曜日': '毎日'})
        bangou, _, err = self.yobu()
        self.assertEqual(bangou, 2)
        self.assertIn('どれか一つ', err)
        self.settei(**{'私がすること': ''})
        self.assertIn('「私がすること」', self.yobu()[2])
        (self.base / 'settei.json').write_text('{"a" 1}', encoding='utf-8')
        self.assertIn('1行目', self.yobu()[2])
        (self.base / 'settei.json').unlink()
        self.assertIn('settei.json がありません', self.yobu()[2])

    def okuri(self, saki, kagi, kotae=None):
        '''本当には送らず、送ろうとした中身を受け取る。'''
        self.settei(**{'届け先': saki})
        uketori = mock.MagicMock(side_effect=kotae)
        with mock.patch('urllib.request.urlopen', uketori), \
                mock.patch.dict('os.environ', kagi, clear=True):
            kekka = self.ugokasu(tameshi=True)
        return kekka, [c.args[0] for c in uketori.call_args_list]

    def test_LINEとSlackとNotionへ決まった形で送る(self):
        (bangou, gamen), [req] = self.okuri(
            'LINE', {'LINE_TOKEN': 'himitsu', 'LINE_USER_ID': 'U1'})
        self.assertEqual(bangou, 0)
        self.assertIn('LINEに送りました', gamen)
        self.assertEqual(req.full_url, 'https://api.line.me/v2/bot/message/push')
        self.assertEqual(req.get_method(), 'POST')
        self.assertEqual(req.get_header('Authorization'), 'Bearer himitsu')
        body = json.loads(req.data)
        self.assertEqual(body['to'], 'U1')
        self.assertIn('【試し】', body['messages'][0]['text'])

        url = 'https://hooks.slack.com/services/x'
        _, [req] = self.okuri('Slack', {'SLACK_WEBHOOK_URL': url})
        self.assertEqual((req.full_url, req.get_method()), (url, 'POST'))
        self.assertIn('【試し】', json.loads(req.data)['text'])

        _, [req] = self.okuri(
            'Notion', {'NOTION_TOKEN': 'himitsu', 'NOTION_PAGE_ID': 'abc123'})
        self.assertEqual(
            req.full_url, 'https://api.notion.com/v1/blocks/abc123/children')
        self.assertEqual(req.get_method(), 'PATCH')
        [block] = json.loads(req.data)['children']
        self.assertIn(
            '【試し】', block['paragraph']['rich_text'][0]['text']['content'])

    def test_鍵が無ければ送らずに足りない名前を伝える(self):
        (bangou, gamen), okutta = self.okuri('LINE', {'LINE_TOKEN': 'himitsu'})
        self.assertEqual((bangou, okutta), (1, []))
        self.assertIn('LINE_USER_ID', gamen)
        self.assertNotIn('himitsu', gamen)

    def test_送れないときは鍵を見せずに直し方を伝える(self):
        kagi = {'LINE_TOKEN': 'himitsu', 'LINE_USER_ID': 'U1'}
        kotowari = HTTPError('https://api.line.me', 401, 'no', {}, io.BytesIO())
        for kotae, kotoba in ((kotowari, '401'),
                              (URLError('no'), 'つながりませんでした')):
            (bangou, gamen), _ = self.okuri('LINE', kagi, kotae)
            self.assertEqual(bangou, 1)
            self.assertIn(kotoba, gamen)
            kiroku = (self.base / 'kiroku' / 'ugoita.txt').read_text(
                encoding='utf-8')
            self.assertNotIn('himitsu', gamen + kiroku)

    def test_変わった日に送れなければ次の回にもう一度送る(self):
        self.ugokasu()
        self.hyou('1,500円')
        with mock.patch.object(
                kawattara, 'okuru', side_effect=okuru.OkurenaiError('だめ')):
            self.assertEqual(self.ugokasu()[0], 1)
        self.assertIn('1,200 から 1,500 に変わりました', self.ugokasu()[1])

    def test_ネットのページから見える数字だけを読む(self):
        self.settei(**{'見るファイル': 'https://example.com/price'})
        page = ('<script>スタンダードプラン 月額 9円</script>'
                '<dl><dt>スタンダードプラン</dt>\n<dd>月額 <b>1,200</b>円</dd></dl>')
        res = mock.MagicMock()
        res.__enter__.return_value = res
        res.headers.get_content_charset.return_value = 'utf-8'
        res.read.return_value = page.encode('utf-8')
        with mock.patch('urllib.request.urlopen', return_value=res):
            self.assertIn('見た数字：1,200\n', self.ugokasu()[1])
        with mock.patch('urllib.request.urlopen', side_effect=URLError('no')):
            bangou, gamen = self.ugokasu()
        self.assertEqual(bangou, 1)
        self.assertIn('ページを開けませんでした', gamen)

    def test_知らない届け先には選べるものを伝える(self):
        self.settei(**{'届け先': 'FAX'})
        self.assertIn('LINE・Slack・Notion', self.yobu()[2])

    def test_知らない命令には正しい書き方を返す(self):
        bangou, _, err = self.yobu('--tamesi')
        self.assertEqual(bangou, 2)
        self.assertIn('--tameshi', err)

    def test_付いてくる設定と料金表がそのまま動く(self):
        for na in ('settei.json', 'ryokin.txt'):
            shutil.copy(KOKO / na, self.base / na)
        self.assertEqual(self.ugokasu()[0], 0)


if __name__ == '__main__':
    unittest.main()
