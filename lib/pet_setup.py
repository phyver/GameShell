#!/usr/bin/env python3
"""Startup Ollama readiness check, progress-bar installer, and rotating tips."""

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request


DEFAULT_HOST = "http://127.0.0.1:11434"
DEFAULT_MODEL = "qwen2.5:1.5b"
DEFAULT_NAME = "핑구"
TIP_ROTATE_SECONDS = 5.0

BEGINNER_TIPS = [
    "탭(Tab) 키를 누르면 긴 파일이나 폴더 이름을 자동으로 완성해 줘요!",
    "위쪽 화살표(↑) 키를 누르면 방금 입력했던 명령어를 다시 불러올 수 있어요.",
    "언제든 'gsh goal'로 현재 미션 목표를, 'gsh hint'로 단계별 힌트를 볼 수 있어요.",
    "'pwd'는 내가 지금 어느 폴더에 있는지 현재 경로를 알려주는 명령어예요.",
    "'ls -a'를 입력하면 점(.)으로 시작하는 숨겨진 파일까지 모두 볼 수 있어요.",
    "'cd ..'은 한 단계 위(부모) 폴더로 이동하고, 'cd'만 치면 시작 위치로 돌아가요.",
    "미션 중 헷갈릴 땐 'gsh pet'을 열어서 편하게 물어보거나 /pat으로 쓰다듬어 주세요!",
    "리눅스 명령어 뒤에 '--help'나 'man 명령어'를 붙이면 공식 설명서를 볼 수 있어요.",
    "'Ctrl + C'는 현재 실행 중인 작업을 멈추고, 'Ctrl + L'은 화면을 깨끗이 지워요.",
    "'rm'으로 삭제한 파일은 휴지통 없이 바로 지워지니 실행 전에 파일 이름을 꼭 확인해요.",
    "와일드카드 '*'는 '모든 글자'를 뜻해서 'ls *.txt'처럼 비슷한 파일만 골라 볼 수 있어요.",
    "미션을 3개, 6개 완료할 때마다 펫이 Lv.2 아기 펭귄, Lv.3 마스터 펭귄으로 성장해요!",
]


def get_gsh_root():
    env_root = os.environ.get("GSH_ROOT")
    if env_root:
        return env_root
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def get_var_dir():
    return (
        os.environ.get("GSH_VAR")
        or os.environ.get("GSH_CONFIG")
        or os.path.join(get_gsh_root(), ".config")
    )


def get_real_home():
    return (
        os.environ.get("REAL_HOME")
        or os.environ.get("HOME")
        or os.path.expanduser("~")
    )


def read_pet_name(var_dir):
    path = os.path.join(var_dir, "pet_name")
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            name = fh.readline().strip()
            return name or DEFAULT_NAME
    except OSError:
        return DEFAULT_NAME


def write_flag_file(path, content="1\n"):
    parent = os.path.dirname(path)
    if parent:
        try:
            os.makedirs(parent, exist_ok=True)
        except OSError:
            pass
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
    except OSError:
        pass


def get_host_and_model():
    host = (os.environ.get("GSH_PET_HOST") or DEFAULT_HOST).strip().rstrip("/")
    model = (os.environ.get("GSH_PET_MODEL") or DEFAULT_MODEL).strip() or DEFAULT_MODEL
    return host, model


def is_local_host(host):
    parsed = urllib.parse.urlparse(host)
    return (parsed.hostname or "").lower() in ("127.0.0.1", "localhost", "::1")


def check_tags(host, model, timeout=1.5):
    url = f"{host}/api/tags"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return False, False
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except (OSError, urllib.error.URLError, ValueError):
        return False, False

    candidates = {model}
    if ":" not in model:
        candidates.add(f"{model}:latest")

    for item in data.get("models") or []:
        name = (item.get("name") or item.get("model") or "").strip()
        if name in candidates:
            return True, True
    return True, False


