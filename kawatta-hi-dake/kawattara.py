'''数字が変わった日だけ、お知らせを出す見本。

使い方:
  python3 kawattara.py            数字を見て、変わっていたら知らせる
  python3 kawattara.py --tameshi  変わったことにして、試しに一回知らせる
'''
import csv
import io
import json
import os
import re
import sys
import unicodedata
import urllib.request
from datetime import datetime
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path

from okuru import GAMEN, SAKI, OkurenaiError, okuru

YOUBI = '月火水木金土日'
KOUMOKU = (
    '見るファイル',
    '見たい数字の前の言葉',
    '私がすること',
    '見る場所',
    '動いている知らせの曜日',
)
KAZU = re.compile(
    r'(?:[0-9]{1,3}(?:,[0-9]{3})+(?![0-9])|[0-9]+)(?:\.[0-9]+)?'
)


class SetteiError(Exception):
    '''設定ファイルを直さないと動けないとき。'''


class MirenaiError(Exception):
    '''数字を見られなかったとき。理由と、次にすることを持つ。'''

    def __init__(self, riyuu, suru):
        super().__init__(riyuu)
        self.riyuu = riyuu
        self.suru = suru


def totonoeru(text):
    '''全角と半角、空白の数の違いをそろえる。'''
    return ' '.join(unicodedata.normalize('NFKC', text).split())


def yomu_settei(base):
    path = base / 'settei.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        raise SetteiError(
            'settei.json がありません。kawattara.py と同じフォルダに置いてください。')
    except UnicodeDecodeError:
        raise SetteiError(
            'settei.json の文字を読めません。文字コードをUTF-8にして保存し直してください。')
    except json.JSONDecodeError as e:
        raise SetteiError(
            f'settei.json の{e.lineno}行目あたりの書き方が違います。'
            '" や , が抜けていないか見てください。'
            'ファイルの場所は / で区切ります。')
    if not isinstance(data, dict):
        raise SetteiError(
            'settei.json は、全体を { と } で囲んでください。')
    for na in KOUMOKU:
        if not isinstance(data.get(na), str) or not data[na].strip():
            raise SetteiError(
                f'settei.json の「{na}」が空か、ありません。'
                '" で囲んだ言葉を書いてください。')
    settei = {na: data[na].strip() for na in KOUMOKU}
    youbi = settei['動いている知らせの曜日']
    if youbi[0] not in YOUBI or youbi[1:] not in ('', '曜', '曜日'):
        raise SetteiError(
            'settei.json の「動いている知らせの曜日」は、'
            '月・火・水・木・金・土・日 のどれか一つにしてください。')
    settei['動いている知らせの曜日'] = youbi[0]
    settei['見たい数字の前の言葉'] = totonoeru(settei['見たい数字の前の言葉'])
    settei['届け先'] = str(data.get('届け先', GAMEN)).strip()
    if settei['届け先'] not in SAKI:
        raise SetteiError(
            'settei.json の「届け先」は、' + '・'.join(SAKI)
            + ' のどれか一つにしてください。')
    return settei


class PageNoMoji(HTMLParser):
    '''ページから、目に見える文字だけを拾う。'''

    KAKUSU = ('script', 'style', 'template')

    def __init__(self):
        super().__init__()
        self.moji = []
        self.kakure = 0

    def handle_starttag(self, tag, attrs):
        self.kakure += tag in self.KAKUSU

    def handle_endtag(self, tag):
        if tag in self.KAKUSU and self.kakure:
            self.kakure -= 1

    def handle_data(self, data):
        if not self.kakure:
            self.moji.append(data)


def yomu_page(url):
    '''ページの文字を一行につなげて返す。言葉と数字が別の行にあっても見つかる。'''
    req = urllib.request.Request(url, headers={'User-Agent': 'kawatta-hi-dake'})
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            code = res.headers.get_content_charset() or 'utf-8'
            text = res.read(5_000_000).decode(code, errors='replace')
    except (OSError, ValueError, LookupError):
        raise MirenaiError(
            'ページを開けませんでした。',
            'ブラウザで同じURLが開けるか確かめてください。'
            'ログインが要るページは、この見本では見られません。') from None
    page = PageNoMoji()
    page.feed(text)
    return [totonoeru(' '.join(page.moji))]


