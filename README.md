# TUTO 리눅스 튜토리얼

리눅스는 설치했지만 터미널이 아직 낯선 사람을 위한 **한국어 터미널 튜토리얼 게임**입니다.
웹페이지나 다른 창을 열지 않고, 지금 쓰는 터미널 안에서 미션을 하나씩 해결하며
`cd`, `ls`, `mkdir` 같은 기본 명령어부터 파이프, 프로세스, 권한, 텍스트 편집기(nano, vim)까지 직접 익힙니다.

오픈소스 프로젝트 [GameShell](https://github.com/phyver/GameShell)(GPLv3)을 기반으로,
한국어 학습 안내와 입문자용 기능을 더해 만들었습니다.


## 빠른 시작

Ubuntu(WSL 포함) 기준입니다.

```sh
# 1. 게임과 미션에 필요한 패키지 설치
sudo apt install gettext man-db procps psmisc nano tree ncal x11-apps python3

# 2. 저장소를 받아 한국어로 시작
git clone https://github.com/VC921/2026_OSB_Project_Group_6.git
cd 2026_OSB_Project_Group_6
./start.sh -L ko
```

- 게임을 시작하면 `gsh goal`로 첫 미션을 확인하고, 미션을 해결했다면 `gsh check`로 확인합니다.
- `gsh exit` 또는 `Ctrl-d`로 종료합니다. 다시 `./start.sh`를 실행하면 이어서 할지, 새로 시작할지 묻습니다.
- **언어는 새 게임을 시작할 때만 정해집니다.** 진행 중인 게임의 언어를 바꾸려면 `./start.sh -R -L ko`로 새로 시작해야 합니다(진행 상황 초기화).
- 1번 패키지를 미리 설치하지 않아도, 시작할 때 빠진 프로그램을 알려 주고 설치를 도와줍니다.


## 주요 기능

GameShell에 이번 프로젝트에서 추가하거나 바꾼 기능입니다.

| 기능 | 설명 |
|---|---|
| 한국어화 | 게임 화면, 46개 미션의 목표 설명과 힌트를 한국어로 번역 |
| 입문자용 미션 재구성 | 기초 미션 순서를 학습 흐름에 맞게 조정하고, 파일 만들기(`touch`) 미션 추가 |
| 단계별 힌트 `gsh hint` | 막혔을 때 힌트를 한 단계씩 보여 줌 (`gsh hint all`로 전체 보기) |
| 진행 현황 `gsh stat` | 진행률, 완료·건너뛴 미션 수, 플레이 시간 표시 |
| 챕터 `gsh chapter` | 46개 미션을 10개 챕터로 묶어 진행 상황을 보여 주고, 원하는 챕터로 이동 |
| AI 펫 도우미 `gsh pet` | 터미널 안에서 질문하면 펫이 현재 미션에 맞춰 힌트를 줌. 미션을 해결할수록 펫이 성장 |
| 텍스트 편집기 실습 | journal 미션을 nano와 vim 중 편한 편집기로 진행 가능 |
| 필요한 프로그램 점검 `gsh deps` | 미션에 필요한 프로그램이 없으면 설치를 도와주고, 건너뛴 미션으로 돌아오는 방법 안내 |


## 게임 명령어

| 명령어 | 설명 |
|---|---|
| `gsh goal [N]` | 현재(또는 N번) 미션의 목표 보기 |
| `gsh check` | 미션을 해결했는지 확인 |
| `gsh hint [N\|all]` | 힌트 보기 |
| `gsh chapter [N]` | 챕터 목록 보기 / N장의 첫 미션으로 이동 |
| `gsh stat` | 진행 현황과 플레이 통계 보기 |
| `gsh pet` | AI 펫 창 열기 (`gsh pet 질문`으로 바로 질문, `gsh pet help`로 사용법) |
| `gsh deps` | 미션에 필요한 프로그램 점검·설치 |
| `gsh reset` | 현재 미션 초기화 |
| `gsh goto N` | N번 미션으로 이동 |
| `gsh help` | 명령어 도움말 |
| `gsh exit` | 게임 종료 |

### 관리자 비밀번호

`gsh chapter N`, `gsh goto N`으로 **아직 도달하지 않은 미션이나 챕터로 건너뛰려면 관리자 비밀번호**가 필요합니다.
이미 지나온 미션과 챕터는 비밀번호 없이 이동할 수 있습니다.

- 기본 관리자 비밀번호: `gsh`
- 비밀번호를 입력할 때 화면에 글자가 표시되지 않는 것은 정상입니다.


## 챕터 구성

| 장 | 제목 | 미션 | 핵심 내용 |
|---|---|---|---|
| 1 | 성 탐험: 이동하기 | 1–3 | `cd`, `..`, `~` |
| 2 | 보관함 채우기: 파일 다루기 | 4–9 | `mkdir`, `touch`, `cp`, `mv`, `ls -a`, `ls -l` |
| 3 | 거미 소탕: 삭제와 와일드카드 | 10–13 | `rm`, `*`, 숨김 파일 |
| 4 | 셸 길들이기 | 14–21 | `cal`, `alias`, `nano`/`vim`, Tab, `&`, `Ctrl-C` |
| 5 | 정원 미로 (1부) | 22–24 | `ls`, `tree`, `find` |
| 6 | 물약 책과 파이프 | 25–29 | `head`, `tail`, `cat`, `\|` |
| 7 | 도깨비 잡기: 프로세스 | 30–32 | `ps`, `kill`, `pstree` |
| 8 | 멀린의 도서관: 입출력 | 33–37 | `<`, `>`, `2>` |
| 9 | 왕의 금고: 권한 | 38–40 | `chmod` |
| 10 | 마지막 여정 | 41–46 | `find`, `xargs`, `grep`, `\|`, `tr` |

챕터 제목과 범위는 [i18n/chapters/ko.txt](i18n/chapters/ko.txt)에서 바꿀 수 있습니다.


## AI 펫 도우미 (선택)

`gsh pet`은 내 컴퓨터에서 실행되는 [Ollama](https://ollama.com)와 `qwen2.5:1.5b` 모델(약 1GB)을 사용합니다.
인터넷 서버로 질문을 보내지 않습니다.

- 게임을 처음 시작할 때 Ollama와 모델을 설치할지 묻습니다. 나중에 설치하려면 게임 안에서 `gsh pet setup`을 실행합니다.
- 설치하지 않아도 펫 창, 쓰다듬기(`/pat`), 공식 힌트(`/hint`)는 그대로 쓸 수 있습니다.
- 다른 모델이나 원격 Ollama 서버를 쓰려면 환경 변수 `GSH_PET_MODEL`, `GSH_PET_HOST`를 지정합니다.


## 문제 해결

| 증상 | 해결 방법 |
|---|---|
| `-L ko`로 시작했는데 영어로 나옴 | `sudo apt install gettext` 후 `./start.sh -R -L ko`로 새로 시작. 그래도 영어라면 `sudo locale-gen ko_KR.UTF-8` 후 `LANG=ko_KR.UTF-8 ./start.sh -R -L ko` |
| "mission N is cancelled because some dependencies are not met" 후 다음 미션으로 넘어감 | 안내된 패키지를 설치(`gsh deps`)한 뒤 `gsh goto N`으로 돌아오기 |
| Ollama 설치가 실패함 | `sudo apt install zstd curl` 후 게임 안에서 `gsh pet setup` |
| 건너뛰려는데 비밀번호를 물어봄 | 관리자 비밀번호 `gsh` 입력 ([관리자 비밀번호](#관리자-비밀번호) 참고) |
| 일부 메시지가 영어로 나옴 | 미션 성공 메시지 등 일부 문구는 아직 번역되지 않았습니다 |


## 역할분담
- **성민수**: 전체적인 UI 작업, 튜토리얼 작업공간 관리(사용자가 튜토리얼 명령어를 사용하는 내부 폴더)
- **윤민성**: 기본 셸 명령어 튜토리얼 리워크(기존 학습 기능 개선)
- **정래현**: 텍스트 편집기 튜토리얼 추가(nano 또는 vim 중 택1)


## 프로젝트 개요

### 요약
tuto는 리눅스 설치를 마쳤으나 터미널 사용에 익숙하지 않은 사용자를 위한 한국어 터미널 튜토리얼이다. 오픈소스 터미널 학습 게임 GameShell을 기반으로, 웹사이트나 별도의 앱 없이 지금 쓰는 터미널에서 `./start.sh -L ko`로 바로 시작할 수 있다.
사용자는 46개의 미션을 차례로 해결하며 `cd`, `ls`, `mkdir` 같은 기본 명령어부터 파이프, 리다이렉션, 프로세스, 권한, 텍스트 편집기(nano, vim)까지 직접 실습한다. 미션은 10개 챕터로 묶여 있어 `gsh chapter`로 진행 상황을 확인하고 원하는 챕터로 이동할 수 있다.
막히면 `gsh hint`로 단계별 힌트를 보거나, `gsh pet`으로 내 컴퓨터에서 실행되는 AI 펫에게 질문할 수 있다. 게임을 시작할 때 미션에 필요한 프로그램이 설치되어 있는지 점검하고 설치를 도와준다.
이를 통해 입문자가 별도의 학습 자료를 찾아보지 않고도 터미널 안에서 명령어를 직접 익히고 실습 결과를 확인할 수 있다.

### 서론
기존 문서형 가이드를 이용할 때 입문자는 자신에게 필요한 기능과 명령어를 하나씩 찾아보고, 해당 설명을 실제 작업에 어떻게 적용할지 판단해야 한다. 아직 명령어 이름이나 도구의 사용 방식에 익숙하지 않은 사용자에게는 무엇을 찾아야 하는지 결정하는 것부터 부담이 될 수 있다. 익숙해지기 전까지 가이드를 반복해서 찾아 열고 터미널로 돌아오는 과정은 학습과 실습의 흐름을 끊고 접근을 번거롭게 만든다.

본 프로젝트의 대상은 리눅스 설치를 마쳤지만 터미널 사용 경험이 부족한 입문자다. 이들에게 필요한 것은 개별 기능의 설명뿐 아니라, 무엇부터 익히고 어떻게 연습할지 안내하는 학습 흐름이다. 필요한 내용을 직접 검색하고 별도의 문서나 창을 오가야 하는 부담을 줄이며, 필요한 기능을 현재 작업 중인 터미널에서 쉽게 숙달할 수 있도록 하는 것을 목표로 하였다.

처음에는 Python으로 별도의 튜토리얼 프로그램(`tuto list`, `tuto 1` 형태)을 새로 만드는 방안을 검토했다. 그러나 터미널 기반 미션 진행과 실습 결과 확인 구조를 이미 갖춘 오픈소스 GameShell(GPLv3)이 목표와 잘 맞았고, 라이선스상 수정과 재배포도 가능했다. 그래서 GameShell을 기반으로 하고, 한국어 학습 안내와 입문자를 위한 기능을 더하는 방향으로 개발했다.

### 본론
**기반 구조 (GameShell)**
GameShell은 사용자의 셸(bash 또는 zsh) 안에서 동작한다. `start.sh`가 게임 전용 작업 공간(`World/`)과 설정을 준비한 뒤 대화형 셸을 열고, 사용자는 이 셸에서 실제 명령어를 입력해 미션을 해결한다. 각 미션은 `missions/` 아래의 디렉터리 하나로, 목표 설명(`goal/`), 힌트(`hint/`), 초기 상태를 만드는 `init.sh`, 결과를 검사하는 `check.sh`, 자동 테스트(`test.sh`)로 이루어진다. 미션 순서는 `default.idx`로 정하며, 진행 기록은 `.config/missions.log`에 저장된다. 게임 명령은 `gsh goal`, `gsh check`처럼 `gsh` 하위 명령으로 제공된다. 번역은 gettext(`.po` 파일)로 처리한다.

**추가·변경한 기능**
- **한국어화**: 게임 화면 문구와 46개 미션의 목표 설명·힌트를 한국어로 번역했다.
- **입문자용 학습 흐름**: 기초 미션의 순서를 학습 흐름에 맞게 조정하고 디렉터리 이름을 순서대로 정리했으며, 파일 만들기(`touch`) 미션을 새로 추가했다.
- **단계별 힌트 (`gsh hint`)**: 미션마다 힌트를 여러 단계로 나누어 한 단계씩 보여 준다. 확인에 실패해도 힌트 진행 상황은 유지된다.
- **진행 현황 (`gsh stat`)**: 진행률, 완료·건너뛴 미션 수, 플레이 시간을 보여 준다.
- **챕터 (`gsh chapter`)**: 46개 미션을 10개 챕터로 묶어 챕터별 상태(완료·진행 중·이동 가능·잠김)와 진행도를 보여 주고, `gsh chapter N`으로 해당 챕터의 첫 미션으로 이동한다. 아직 도달하지 않은 챕터는 관리자 비밀번호가 필요하다.
- **AI 펫 도우미 (`gsh pet`)**: Python 표준 라이브러리로 만든 터미널 펫 창에서 질문하면, 로컬 Ollama(`qwen2.5:1.5b`)가 현재 미션의 공식 힌트와 최근 입력한 명령어를 참고해 답한다. 실패 횟수에 따라 답의 구체성을 조절하고, Ollama가 없거나 응답하지 않으면 공식 힌트로 대신한다. 미션 성공과 대화에 따라 펫의 성장 단계(Lv.1~3)와 유대감이 오른다.
- **텍스트 편집기 실습**: journal 미션을 nano와 vim 중 편한 편집기로 진행할 수 있다. vim을 처음 쓰는 사용자를 위해 입력 모드, 저장, 종료 방법을 힌트에 담았다.
- **설치 안내 (`gsh deps`, 시작 시 점검)**: 게임을 시작할 때 미션에 필요한 프로그램(`cal`, `xeyes`, `ps`, `pstree`, `man`, `nano`)이 있는지 확인하고, 동의하면 `apt-get`으로 설치한다. 그래도 미션이 건너뛰어지면 설치 명령과 `gsh goto N`으로 돌아오는 방법을 안내한다. AI 펫에 필요한 Ollama와 모델도 시작할 때 설치 여부를 묻는다.

**검증**
각 미션의 `test.sh`와 자동 풀이(`auto.sh`)로 1번부터 마지막 미션까지 영어·한국어 모드에서 전체 진행을 확인했고, 챕터 이동, 비밀번호 잠금, vim 실습, 설치 안내는 한국어 모드에서 실제로 플레이하며 확인했다.

**향후 과제**
일부 메시지(미션 성공 메시지, 일부 미션의 채점 안내 등)는 아직 번역되지 않았다. git, tmux 등 다른 도구의 학습 과정은 이후 확장 대상으로 둔다.


## 원본 GameShell README

아래는 GameShell의 기존 README입니다.

GameShell: a "game" to teach the Unix shell
===========================================

![Illustration inspired by the game](Images/illustration-small.png)

Teaching first-year university students or high schoolers to use a Unix shell
is not always the easiest or most entertaining of tasks. GameShell was devised
as a tool to help students at the
[Université Savoie Mont Blanc](https://univ-smb.fr) to engage with a *real*
shell, in a way that encourages learning while also having fun. 

The original idea, due to Rodolphe Lepigre, was to run a standard bash session
with an appropriate configuration file that defined "missions" which would be
"checked" in order to progress through the game.

Here is the result...

![GameShell's first mission](Images/gameshell_first_mission_small.gif)


GameShell is available in English, French and Italian.


Feel free to send us your remarks, questions or suggestions by opening
[issues](https://github.com/phyver/GameShell/issues) or submitting
[pull requests](https://github.com/phyver/GameShell/pulls).
We are particularly interested in any new missions you might create!


Getting started
---------------

GameShell should work on any standard Linux system, and also on macOS and BSD
(but we have run fewer tests on the latter systems). On Debian or Ubuntu, the
only dependencies (besides `bash`) are the `gettext-base` and `awk` packages
(the latter is generally installed by default). Some missions have additional
dependencies: these missions will be skipped if the dependencies are not met.
On Debian or Ubuntu, run the following command to install all game and mission
dependencies.
```sh
$ sudo apt install gettext man-db procps psmisc nano tree ncal x11-apps wget
```
Check the [user manual](doc/user_manual.md) to see how to install the game
dependencies on other systems (macOS, BSD, ...).

Assuming all the dependencies are installed, you can try the latest version of
the game by running the following two commands in a terminal.
```sh
$ wget https://github.com/phyver/GameShell/releases/download/latest/gameshell.sh
$ bash gameshell.sh
```
The first command will download the latest version of the game in the form of
a self-extracting archive, and the second command will initialise and run the
game from the downloaded archive. Instructions on how to play are provided in
the game directly.

Note that when you quit the game (with `control-d` or the command `gsh exit`)
your progression will be saved in a new archive (called `gameshell-save.sh`).
Run this archive to resume the game where you left it.


If you prefer not running foreign shell scripts on your computer, you can
generate a Docker image with the following:
```sh
$ mkdir GameShell; cd GameShell
$ wget --quiet https://github.com/phyver/GameShell/releases/download/latest/Dockerfile
$ docker build -t gsh .
$ docker run -it gsh
```
The game will NOT be saved when you exit, and additional flags are required if
you want to run X programs from inside GameShell. Refer to [this
section](./doc/deps.md#running-GameShell-from-a-docker-container) of the user
manual.

Github Codespaces (or VSCode)
-----------------------------

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/phyver/GameShell)

This repository is configured to work with the Visual Studio Code
[Dev Container](https://containers.dev/) extension, which enables GameShell to
be run from a [Github Codespace](https://github.com/features/codespaces).

Once the Codespace is launched (via the above badge), you can run GameShell in
the terminal with the following command.
```sh
bash start.sh
```
An alternative language can be selected using the `-L` option. For example,
the following command will start the game in Italian.
```sh
bash start.sh -L it
```

To get the same experience on your local machine without the limitations/cost
of Codespaces see the [Dev Container docs](https://containers.dev/supporting#tools).

Documentation
-------------

To find out more about GameShell, refer to the following documents:
- The [user manual](doc/user_manual.md) provides information on how to run the
  game on all supported platforms (Linux, macOS, BSD), explains how to run the
  game from the sources, tells you how to generate custom game archives (which
  is useful if you want to use GameShell for teaching a class), and more.
- The [developer manual](doc/dev_manual.md) provides information on how to
  create new missions, how to translate missions, and how to participate
  in the development of the game.


Who is developing GameShell?
----------------------------

### Developers

The game is currently being developed by:
* [Pierre Hyvernat](http://www.lama.univ-smb.fr/~hyvernat) (main developer,
  [pierre.hyvernat@univ-smb.fr](mailto:pierre.hyvernat@univ-smb.fr)),
* [Rodolphe Lepigre](https://lepigre.fr).

### Mission contributors

* Pierre Hyvernat
* Rodolphe Lepigre
* Christophe Raffalli
* Xavier Provencal
* Clovis Eberhart
* Sébastien Tavenas
* Tiemen Duvillard

### Translation

#### Italian Version

* Daniele Scasciafratte (@mte90)
* Paolo Mauri (@maupao)
* Marco Ciampa (@ciampix)
* Antonio Vivace (@avivace)
* Lorenzo Millucci (@lmillucci)
* Sirio Negri (@ziriuz84)
* Domenico Mammola (@domenicomammola)
* Leonardo Canello (@anulo2)
* @michirod
* @serhack
* WhiteShield (@wshield05)
* @gioisco

### Special thanks

* All the students who found *many* bugs in the early versions.
* Joan Stark (a.k.a, jgs), who designed hundreds of ASCII-art pieces in the
  late 90s. Most of the ASCII-art encountered in GameShell are due to her.


Licence
-------

GameShell is released under the [GPLv3](https://www.gnu.org/licenses/gpl-3.0.en.html).

Please link to this repository if you use GameShell.

GameShell is open source and free to use. One way you can acknowledge the work
it required is by sending an actual postcard to

```
  Pierre Hyvernat
  Laboratoire de Mathématiques, CNRS UMR 5127
  Université de Savoie
  73376 Le Bourget du Lac
  FRANCE
```