def find_ollama_bin():
    found = shutil.which("ollama")
    if found and os.access(found, os.X_OK):
        return found
    for candidate in ("/usr/local/bin/ollama", "/usr/bin/ollama"):
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def wake_ollama_server(ollama_bin, host, model, real_home, timeout=4.5):
    env = os.environ.copy()
    env["HOME"] = real_home
    try:
        subprocess.Popen(
            [ollama_bin, "serve"],
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError:
        return False, False

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        reachable, has_model = check_tags(host, model, timeout=0.8)
        if reachable:
            return True, has_model
        time.sleep(0.3)
    return False, False


def should_use_ansi():
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("GSH_COLOR", "OK") == "":
        return False
    if os.environ.get("TERM") == "dumb":
        return False
    return sys.stdin.isatty() and sys.stdout.isatty()


def render_bar(pct, width=20, frame_idx=0):
    if pct is None:
        pos = frame_idx % width
        chars = ["-" for _ in range(width)]
        for offset in range(3):
            chars[(pos + offset) % width] = "="
        return "[" + "".join(chars) + "]"
    pct = max(0, min(100, int(pct)))
    filled = int(round((pct / 100.0) * width))
    return "[" + ("#" * filled) + ("-" * (width - filled)) + "]"


def draw_two_lines(line1, line2, use_ansi, drawn_once):
    if use_ansi:
        if drawn_once:
            sys.stdout.write("\033[1A\r\033[K")
        else:
            sys.stdout.write("\r\033[K")
        sys.stdout.write(line1 + "\n\033[K" + line2)
        sys.stdout.flush()
    else:
        print(line1)
        print(line2)
        sys.stdout.flush()


def install_ollama_binary(pet_name, real_home, use_ansi):
    if not (sys.platform.startswith("linux") or sys.platform == "darwin"):
        print(f"[{pet_name}] 이 OS에서는 공식 사이트(https://ollama.com)에서 Ollama를 설치해 주세요.")
        return False

    sudo_bin = None
    is_root = hasattr(os, "geteuid") and os.geteuid() == 0
    if not is_root:
        sudo_bin = shutil.which("sudo") or ("/usr/bin/sudo" if os.path.exists("/usr/bin/sudo") else None)
        if not sudo_bin:
            print(f"[{pet_name}] sudo 권한을 찾을 수 없어 자동 설치를 건너뛸게요.")
            return False
        print(f"[{pet_name}] Ollama 설치를 위해 관리자(sudo) 비밀번호가 필요할 수 있어요.")
        try:
            res = subprocess.run([sudo_bin, "-v"], check=False)
            if res.returncode != 0:
                print(f"[{pet_name}] sudo 인증에 실패했어요. 나중에 'gsh pet setup'으로 다시 시도해 주세요.")
                return False
        except OSError:
            return False

    if not shutil.which("curl"):
        apt = shutil.which("apt-get")
        if apt:
            print(f"[{pet_name}] curl이 없어 먼저 설치하고 있어요...")
            prefix = [] if is_root else [sudo_bin]
            subprocess.run(prefix + ["apt-get", "update", "-qq"], check=False)
            subprocess.run(prefix + ["apt-get", "install", "-y", "-qq", "curl", "ca-certificates"], check=False)
        if not shutil.which("curl"):
            print(f"[{pet_name}] curl 설치가 필요해요. 'sudo apt install curl' 후 'gsh pet setup'을 실행해 주세요.")
            return False

    env = os.environ.copy()
    env["HOME"] = real_home
    result = {"rc": -1, "err": ""}

    def _worker():
        try:
            proc = subprocess.Popen(
                ["sh", "-c", "curl -fsSL https://ollama.com/install.sh | sh"],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            out_bytes, _ = proc.communicate()
            result["rc"] = proc.returncode
            if proc.returncode != 0 and out_bytes:
                result["err"] = out_bytes.decode("utf-8", errors="replace").splitlines()[-1]
        except OSError as exc:
            result["rc"] = 1
            result["err"] = str(exc)

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()

    start_t = time.monotonic()
    frame = 0
    drawn = False
    last_plain_t = -10.0

    try:
        if use_ansi:
            sys.stdout.write("\033[?25l")
            sys.stdout.flush()
        while thread.is_alive():
            elapsed = time.monotonic() - start_t
            tip_idx = int(elapsed // TIP_ROTATE_SECONDS) % len(BEGINNER_TIPS)
            bar = render_bar(None, width=20, frame_idx=frame)
            l1 = f"[{pet_name} 준비 중] {bar} Ollama 엔진 설치 중... ({int(elapsed)}초)"
            l2 = f"[기다리는 동안 팁] {BEGINNER_TIPS[tip_idx]}"
            if use_ansi:
                draw_two_lines(l1, l2, True, drawn)
                drawn = True
            elif elapsed - last_plain_t >= TIP_ROTATE_SECONDS:
                draw_two_lines(l1, l2, False, False)
                last_plain_t = elapsed
            frame += 1
            thread.join(timeout=0.25)
    finally:
        if use_ansi:
            if drawn:
                sys.stdout.write("\n")
            sys.stdout.write("\033[?25h")
            sys.stdout.flush()

    if result["rc"] != 0:
        detail = f" ({result['err']})" if result["err"] else ""
        print(f"[{pet_name}] Ollama 설치를 마치지 못했어요{detail}. 오프라인 모드로 진행할게요!")
        return False

    print(f"[{pet_name}] Ollama 엔진 설치가 완료됐어요!")
    return True


def pull_model_with_progress(pet_name, host, model, use_ansi):
    state = {
        "lock": threading.Lock(),
        "layers_total": {},
        "layers_done": {},
        "status": "모델 정보를 확인하는 중...",
        "done": False,
        "error": "",
    }

    def _worker():
        payload = json.dumps({"name": model, "stream": True}).encode("utf-8")
        req = urllib.request.Request(
            f"{host}/api/pull",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30.0) as resp:
                for raw_line in resp:
                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except ValueError:
                        continue
                    with state["lock"]:
                        if obj.get("error"):
                            state["error"] = str(obj["error"])
                            state["done"] = True
                            return
                        status = str(obj.get("status") or "")
                        if status:
                            state["status"] = status
                        digest = str(obj.get("digest") or "")
                        total = obj.get("total")
                        completed = obj.get("completed")
                        if digest and isinstance(total, int) and total > 0:
                            state["layers_total"][digest] = total
                            if isinstance(completed, int) and completed >= 0:
                                prev = state["layers_done"].get(digest, 0)
                                state["layers_done"][digest] = min(total, max(prev, completed))
                        if status == "success":
                            state["done"] = True
                            return
            with state["lock"]:
                state["done"] = True
        except (OSError, urllib.error.URLError, ValueError) as exc:
            with state["lock"]:
                state["error"] = str(exc)
                state["done"] = True

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()

    start_t = time.monotonic()
    frame = 0
    drawn = False
    max_pct = 0
    last_milestone = -1
    last_tip_idx = -1

    try:
        if use_ansi:
            sys.stdout.write("\033[?25l")
            sys.stdout.flush()

        while True:
            with state["lock"]:
                done = state["done"]
                err = state["error"]
                total_bytes = sum(state["layers_total"].values())
                done_bytes = sum(state["layers_done"].values())
                status_txt = state["status"]

            elapsed = max(0.1, time.monotonic() - start_t)
            tip_idx = int(elapsed // TIP_ROTATE_SECONDS) % len(BEGINNER_TIPS)

            if total_bytes > 0:
                pct = int((done_bytes * 100) / total_bytes)
                max_pct = max(max_pct, min(100, pct))
                if done and not err:
                    max_pct = 100
                mb_done = done_bytes / (1024.0 * 1024.0)
                mb_total = total_bytes / (1024.0 * 1024.0)
                speed = mb_done / elapsed
                bar = render_bar(max_pct, width=20)
                l1 = f"[{pet_name} 준비 중] {bar} {max_pct:3d}% ({mb_done:.1f} / {mb_total:.1f} MB, {speed:.1f} MB/s)"
            else:
                bar = render_bar(100 if (done and not err) else None, width=20, frame_idx=frame)
                short_status = status_txt[:36]
                l1 = f"[{pet_name} 준비 중] {bar} {short_status}"

            l2 = f"[기다리는 동안 팁] {BEGINNER_TIPS[tip_idx]}"

            if use_ansi:
                draw_two_lines(l1, l2, True, drawn)
                drawn = True
            else:
                milestone = (max_pct // 25) * 25 if total_bytes > 0 else (0 if last_milestone < 0 else last_milestone)
                if milestone > last_milestone or tip_idx != last_tip_idx or (done and not err and last_milestone < 100):
                    draw_two_lines(l1, l2, False, False)
                    last_milestone = 100 if (done and not err) else milestone
                    last_tip_idx = tip_idx

            if done:
                break
            frame += 1
            time.sleep(0.25)
    finally:
        if use_ansi:
            if drawn:
                sys.stdout.write("\n")
            sys.stdout.write("\033[?25h")
            sys.stdout.flush()

    if state["error"]:
        print(f"[{pet_name}] 모델 다운로드 중 문제가 생겼어요: {state['error']}")
        print(f"[{pet_name}] 나중에 언제든 'gsh pet setup'으로 이어서 받을 수 있어요!")
        return False

    print(f"[{pet_name}] '{model}' 준비가 끝났어요! 게임 안에서 'gsh pet'으로 불러 주세요!")
    return True


def run_setup(startup_mode=False):
    var_dir = get_var_dir()
    real_home = get_real_home()
    host, model = get_host_and_model()
    pet_name = read_pet_name(var_dir)
    skip_flag = os.path.join(var_dir, "pet_skip_setup")
    use_ansi = should_use_ansi()

    if startup_mode and os.path.exists(skip_flag):
        return 0

    if not startup_mode and os.path.exists(skip_flag):
        try:
            os.remove(skip_flag)
        except OSError:
            pass

    reachable, has_model = check_tags(host, model, timeout=1.5)
    if reachable and has_model:
        if not startup_mode:
            print(f"[{pet_name}] AI 두뇌(Ollama)와 '{model}' 모델이 이미 준비되어 있어요!")
        return 0

    ollama_bin = find_ollama_bin()
    if not reachable and ollama_bin and is_local_host(host):
        reachable, has_model = wake_ollama_server(ollama_bin, host, model, real_home, timeout=4.5)
        if reachable and has_model:
            print(f"[{pet_name}] 잠자고 있던 AI 두뇌(Ollama)를 깨웠어요!")
            return 0

    if not reachable and not is_local_host(host):
        if not startup_mode:
            print(f"[{pet_name}] 원격 Ollama 서버({host})에 연결할 수 없어요. 주소를 확인해 주세요.")
        return 0

    need_binary = (not reachable) and (ollama_bin is None)
    if need_binary:
        prompt_desc = f"Ollama 엔진과 '{model}' 모델(약 1GB)"
    else:
        prompt_desc = f"'{model}' AI 모델(약 1GB)"

    print()
    print(f"[{pet_name}] 안녕하세요! AI 펫 대화 기능을 쓰려면 {prompt_desc}이 필요해요.")
    print(f"[{pet_name}] (건너뛰어도 기본 미션, 힌트, /pat, /name 기능은 모두 정상 동작해요!)")
    try:
        answer = input(f"지금 바로 다운로드하고 준비할까요? [Y/n] ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        print(f"[{pet_name}] 나중에 언제든 'gsh pet setup'으로 설치할 수 있어요!")
        return 0

    if answer not in ("", "y", "yes", "네", "예"):
        if startup_mode:
            write_flag_file(skip_flag, "1\n")
        print(f"[{pet_name}] 알겠어요! 오프라인 모드로 시작할게요. 원하실 때 'gsh pet setup'을 입력해 주세요!")
        return 0

    try:
        if need_binary:
            ok_bin = install_ollama_binary(pet_name, real_home, use_ansi)
            if not ok_bin:
                return 0
            ollama_bin = find_ollama_bin()
            reachable, has_model = check_tags(host, model, timeout=2.0)
            if not reachable and ollama_bin:
                reachable, has_model = wake_ollama_server(ollama_bin, host, model, real_home, timeout=5.0)
            if not reachable:
                print(f"[{pet_name}] Ollama 서버가 아직 응답하지 않아요. 터미널에서 'ollama serve' 후 'gsh pet setup'을 실행해 주세요.")
                return 0
            if has_model:
                print(f"[{pet_name}] '{model}' 모델까지 이미 준비되어 있어요!")
                return 0

        pull_model_with_progress(pet_name, host, model, use_ansi)
    except KeyboardInterrupt:
        print()
        print(f"[{pet_name}] 다운로드를 잠시 멈췄어요. 나중에 'gsh pet setup'으로 이어서 받을 수 있어요!")
    return 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    startup_mode = "--startup" in args
    return run_setup(startup_mode=startup_mode)


if __name__ == "__main__":
    raise SystemExit(main())