def yomu_gyou(path):
    '''見るファイルを、一行ずつの文字にして返す。'''
    kind = path.suffix.lower()
    if kind not in ('.txt', '.csv'):
        raise MirenaiError(
            f'「{path.name}」は、この見本では読めない種類のファイルです。',
            '.txt か .csv の形で保存し直し、settei.json の「見るファイル」に書いてください。')
    if not path.is_file():
        raise MirenaiError(
            f'「{path.name}」が見つかりません。',
            'ファイルの名前と場所が、settei.json の「見るファイル」と同じか確かめてください。')
    try:
        raw = path.read_bytes()
    except OSError:
        raise MirenaiError(
            f'「{path.name}」を開けません。',
            'ほかのアプリで開いていれば閉じて、もう一度動かしてください。')
    for code in ('utf-8-sig', 'cp932'):
        try:
            text = raw.decode(code)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise MirenaiError(
            f'「{path.name}」の文字を読めません。',
            '文字コードをUTF-8にして保存し直してください。')
    if kind == '.csv':
        try:
            rows = list(csv.reader(io.StringIO(text, newline='')))
        except csv.Error:
            raise MirenaiError(
                f'「{path.name}」を表として読めません。',
                'CSVの形で保存し直してください。')
        lines = [' '.join(row) for row in rows]
    else:
        lines = text.splitlines()
    return [totonoeru(line) for line in lines]


def sagasu(lines, kotoba):
    '''言葉と同じ行で、そのあとに最初に出てくる数字を返す。'''
    mitsuketa = set()
    kotoba_ari = False
    for line in lines:
        pos = line.find(kotoba)
        while pos != -1:
            kotoba_ari = True
            ushiro = pos + len(kotoba)
            kazu = KAZU.search(line, ushiro)
            if kazu:
                mitsuketa.add(Decimal(kazu.group().replace(',', '')))
            pos = line.find(kotoba, ushiro)
    if not kotoba_ari:
        raise MirenaiError(
            f'「{kotoba}」という言葉が見つかりません。',
            'ファイルを開き、数字のすぐ前の言葉を settei.json の'
            '「見たい数字の前の言葉」に写してください。')
    if not mitsuketa:
        raise MirenaiError(
            f'「{kotoba}」のあとに、数字がありません。',
            '同じ行に数字があるか、ファイルを開いて確かめてください。')
    if len(mitsuketa) > 1:
        raise MirenaiError(
            f'「{kotoba}」のあとに、違う数字がいくつもあります。',
            'settei.json の「見たい数字の前の言葉」を、'
            '一か所に決まる長さまで長くしてください。')
    return mitsuketa.pop()


def yomu_mae(path, settei):
    '''前に見た値を返す。まだ無いときや、見るものを替えたときは None。'''
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        onaji = (data['見るファイル'] == settei['見るファイル']
                 and data['言葉'] == settei['見たい数字の前の言葉'])
        return Decimal(data['値']) if onaji else None
    except (ValueError, KeyError, TypeError, ArithmeticError):
        raise MirenaiError(
            '前に見た値の記録が壊れていて、比べられません。',
            'kiroku フォルダの mae.json を消して、もう一度動かしてください。'
            '今の数字から覚え直します。')


def nokosu_mae(path, settei, atai):
    data = {
        '見るファイル': settei['見るファイル'],
        '言葉': settei['見たい数字の前の言葉'],
        '値': str(atai),
    }
    kari = path.with_suffix('.tmp')
    kari.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    os.replace(kari, path)


def kakitasu(path, text):
    with path.open('a', encoding='utf-8') as f:
        f.write(text + '\n')


def bun(nani, suru, basho):
    '''お知らせには、いつもこの三つを入れる。'''
    return f'{nani}\nすること：{suru}\n見る場所：{basho}'


