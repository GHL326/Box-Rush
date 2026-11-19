# Box Rush · 최종 추격전

주황색 배송 트럭으로 3차선 도로의 화물을 지킨다. 일반 모드는 40초, 50초, 60초 구간으로 구성되며 세 번째 구간의 마지막 20초가 보스전이다. 내구도와 화물을 각각 1 이상 유지하면 배달 성공이다.

## 실행과 조작

Windows에서 run.bat을 실행한다. 이 PC에서는 기존 바탕화면 프로젝트의 가상환경을 사용할 수 있다. 새 PC에서는 Python 3.10 이상을 설치한 후 setup.bat을 한 번 실행한다. 영문 계기판과 메뉴는 Windows의 Bahnschrift, 시간·점수는 Consolas Bold를 사용한다. BOX_RUSH_FONT로 메뉴 글꼴을 지정할 수 있다.

| 입력 | 기능 |
|---|---|
| Enter, ↑↓ | 메뉴 확인, 적재량·정비 선택 |
| ← → | 누르는 동안 자유 조향 |
| ↑ / ↓ 유지 | 가속 / 제동. 차가운 상태에서 2초 연속 제동하면 과열된다. 40%까지 식은 뒤 ↓를 새로 누르면 다시 제동한다. |
| Space | 1.5초 부스터, 재사용 8초 |
| Shift + ← → | 누른 방향으로 긴급 회피, 재사용 10초 |
| Esc | 일시정지와 재개 |
| M, [ / ], - / = | 음소거, 음악 음량, 효과음 음량 |
| 결과에서 ↑↓ / Enter / R | 다시 도전·메인 화면 선택 / 확인 / 즉시 재도전 |
| 창 닫기 | 종료 |

부스터, 감속, 가속 순서로 입력을 적용한다. 부스터와 회피 중에도 장애물에 부딪힌다. 기름과 경량화는 이동 시간과 대기에 곱셈 적용하며 경량화 재획득 시 5초로 갱신한다. 정비소 경량화는 다음 구간의 이동 후 대기만 15% 줄인다. 보호막은 화물·내구도 피해를 한 번 막는다.

## 구현과 리소스

- main.py는 입력과 게임 루프, game.py는 플레이어·진행·점수·정비, config.py는 구간·적재량·점수·음량 등 주요 수치, render.py는 화면을 담당한다. run.bat은 실행 옵션 전달과 기존 가상환경 사용을 지원한다.
- patterns.py가 장애물 7패턴과 시간대별 차선 도달 가능성을 검사한다. 최대 적재량 기준으로 회피 경로를 찾지 못하면 생성이나 공격을 미룬다. enemy.py는 빨간 추격차, 차단 SUV, 약탈 픽업, 투척 화물차, 네 패턴의 최종 보스를 담당한다.
- 일반 도로, 공사 구간, 최종 추격 구간은 도로 구조를 공유한다. 차선 경고, 방향지시등, 약탈 게이지, 보스 경고, 잔상, 보호막과 한국어 HUD가 게임 상태를 반영한다.
- 기존 PNG 8개를 유지했다. 신규 PNG 17개는 enemy_chaser, enemy_blocker, enemy_thief, enemy_thrower, boss_truck, civilian_car, oil, item_cargo, item_repair, item_shield, item_lightweight, impact, boost, smoke, shield_effect, speed_line, warning_arrow이다. 차량은 제공 견본을 참조해 생성한 시트에서 분리했고 아이템과 효과는 제공 견본의 개별 도안에서 추출·가공했다. Pillow가 있는 개발 환경에서 python tools/build_art.py tools/vehicle_atlas.png 로 다시 만들 수 있다.
- sound.py와 resources/audio 폴더에 WAV가 있다. 효과음은 select, engine, crash, box_drop, accelerate, brake, boost, dodge, pickup, repair, shield, enemy_spawn, warning, boss_warning, stage_clear, victory, game_over이다. 배경 음악은 menu, road, danger, boss_music이다. 모두 tools/build_audio.py에서 합성했다.
- 최초 밸런스에서 적 경고 시간을 1.45초로 정했다. 무거운 차량도 경고를 인식하고 차선을 바꿀 시간을 주기 위해서다. 보스 이중 차단은 투척 후에도 2차선 이동 여유를 계산한다. 점수 등급, 가속 보너스, 아이템 빈도와 음량은 config.py에서 변경할 수 있다. 패턴별 배치와 적 움직임은 patterns.py와 enemy.py에서 조정한다.

