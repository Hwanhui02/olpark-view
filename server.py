#!/usr/bin/env python3
"""올팍뷰 중계 서버: 인증키를 브라우저에 보내지 않고 현재 날씨와 지하철 도착정보를 넘겨준다.

실행: python3 server.py            → http://127.0.0.1:8799
점검: python3 server.py --selftest
키:   ~/.config/olpark-view/keys.env 의 OLPARK_KMA_KEY(공공데이터포털), OLPARK_SEOUL_KEY(서울 열린데이터광장)
"""
import datetime
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, 'index.html')
KEYS = os.path.expanduser('~/.config/olpark-view/keys.env')
KMA_URL = 'https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getUltraSrtNcst'
# 서울 실시간 API는 HTTPS 접속이 되지 않아 HTTP로 호출한다(키가 암호화 없이 전송된다).
SEOUL_URL = 'http://swopenapi.seoul.go.kr/api/subway/{key}/json/realtimeStationArrival/0/20/{station}'
LAT, LON = 37.5206, 127.1214  # 올림픽공원 중심 부근
# 역 이름 표기는 실제 인증키로 확인하기 전이라 후보를 차례로 조회한다.
STATIONS = {'올림픽공원': ['올림픽공원'], '몽촌토성': ['몽촌토성', '몽촌토성(평화의문)'], '한성백제': ['한성백제']}
LINES = {'1005': '5호선', '1008': '8호선', '1009': '9호선'}
PTY = {'0': '비·눈 없음', '1': '비', '2': '비/눈', '3': '눈', '5': '빗방울', '6': '빗방울·눈날림', '7': '눈날림'}
KST = datetime.timezone(datetime.timedelta(hours=9))
CACHE = {}


def load_key(name):
    try:
        with open(KEYS, encoding='utf-8') as f:
            for line in f:
                if line.startswith(name + '='):
                    return line.split('=', 1)[1].strip()
    except OSError:
        pass
    return ''


def kma_grid(lat, lon):
    """기상청 격자 변환(Lambert 정각원추도법, 기상청 안내 상수)."""
    re_, grid, slat1, slat2, olon, olat, xo, yo = 6371.00877, 5.0, 30.0, 60.0, 126.0, 38.0, 43, 136
    d = math.pi / 180
    r = re_ / grid
    s1, s2, ol, oa = slat1 * d, slat2 * d, olon * d, olat * d
    t = lambda a: math.tan(math.pi * 0.25 + a * 0.5)
    sn = math.log(math.cos(s1) / math.cos(s2)) / math.log(t(s2) / t(s1))
    sf = t(s1) ** sn * math.cos(s1) / sn
    ro = r * sf / t(oa) ** sn
    ra = r * sf / t(lat * d) ** sn
    th = (lon * d - ol) * sn
    return int(ra * math.sin(th) + xo + 0.5), int(ro - ra * math.cos(th) + yo + 0.5)


def get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=10) as res:
        return json.loads(res.read().decode('utf-8'))


def parse_weather(data):
    """초단기실황 응답 → 화면용 값. 강수형태(PTY)가 없으면 실패로 본다."""
    items = data['response']['body']['items']['item']
    v = {i['category']: str(i['obsrValue']) for i in items}
    if v.get('PTY') not in PTY:
        raise ValueError('PTY')
    at = items[0]['baseDate'] + items[0]['baseTime']
    return {'ok': True, 'wet': v['PTY'] != '0', 'sky': PTY[v['PTY']], 'temp': v.get('T1H'), 'rain1h': v.get('RN1'),
            'at': '%s-%s-%s %s:%s' % (at[:4], at[4:6], at[6:8], at[8:10], at[10:12])}


def parse_subway(data):
    return [{'line': LINES.get(r.get('subwayId'), r.get('subwayId')), 'dir': r.get('updnLine'),
             'to': r.get('trainLineNm'), 'msg': r.get('arvlMsg2'), 'at': r.get('recptnDt')}
            for r in data.get('realtimeArrivalList', [])]