def ugokasu(base, now, tameshi=False):
    '''一回分の仕事をする。(終わり方の番号, 画面に出す文) を返す。'''
    base = Path(base)
    settei = yomu_settei(base)
    kiroku = base / 'kiroku'
    kiroku.mkdir(exist_ok=True)
    mae_path = kiroku / 'mae.json'
    kotoba = settei['見たい数字の前の言葉']
    suru = settei['私がすること']
    basho = settei['見る場所']

    ima = None
    oboeru = False
    oshirase = None
    bangou = 0
    try:
        miru = settei['見るファイル']
        lines = (yomu_page(miru) if miru.startswith('https://')
                 else yomu_gyou(base / Path(miru).expanduser()))
        ima = sagasu(lines, kotoba)
        mae = yomu_mae(mae_path, settei)
    except MirenaiError as e:
        bangou = 1
        handan = '数字を比べられなかったので、知らせました'
        oshirase = bun('数字を確かめられませんでした。' + e.riyuu, e.suru, basho)
    else:
        if tameshi:
            handan = '試しなので、変わったことにして知らせました'
            oshirase = bun(
                f'【試し】「{kotoba}」が {ima:,} から {ima + 100:,} に'
                '変わったことにしています。', suru, basho)
        elif mae is not None and mae != ima:
            handan = f'前の値 {mae:,} から変わったので、知らせました'
            oshirase = bun(
                f'「{kotoba}」が {mae:,} から {ima:,} に変わりました。',
                suru, basho)
            oboeru = True
        else:
            if mae is None:
                handan = 'はじめて見たので、この数字を覚えました'
                oboeru = True
            else:
                handan = '前の値と同じです'
            # 決めた曜日には、はじめての回でも「ちゃんと動いています」を出す。
            if YOUBI[now.weekday()] == settei['動いている知らせの曜日']:
                handan += '。週に一回の知らせを出しました'
                oshirase = bun(
                    f'ちゃんと動いています。「{kotoba}」は {ima:,} です。',
                    '何もしなくて大丈夫です。', basho)
            else:
                handan += '。お知らせは出していません'

    toki = now.strftime('%Y-%m-%d %H:%M')
    # 先に知らせてから値を覚える。逆にすると、知らせに失敗した変化が消えてしまう。
    okurenai = ''
    if oshirase:
        kakitasu(kiroku / 'oshirase.txt', f'{toki}\n{oshirase}\n')
        try:
            okuru(settei['届け先'], oshirase)
        except OkurenaiError as e:
            # 値を覚えずに終える。次の回に、同じ変化をもう一度送ろうとする。
            okurenai, oboeru, bangou = str(e), False, 1
            handan += '。でも、届け先には送れませんでした'
    if oboeru:
        nokosu_mae(mae_path, settei, ima)
    mita = '見られませんでした' if ima is None else f'{ima:,}'
    kakitasu(kiroku / 'ugoita.txt', f'{toki}　見た数字：{mita}　判断：{handan}')

    gamen = f'見た数字：{mita}\n判断：{handan}'
    if oshirase:
        gamen += f'\n\n--- お知らせ ---\n{oshirase}'
        saki = settei['届け先']
        if okurenai:
            gamen += f'\n\n送れませんでした。{okurenai}'
        elif saki != GAMEN:
            gamen += f'\n\n{saki}に送りました。スマホで届いたか見てください。'
    return bangou, gamen


def main(argv, base=None):
    if argv in (['-h'], ['--help']):
        print(__doc__.strip())
        return 0
    if argv not in ([], ['--tameshi']):
        print('その書き方は分かりません。次のどちらかで動かしてください。\n'
              '  python3 kawattara.py\n'
              '  python3 kawattara.py --tameshi', file=sys.stderr)
        return 2
    if base is None:
        base = Path(__file__).resolve().parent
    try:
        bangou, gamen = ugokasu(base, datetime.now(), tameshi=bool(argv))
    except SetteiError as e:
        print(f'設定を直してください。{e}', file=sys.stderr)
        return 2
    except OSError:
        print('kiroku フォルダに書き込めないか、設定ファイルを開けません。'
              'フォルダに書き込めるか、中のファイルをほかのアプリで'
              '開いていないかを確かめて、もう一度動かしてください。',
              file=sys.stderr)
        return 1
    print(gamen)
    return bangou


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