## 테스트 모드

프로젝트 폴더의 터미널에서 실행한다.

~~~bat
run.bat --stage 2 --enemy thief --seed 17 --debug
run.bat --boss --god --debug
run.bat --stage 3 --pattern cross --item shield --debug
run.bat --test-mode
~~~

--debug는 FPS와 충돌 영역, 적 상태를 표시한다. --god는 피해 면제이며 --test-mode는 구간 시간을 3초로 압축한다. 지정 가능한 이름은 run.bat --help에서 확인할 수 있다. 빠른 모드의 보스 구간은 1초이므로 보스 패턴 검증에는 --boss를 사용한다.

## 확인 결과와 범위

- tests/test_game.py와 tests/test_encounters.py의 자동 검사 14개 통과. 12개 시드에서 무적 자동 진행으로 150초 전체 상태 전환을 확인했다. 별도 검사로 실제 피해·실패, 적 공격과 회피, 정비·아이템, 점수 독립성, 40개 시드의 패턴 배치, 30/60/120 FPS를 검증했다.
- tools/check_scenes.py로 Windows pico2d 1.5.1에서 그림 25개, 효과음 17개, 음악 4개를 로드했다. SDL 입력, 음악 재생 상태, 화면 12개를 자동 검사했다. 로직 검사는 python -B -m unittest discover -s tests, 그래픽 검사는 기존 가상환경에서 python tools/check_scenes.py screenshots 로 재현한다.
- 실제 사람의 150초 완주, 스피커에서 들리는 음량 균형, 난이도와 적재량별 승률은 다음 플레이 테스트의 확인 항목이다. 안전 경로 검사는 기본 속도를 가정한 보수적인 예측이다. 사용자가 가속·부스터로 접근 속도를 바꾸는 모든 순간의 안전을 보장하지 않는다.


## 아케이드 화면

Start → Pick a Job → Drive (Free Run은 Choose Boxes를 거침). 주행 중 Esc로 Resume, How to Play, Main Menu, Quit 메뉴를 연다. 규칙에서 Enter 또는 Esc로 돌아간다. 메인 복귀·종료는 취소가 기본값이다. 차량 파손과 마지막 화물 손실은 1.35초 연출 후 결과가 나온다. 동시 소진은 차량 파손으로 표시한다. 점수와 게임 시간은 실패 순간 고정된다. 로고는 직접 그린 전용 레터링이다. 시스템 폰트 파일은 포함하지 않는다.

## 차량 사운드와 시인성

차량 소리는 합성 엔진 루프 네 개를 속도 상태에 따라 이어 붙여 재생한다. 브레이크와 회피에는 타이어 마찰음, 충돌에는 금속음, 적 경고에는 경적을 사용한다. 새 소리는 tools/build_audio.py로 다시 만들 수 있다. 공격 대상은 차선 가장자리와 WATCH 또는 HIT 표시로 확인한다. 메뉴와 주행 안내는 영어로 표시한다.



## 자유 조향 확장판

- 좌우 방향키를 눌러 도로 안을 자유롭게 움직인다. 화물이 많으면 차가 느리게 반응한다.
- 정비를 마친 뒤 첫 정비소에서 Grip Tires 또는 Cargo Net을 고른다.
- Last Box에서 새로 실은 상자가 먼저 떨어진다. 처음 실은 상자의 파란 표시를 확인할 수 있다.
- Route Code는 버전·시드·일감·출발 적재량을 담는다. 타이틀에서 코드를 입력하거나 F2로 붙여넣고 Enter를 누른다. 같은 버전과 같은 시뮬레이션 시점의 입력으로 같은 결과를 재현할 수 있다.
- 터널에서 LOCKED가 표시되면 일반 좌우 조향으로 방호벽의 경로를 벗어난다.
- 장면 확인용 명령은 run.bat --scene lure, run.bat --scene pit, run.bat --scene arrival이다. lure는 고정 시드의 25초 연습이다.
- 새 오디오는 tools/build_route_audio.py로 다시 만들 수 있다.

- B2 코드는 자유 배치 버전이다. 이 버전은 도로 전체에서 장애물과 아이템 위치를 고른다. B1 코스는 이전 버전으로 재현한다.
- 내구도 2칸에는 앞 모서리·범퍼 손상, 1칸에는 유리 균열·후미등 고장·옅은 연기가 더해진다. 수리하면 회복한 칸에 맞춰 외형도 돌아온다.