def weather():
    key = load_key('OLPARK_KMA_KEY')
    if not key:
        return {'ok': False, 'reason': '기상청 인증키 없음'}
    nx, ny = kma_grid(LAT, LON)
    now = datetime.datetime.now(KST) - datetime.timedelta(minutes=15)  # 정시 자료는 조금 늦게 올라온다
    for back in (0, 1):
        t = now - datetime.timedelta(hours=back)
        q = urllib.parse.urlencode({'serviceKey': urllib.parse.unquote(key), 'dataType': 'JSON', 'numOfRows': 20,
                                    'pageNo': 1, 'base_date': t.strftime('%Y%m%d'), 'base_time': t.strftime('%H00'),
                                    'nx': nx, 'ny': ny})
        try:
            return parse_weather(get_json(KMA_URL + '?' + q))
        except Exception as e:  # 오류 내용에 키가 든 주소가 섞이지 않게 종류만 남긴다
            print('weather fail', type(e).__name__, flush=True)
    return {'ok': False, 'reason': '기상청 응답을 읽지 못함'}


def subway(station):
    if station not in STATIONS:
        return {'ok': False, 'reason': '지원하지 않는 역'}
    key = load_key('OLPARK_SEOUL_KEY')
    if not key:
        return {'ok': False, 'reason': '서울 열린데이터광장 인증키 없음'}
    for name in STATIONS[station]:
        try:
            data = get_json(SEOUL_URL.format(key=urllib.parse.quote(key, safe=''), station=urllib.parse.quote(name)))
        except Exception as e:
            print('subway fail', type(e).__name__, flush=True)
            return {'ok': False, 'reason': '서울시 응답을 읽지 못함'}
        rows = parse_subway(data)
        if rows:
            return {'ok': True, 'rows': rows}
    code = str((data.get('errorMessage') or data).get('code', ''))[:20]
    return {'ok': False, 'reason': '도착 정보 없음' + (' (' + code + ')' if code else '')}


def cached(k, ttl, fn):
    """호출 한도를 아끼려고 잠깐 저장한다. 실패는 짧게만 저장한다."""
    hit = CACHE.get(k)
    if hit and time.time() < hit[0]:
        return hit[1]
    val = fn()
    CACHE[k] = (time.time() + (ttl if val['ok'] else 15), val)
    return val


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        if u.path in ('/', '/index.html', '/olpark_view_3d.html'):
            with open(PAGE, 'rb') as f:
                return self.send(200, 'text/html; charset=utf-8', f.read())
        if u.path == '/api/weather':
            return self.send_json(cached('w', 300, weather))
        if u.path == '/api/subway':
            st = urllib.parse.parse_qs(u.query).get('station', [''])[0]
            if st not in STATIONS:
                return self.send_json(subway(st))
            return self.send_json(cached('s' + st, 30, lambda: subway(st)))
        self.send(404, 'text/plain', b'not found')  # 폴더의 다른 파일은 내보내지 않는다

    def send_json(self, obj):
        self.send(200, 'application/json; charset=utf-8', json.dumps(obj, ensure_ascii=False).encode('utf-8'))

    def send(self, code, kind, body):
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def selftest():
    assert kma_grid(37.5665, 126.9780) == (60, 127)  # 서울시청(기상청 격자표의 서울 값)
    item = lambda c, v: {'category': c, 'obsrValue': v, 'baseDate': '20261127', 'baseTime': '1400'}
    w = parse_weather({'response': {'body': {'items': {'item': [item('PTY', '1'), item('T1H', '3.2'), item('RN1', '0.5')]}}}})
    assert w['wet'] and w['sky'] == '비' and w['at'] == '2026-11-27 14:00'
    for bad in ({}, {'response': {'body': {'items': {'item': [item('T1H', '1')]}}}}):
        try:
            parse_weather(bad)
        except (KeyError, ValueError):
            pass
        else:
            raise AssertionError('잘못된 응답이 통과됨')
    r = parse_subway({'realtimeArrivalList': [{'subwayId': '1005', 'updnLine': '상행', 'trainLineNm': 'x', 'arvlMsg2': 'y', 'recptnDt': 'z'}]})
    assert r[0]['line'] == '5호선' and parse_subway({'code': 'INFO-200'}) == []
    assert subway('서울역')['ok'] is False
    print('selftest OK, grid', kma_grid(LAT, LON))


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        selftest()
    else:
        print('http://127.0.0.1:8799 (끝내려면 Ctrl+C)', flush=True)
        ThreadingHTTPServer(('127.0.0.1', 8799), Handler).serve_forever()
