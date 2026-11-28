# 올팍뷰 (OLPARK-VIEW)

올림픽공원 공연 관람객을 위한 좌석 시야·이동 안내 웹 프로토타입입니다.
2026 한국체육산업개발(주) 공공데이터 활용 경진대회 활용사례입니다. 해당 기관의 공식 서비스가 아닙니다.

## 기능
- 예매 전(자리 비교) / 예매 후(방문 동선) 갈래, 하루 안내 카드(이미지 저장·좌석 링크)
- 1인칭 '시야만 보기', 좌석 비교(3D 시야 그림과 상대 비교)
- KSPO DOME 3D 좌석 선택과 1인칭 시야(근사), 다른 공연장 4곳 3D 근사
- 좌석에서 화장실·매점·출구까지의 안내(경로는 가정)
- 2025년 시간대별 주차 패턴, 공연 달력과 예매처 연결
- 물·간식, 물품보관 위치 안내(2026-11-28 기준 고정 내용)

## 알아 둘 점
- 좌석 열·번호, 높이, 무대 위치, 이동 경로는 가정이며 게이트 혼잡 표시는 예시입니다. 대피 안내는 실제 비상 대피 동선이 아닙니다.
- 현재 날씨·지하철 도착정보는 추후 연동 예정이라 웹 공개본에는 표시되지 않습니다.
- 실시간 주차대수는 기관 페이지에서 읽지 못하면 "확인 불가"로 표시합니다.
- 홈페이지 도면 이미지는 이 저장소에 포함하지 않았습니다.

## 실행
`index.html`을 웹에서 열면 됩니다. 3D 표시에는 인터넷 연결이 필요합니다.
날씨·지하철 중계를 시험하려면 인증키를 `~/.config/olpark-view/keys.env`에 두고 `python3 server.py`를 실행합니다.

## 데이터와 출처
- 한국체육산업개발(주): 영문 공연정보(공공데이터포털 15149169), 올림픽공원 차량입출차·공연·날씨 연계 데이터(15164822, 집계값)
- 서울교통공사: 물품보관함 위치정보(공공데이터포털 15044234)
- 올림픽공원 홈페이지: 편의시설·공연 일정 안내, 좌석 배치도·평면도를 참고해 위치를 근사
- 3D 외관: This work is based on "KCISA-올림픽 체조경기장" (https://sketchfab.com/3d-models/kcisa-513365709b764e448172f948148cc7e3) by Korea Culture Information Service Agency (https://sketchfab.com/kcisameta) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/)
- 파일에 포함된 공원 지도 자료(현재 화면에서는 사용하지 않음): © OpenStreetMap contributors, ODbL (https://www.openstreetmap.org/copyright)
- 파일에 포함된 지형 자료(현재 화면에서는 사용하지 않음): AWS Terrain Tiles (https://registry.opendata.aws/terrain-tiles/, 출처 표기 안내 https://github.com/tilezen/joerd/blob/master/docs/attribution.md)
- Three.js(MIT), Pretendard(OFL)
