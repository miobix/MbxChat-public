> 이 문서는 영어 원문을 AI의 도움을 받아 번역했으며, 한국어 사용자의 검토는 거치지 않았습니다. 내용이 다르면
> 영어판이 기준입니다. [English](README.md)

# MbxChat

MbxChat은 한국어 글쓰기를 연습하는 텔레그램 봇으로, 로컬 오픈 모델 위에서 LangGraph 에이전트로 만들었습니다. 하고
싶은 말을 보내면 한국어로 써 주고, 학습자용 사전에서 단어를 확인하고, 쓸모 있는 부분을 [Anki](https://apps.ankiweb.net/)
카드로 만들어 줍니다. 연습 모드에서는 하루 동안 작문 문제를 보내고, 답을 채점하고, 반복되는 실수를 기억해 다음
문제를 그쪽으로 향하게 합니다. 모델까지 모두 한 대의 컴퓨터에서 Docker로 돌아가며, 유료 모델 API는 쓰지 않습니다.

**데모: [miobix.github.io/MbxChat-public](https://miobix.github.io/MbxChat-public/)** (영어 화면). 봇의 실제 코드로
녹화한 실행을 재생하며, 모델을 호출하는 부분은 없습니다. 각 부분이 무엇인지는 아래 [데모 둘러보기](#데모-둘러보기)에
있습니다.

단위(unit) 13개로 만들었고, 단위마다 브랜치 하나와 PR 하나입니다. 각 부분의 작동 방식과 측정 결과는
[docs/FEATURES.ko.md](docs/FEATURES.ko.md)에, 현재 상태는 `docs/STATUS.md`(영어)에 있습니다.

## 메시지가 처리되는 과정
**캡처(capture)**, 학습자가 하고 싶은 말을 보낼 때:
1. **먼저 묻기.** 모든 텍스트가 캡처 후보이며, 봇은 캡처하기 전에 먼저 묻습니다. `//` 뒤에 상황을 붙일 수 있습니다
   (`can we push the meeting // to my boss`).
2. **에이전트.** 도구를 호출하는 에이전트(Ollama의 gemma4:e4b)가 단어인지 문장인지 판단하고, 직접 찾아봅니다.
   학습자용 사전(krdict), 학습자가 아는 문법과 저장한 용어, 그리고 선택적으로 함께 쓰는 읽기 앱의 예문입니다.
3. **초안.** 단어는 사전 뜻과, 어간이 일치하는 예문이 담긴 카드가 됩니다. 문장은 높임말과 반말 버전, 설명 한 줄,
   krdict로 확인한 내용어, 비평 단계를 거쳐 재사용할 수 있는 청크(chunk)를 최대 세 개 얻습니다.
4. **검토.** 학습자는 청크마다 버튼을 눌러 승인, 수정, 건너뛰기를 합니다. 승인한 카드는 Anki로 가고, Anki가 닫혀
   있으면 대기열에서 기다립니다.

**연습**, `/practice` 이후 또는 하루 중 정해진 시각에:
1. **문제.** "이 문법으로 문장 쓰기" 또는 "한국어로 말하기"이며, 공개된 국립국어원(NIKL) 목록과 이 프로젝트를
   위해 쓴 문장에서 나옵니다.
2. **채점.** 참고 답과 같은 답은 모델 호출 없이 정답입니다. 나머지는 채점 모델로 가서 판정과 고친 문장을 받고,
   고친 문장은 단어 단위 차이로 보여 줍니다.
3. **기억.** 답과 고친 문장을 형태소 단위로 맞춰 실수에 태그를 붙입니다(조사, 어미, 맞춤법, 띄어쓰기). 30일 안에
   같은 항목을 두 번 틀리면 약점이 됩니다.
4. **조준.** 문제 세 개 중 많아야 하나가 약점을 겨냥하며, 이유를 말해 주는 🎯 줄이 붙습니다. 문법 항목은
   3/10/30/90일 간격으로 다시 나옵니다.

**범위:** MbxChat은 학습자 한 명을 위한 봇이고, 한 명에게 필요한 것보다 많은 것을 돌립니다. MCP 도구 서버, 트레이싱,
Prometheus, Grafana, 경보입니다. 이 부분들은 만들고 운영하는 연습을 하려고 일부러 더했고, 각각 실제로 중요한
것처럼 측정했습니다.

## 데모 둘러보기
데모는 기능 목록(왼쪽), 봇의 메시지와 버튼 누름을 재생하는 채팅(가운데), 무슨 일이 일어나는지에 대한
설명(오른쪽)으로 열립니다. 기능을 고른 다음 보낼 메시지를 고릅니다. 데모 화면은 영어입니다.

**문장 캡처.** "I'm running ten minutes late // texting a friend"(10분쯤 늦을 것 같아 // 친구에게 문자): 봇은 요청과
상황을 되풀이하고, 높임말과 반말 버전에 차이를 설명하는 한 줄을 붙인 다음, 검토할 청크 두 개를 내놓습니다. 둘 다
승인했고, 녹화하는 동안 Anki가 닫혀 있었기 때문에 카드는 대기열에 들어갑니다.

![문장 캡처: 높임말과 반말 한국어, 승인한 청크 카드 두 장](docs/img/demo-capture-sentence.png)

**단어 캡처.** "postpone"은 미루다가 되고, krdict에서 가져온 뜻과 예문 세 개가 붙습니다(카드는 각 예문의 출처를
밝힙니다). 카드 한 장으로 승인합니다.

![단어 캡처: krdict 뜻과 예문이 붙은 미루다](docs/img/demo-capture-word.png)

**문법 찾기.** `/grammar 는데`는 국립국어원 문법 목록의 항목을 등급, 말투, 예문, 자주 헷갈리는 형태와 함께
설명합니다. **I know this**(알고 있음)를 누르면 연습에서 빠집니다. 모델은 호출하지 않습니다.

![-는데 문법 찾기](docs/img/demo-grammar.png)

**연습과 기억.** 앞서 을/를 실수 두 번을 미리 넣어 두었기 때문에, 문제가 그 약점을 겨냥합니다(🎯 You missed 책을
2 times). 답에서 조사가 빠졌고, 채점기는 Nearly(거의 맞음)라고 판정하며 고친 문장을 보여 줍니다.

![연습: 약점을 겨냥한 문제, 빠진 조사를 잡아냄](docs/img/demo-practice.png)

## 실행하기
**필요한 것:** Docker(Compose 2.18+), git, 같은 컴퓨터의 [Ollama](https://ollama.com). GPU는 선택입니다. GPU에서는
답 하나를 약 1.4초, CPU에서는 약 11초에 채점합니다([하드웨어](docs/FEATURES.ko.md#하드웨어)).

1. 텔레그램의 [@BotFather](https://t.me/BotFather)로 봇을 만들고(`/newbot`) 토큰을 복사합니다. 봇을 쓸 계정의
   숫자 텔레그램 사용자 ID를 알아 둡니다(예: @userinfobot). 봇은 그 사용자에게만 답합니다.
2. 모델을 한 번 받아 둡니다: `ollama pull gemma4:e4b`.
3. 실행합니다:

```sh
git clone https://github.com/miobix/MbxChat-public.git
cd MbxChat-public
cp .env.example .env          # TELEGRAM_BOT_TOKEN과 TELEGRAM_ALLOWED_USER_ID 설정
docker compose up -d --build
curl http://127.0.0.1:8005/health
```

봇에게 `/start`를 보냅니다. 변경 사항을 받은 뒤에는 `docker compose up -d --build`를 다시 실행합니다(서비스 이름
없이 그대로. `bot`과 `mcp`가 이미지 하나를 함께 씁니다). 모든 서비스에 `restart: unless-stopped`가 있어서,
Docker가 시작될 때마다 스택이 다시 올라옵니다.

**설정(`.env`):**

| 변수 | 필요한 곳 | |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | 전부 | @BotFather에서 받음 |
| `TELEGRAM_ALLOWED_USER_ID` | 전부 | 허용된 사용자 한 명의 숫자 텔레그램 ID. 다른 사람은 무시함 |
| `KRDICT_API_KEY` | 사전 확인 | https://krdict.korean.go.kr/openApi/openApiInfo 에서 무료. 없으면 확인 안 함 |
| `PRACTICE_TZ`, `PRACTICE_PINGS` | 연습 알림 | IANA 시간대와 현지 시각(기본값 UTC, 10:00, 13:00, 17:00, 21:00). 비우면 알림 없음 |
| `ANKI_DECK`, `ANKI_WORD_DECK` | Anki | 청크 카드와 단어 카드의 덱(처음 쓸 때 만들어짐) |
| `MBXREAD_URL` | 선택 | 실행 중인 [MbxRead](https://github.com/miobix/MbxRead-public): 서재 예문과 저장한 용어 |
| `CAPTURE_MODEL`, `CAPTURE_MODEL_ID` | 선택 | 다른 Ollama 모델과 그 digest 접두사(시작할 때 확인) |
| `POSTGRES_PASSWORD`, `BACKUP_DIR` | 선택 | 기본값 `mbxchat`, `./backups`. 데이터베이스는 127.0.0.1에서만 받음 |

봇은 `host.docker.internal:11434`에서 Ollama에 접속합니다. 같은 컴퓨터에서 MbxRead가 돌아가면 그 포트의 compose
`ollama` 서비스를 그대로 쓸 수 있고, 두 앱이 모델 하나를 함께 씁니다.

**선택 부분:**
- **Anki:** AnkiConnect 애드온(코드 `2055492159`)을 설치한 Anki 데스크톱을 같은 컴퓨터에서 열어 둡니다. Anki가
  닫혀 있는 동안 승인한 카드는 대기열에 쌓이고, Anki가 열리면 1분 안에 보내집니다(`/queue`로 볼 수 있음).
- **MbxRead:** `MBXREAD_URL`을 설정하면 캡처가 MbxRead 서재에서도 예문을 찾고, 연습에서 그곳에서 배우는 단어를 쓸
  수 있습니다. 설정하지 않으면 둘 다 꺼지고 나머지는 똑같이 작동합니다. 저장한 용어는 호스트에서 가져옵니다
  (가져오기 도구는 `.env`를 읽지 않습니다):
  `MBXREAD_URL=http://127.0.0.1:8002 python -m mbxchat.importer`.
- **트레이싱:** http://127.0.0.1:6006 의 Arize Phoenix에서 모든 모델 호출과 도구 호출을 볼 수 있습니다.
- **모니터링:** Grafana는 http://127.0.0.1:3005, Prometheus는 http://127.0.0.1:9090 입니다. 봇이 멈추거나 폴링이
  멎으면 Alertmanager가 약 2분 안에 허용된 채팅으로 텔레그램 메시지를 보내고, 회복되면 한 번 더 보냅니다.
- 모든 웹 UI는 127.0.0.1에서만 받고 로그인이 없습니다. 포트를 외부에 공개하지 마세요.

봇은 텍스트만 다룹니다. 음성 메시지는 범위 밖입니다.

**백업과 컴퓨터 옮기기:** `backup` 서비스가 매일 `mbxchat-<date>.dump`(`pg_dump -Fc`)를 `BACKUP_DIR`에 쓰고 최신
14개를 남깁니다. 덤프가 실패하면(예: 데이터베이스가 아직 시작 중일 때) 그날의 덤프가 생길 때까지 5분마다 다시
시도합니다(`docker compose logs backup`에 덤프마다, 그리고 첫 실패가 나옵니다). 데이터베이스에는 캡처, 답, 실수 기억이 들어
있고 다른 곳에는 없으므로, 덤프를 다른 곳에도 복사해 두세요. 복원하려면 저장소를 받고 `.env`를 복사한 다음:

```sh
docker compose up -d --wait db
docker compose exec -T db pg_restore -U mbxchat -d mbxchat --clean --if-exists < backups/mbxchat-<date>.dump
docker compose up -d --build
```

**테스트**에는 Python 3.14와 실행 중인 데이터베이스가 필요합니다. 의존성은 해시와 함께 고정되어 있습니다
(`requirements*.txt`, pip-tools로 `requirements*.in`에서 컴파일):

```sh
py -3.14 -m venv .venv                      # Linux/macOS: python3.14 -m venv .venv
.venv/Scripts/python -m pip install --require-hashes -r requirements-dev.txt
docker compose up -d --wait db              # 테스트가 사용함 (127.0.0.1:5434)
.venv/Scripts/python -m pytest tests -q     # 오프라인: 텔레그램, 모델, krdict, Anki는 가짜
```

테스트마다 버리는 데이터베이스를 쓰므로 실제 데이터는 건드리지 않습니다. 의존성을 추가하려면 `.in` 파일을 고치고
`requirements.txt`를 다시 컴파일한 뒤, dev와 eval 파일을 컴파일합니다(이 둘은 `requirements.txt`의 제약을 받습니다).
평가(`evals/`)는 라벨을 붙인 세트로 모델 점수를 매기고 실행을 Phoenix에 기록합니다([docs/SPEC.md](docs/SPEC.md)
§9). 데모는 `demo/record.py`로 다시 녹화합니다(SPEC §7h).

## 결과
모든 숫자와 측정 방법, 비교 대상은 [docs/FEATURES.ko.md](docs/FEATURES.ko.md)에 있습니다.

| 무엇 | 결과 |
|---|---|
| [채점 모델](docs/FEATURES.ko.md#모델-고르기), 라벨을 붙인 답 66개로 로컬 모델 6개 비교 | gemma4:e4b: 판정 43개, 교정 52개가 맞음. 맞는 답 18개 중 잘못 지적한 것 2개. GPU에서 중앙값 1.4초 |
| [캡처 에이전트](docs/FEATURES.ko.md#캡처-하고-싶은-말에서-anki-카드까지)와 고정 워크플로 비교 | 문장에서는 같고 단어에서는 더 나음(그대로 되풀이한 것이 아니라 실제 사전 카드), 0.8~1.9초, 모델 호출 2번 |
| [경보](docs/FEATURES.ko.md#모니터링), 봇 정지 | `BotDown`이 83~88초 뒤 텔레그램에 도착, 재시작 약 60초 뒤 "resolved" |
| [데모](docs/FEATURES.ko.md#녹화한-데모)에 남긴 실행 | 자동 검사와 직접 읽기를 거쳐 38개 중 20개. 탈락한 실행은 모두 이유와 함께 보관 |
| [알려진 문제](docs/FEATURES.ko.md#알려진-문제) | 채점기가 필수 문법이 빠진 답에 관대함(그런 항목 12개 중 11개를 틀렸다고 하지 않음) |

## 문서
`docs/FEATURES.ko.md`(각 부분의 작동 방식, 결과, 알려진 문제)는 한국어로도 있습니다. 나머지는 영어입니다.
`docs/STATUS.md`(현재 상태), `docs/SPEC.md`(만든 것), `docs/DECISIONS.md`(이유), `docs/DATA.md`(콘텐츠 출처와
라이선스), `docs/PUBLIC_COPY.md`(이 저장소는 비공개 저장소를 정리한 공개 사본입니다. 무엇을 다시 썼는지, 그 밖에는
바뀐 것이 없다는 근거).

## 라이선스
코드: MIT, [LICENSE](LICENSE) 참고. 콘텐츠는 각자의 라이선스를 따르며 [docs/DATA.md](docs/DATA.md)에 출처와 함께
적혀 있습니다. 국립국어원 문법과 어휘 목록(공공누리 제1유형), 데모의 krdict 텍스트(CC BY-SA 2.0 KR).
