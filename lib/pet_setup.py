#!/usr/bin/env python3
"""Startup Ollama readiness check, progress-bar installer, and rotating tips."""

import json
import os
import shutil
import socket
import subprocess
import sys
sys.dont_write_bytecode = True
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request


DEFAULT_HOST = "http://127.0.0.1:11434"
DEFAULT_MODEL = "qwen2.5:1.5b"
DEFAULT_NAME = "핑구"
TIP_ROTATE_SECONDS = 5.0

BEGINNER_TIPS = [
    "탭(Tab) 키로 긴 파일이나 폴더 이름을 자동 완성해요!",
    "위쪽 방향키를 누르면 방금 입력한 명령어를 다시 불러와요.",
    "'gsh goal'은 목표 확인, 'gsh hint'는 단계별 힌트예요.",
    "'pwd'는 지금 내가 있는 현재 폴더 경로를 알려줘요.",
    "'ls -a'는 점(.)으로 시작하는 숨김 파일까지 모두 보여줘요.",
    "'cd ..'은 상위 폴더로, 'cd'만 치면 시작 폴더로 이동해요.",
    "헷갈릴 땐 'gsh pet'을 열어 질문하거나 /pat을 입력해 봐요!",
    "명령어 뒤에 '--help'나 'man 명령어'를 붙이면 설명서를 봐요.",
    "'Ctrl + C'는 실행 중단, 'Ctrl + L'은 화면을 깨끗이 지워요.",
    "'rm'은 휴지통 없이 바로 삭제되니 파일명을 꼭 확인해요.",
    "'*' 와일드카드로 'ls *.txt'처럼 원하는 파일만 골라 봐요.",
    "미션 3개, 6개 클리어마다 펫이 Lv.2, Lv.3으로 성장해요!",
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
            raw = fh.readline()
    except OSError:
        return DEFAULT_NAME
    cleaned = "".join(
        ch for ch in raw if not unicodedata.category(ch).startswith("C")
    ).strip()
    if not cleaned or len(cleaned) > 12:
        return DEFAULT_NAME
    return cleaned


def char_width(ch):
    if unicodedata.combining(ch):
        return 0
    cat = unicodedata.category(ch)
    if cat in ("Mn", "Me", "Cf") or cat.startswith("C"):
        return 0
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 2
    return 1


def display_width(text):
    return sum(char_width(ch) for ch in (text or ""))


def truncate_to_width(text, max_width, suffix="..."):
    if display_width(text) <= max_width:
        return text
    suffix_w = display_width(suffix)
    if max_width <= suffix_w:
        suffix = ""
        suffix_w = 0
    target = max(0, max_width - suffix_w)
    out = []
    cur = 0
    for ch in text:
        cw = char_width(ch)
        if cur + cw > target:
            break
        out.append(ch)
        cur += cw
    return "".join(out) + suffix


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


def draw_two_lines(line1, line2, use_ansi, drawn_once=False, header=None):
    if use_ansi:
        cols = shutil.get_terminal_size((80, 24)).columns
        max_w = max(40, cols - 2)
        rule = "=" * min(68, max_w)
        l1 = truncate_to_width(line1, max_w)
        l2 = truncate_to_width(line2, max_w)
        sys.stdout.write("\033[H\033[2J")
        if header:
            sys.stdout.write(truncate_to_width(header, max_w) + "\n")
            sys.stdout.write(rule + "\n\n")
        sys.stdout.write(l1 + "\n\n" + l2 + "\n")
        if header:
            sys.stdout.write("\n" + rule + "\n")
        sys.stdout.flush()
    else:
        print(line1)
        print(line2)
        sys.stdout.flush()


def pick_error_line(output):
    """Return the most informative line of installer output.

    install.sh prints multi-line errors ("ERROR: ...", then hint lines), so
    the last line alone is often just a hint; prefer the ERROR line.
    """
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    for line in reversed(lines):
        if "ERROR" in line or "error:" in line.lower():
            return line
    return lines[-1] if lines else ""


def install_ollama_binary(real_home, use_ansi):
    if not (sys.platform.startswith("linux") or sys.platform == "darwin"):
        print("[안내] 현재 OS에서는 공식 사이트(https://ollama.com)에서 Ollama를 설치해 주세요.")
        return False

    sudo_bin = None
    is_root = hasattr(os, "geteuid") and os.geteuid() == 0
    if not is_root:
        sudo_bin = shutil.which("sudo") or ("/usr/bin/sudo" if os.path.exists("/usr/bin/sudo") else None)
        if not sudo_bin:
            print("[안내] sudo 권한을 찾을 수 없어 자동 설치를 건너뜁니다.")
            return False
        print("[안내] Ollama 설치를 위해 관리자(sudo) 비밀번호 확인이 필요합니다.")
        try:
            res = subprocess.run([sudo_bin, "-v"], check=False)
            if res.returncode != 0:
                print("[안내] sudo 인증에 실패했습니다. 나중에 'gsh pet setup'으로 다시 시도할 수 있습니다.")
                return False
        except OSError:
            return False

    # The official installer needs curl to download and zstd to extract the
    # .tar.zst release archive; install whatever is missing up front.
    missing = [tool for tool in ("curl", "zstd") if not shutil.which(tool)]
    if missing:
        apt = shutil.which("apt-get")
        if apt:
            print(f"[안내] 설치에 필요한 도구({', '.join(missing)})를 먼저 설치합니다...")
            prefix = [] if is_root else [sudo_bin]
            packages = list(missing)
            if "curl" in missing:
                packages.append("ca-certificates")
            subprocess.run(prefix + ["apt-get", "update", "-qq"], check=False)
            subprocess.run(prefix + ["apt-get", "install", "-y", "-qq"] + packages, check=False)
        still_missing = [tool for tool in missing if not shutil.which(tool)]
        if still_missing:
            names = " ".join(still_missing)
            print(f"[안내] {names} 설치가 필요합니다. 'sudo apt install {names}' 후 'gsh pet setup'을 실행해 주세요.")
            return False

    env = os.environ.copy()
    env["HOME"] = real_home
    result = {"rc": -1, "err": ""}

    def _worker():
        tmp_script = None
        try:
            fd, tmp_script = tempfile.mkstemp(prefix="ollama_install_", suffix=".sh")
            os.close(fd)
            dl = subprocess.run(
                ["curl", "-fsSL", "-o", tmp_script, "https://ollama.com/install.sh"],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            if dl.returncode != 0 or not os.path.isfile(tmp_script) or os.path.getsize(tmp_script) <= 100:
                result["rc"] = dl.returncode if dl.returncode != 0 else 1
                if dl.stdout:
                    lines = dl.stdout.decode("utf-8", errors="replace").splitlines()
                    if lines:
                        result["err"] = lines[-1]
                if not result["err"]:
                    result["err"] = "설치 스크립트 다운로드 실패"
                return

            proc = subprocess.Popen(
                ["sh", tmp_script],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            out_bytes, _ = proc.communicate()
            result["rc"] = proc.returncode
            if proc.returncode != 0 and out_bytes:
                result["err"] = pick_error_line(out_bytes.decode("utf-8", errors="replace"))
        except OSError as exc:
            result["rc"] = 1
            result["err"] = str(exc)
        finally:
            if tmp_script and os.path.exists(tmp_script):
                try:
                    os.remove(tmp_script)
                except OSError:
                    pass

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()

    start_t = time.monotonic()
    frame = 0
    printed_plain = False

    try:
        if use_ansi:
            sys.stdout.write("\033[?1049h\033[?25l")
            sys.stdout.flush()
        while thread.is_alive():
            elapsed = time.monotonic() - start_t
            tip_idx = int(elapsed // TIP_ROTATE_SECONDS) % len(BEGINNER_TIPS)
            bar = render_bar(None, width=24, frame_idx=frame)
            l1 = f"[설치 중] {bar} Ollama 엔진 설치 중... ({int(elapsed)}초)"
            l2 = f"[도움말] {BEGINNER_TIPS[tip_idx]}"
            if use_ansi:
                draw_two_lines(l1, l2, True, header="AI 기능 구성 요소(Ollama 엔진) 설치 중  |  중단: Ctrl+C")
            elif not printed_plain:
                draw_two_lines(l1, l2, False)
                printed_plain = True
            frame += 1
            thread.join(timeout=0.25)
    finally:
        if use_ansi:
            sys.stdout.write("\033[?1049l\033[?25h")
            sys.stdout.flush()

    if result["rc"] != 0:
        detail = f" ({result['err']})" if result["err"] else ""
        print(f"[안내] Ollama 설치를 마치지 못했습니다{detail}. 오프라인 모드로 진행합니다.")
        return False

    print("[안내] Ollama 엔진 설치가 완료되었습니다.")
    return True


def pull_model_with_progress(host, model, use_ansi):
    state = {
        "lock": threading.Lock(),
        "layers_total": {},
        "layers_done": {},
        "status": "모델 정보를 확인하는 중...",
        "done": False,
        "error": "",
    }

    def _worker():
        parsed = urllib.parse.urlparse(host)
        hostname = parsed.hostname or "127.0.0.1"
        port = parsed.port
        if port is None:
            port = 443 if parsed.scheme == "https" else 80
        try:
            with socket.create_connection((hostname, port), timeout=3.0):
                pass
        except OSError as exc:
            with state["lock"]:
                state["error"] = f"서버 연결 실패 ({exc})"
                state["done"] = True
            return

        payload = json.dumps({"name": model, "stream": True}).encode("utf-8")
        req = urllib.request.Request(
            f"{host}/api/pull",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=180.0) as resp:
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
    max_pct = 0
    last_milestone = -1

    try:
        if use_ansi:
            sys.stdout.write("\033[?1049h\033[?25l")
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
                bar = render_bar(max_pct, width=24)
                l1 = f"[다운로드] {bar} {max_pct:3d}% ({mb_done:.1f} / {mb_total:.1f} MB, {speed:.1f} MB/s)"
            else:
                bar = render_bar(100 if (done and not err) else None, width=24, frame_idx=frame)
                short_status = status_txt[:36]
                l1 = f"[다운로드] {bar} {short_status}"

            l2 = f"[도움말] {BEGINNER_TIPS[tip_idx]}"

            if use_ansi:
                draw_two_lines(
                    l1,
                    l2,
                    True,
                    header=f"AI 학습 모델('{model}') 다운로드 중  |  중단: Ctrl+C",
                )
            else:
                milestone = (max_pct // 25) * 25 if total_bytes > 0 else (0 if last_milestone < 0 else last_milestone)
                if milestone > last_milestone or (done and not err and last_milestone < 100):
                    draw_two_lines(l1, l2, False)
                    last_milestone = 100 if (done and not err) else milestone

            if done:
                break
            frame += 1
            time.sleep(0.25)
    finally:
        if use_ansi:
            sys.stdout.write("\033[?1049l\033[?25h")
            sys.stdout.flush()

    if state["error"]:
        print(f"[안내] 모델 다운로드 중 오류가 발생했습니다: {state['error']}")
        print("[안내] 나중에 언제든 'gsh pet setup'으로 이어서 다운로드할 수 있습니다.")
        return False

    print(f"[안내] '{model}' 모델 다운로드가 완료되었습니다. 게임 안에서 'gsh pet'으로 실행할 수 있습니다.")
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
            print(f"[안내] Ollama 엔진과 '{model}' 모델이 이미 준비되어 있습니다.")
        return 0

    ollama_bin = find_ollama_bin()
    if not reachable and ollama_bin and is_local_host(host):
        reachable, has_model = wake_ollama_server(ollama_bin, host, model, real_home, timeout=4.5)
        if reachable and has_model:
            if not startup_mode:
                print(f"[안내] Ollama 서비스와 '{model}' 모델이 준비되었습니다.")
            return 0

    if not reachable and not is_local_host(host):
        if not startup_mode:
            print(f"[안내] 원격 Ollama 서버({host})에 연결할 수 없습니다. 주소를 확인해 주세요.")
        return 0

    need_binary = (not reachable) and (ollama_bin is None)
    if need_binary:
        prompt_desc = f"Ollama 엔진 및 '{model}' 모델(약 1GB)을"
    else:
        prompt_desc = f"'{model}' AI 모델(약 1GB)을"

    print()
    print(f"[안내] AI 기능을 사용하려면 {prompt_desc} 다운로드해야 합니다.")
    print("       (건너뛰어도 기본 튜토리얼과 공식 힌트 기능은 정상적으로 이용할 수 있습니다.)")
    try:
        answer = input("지금 다운로드하시겠습니까? [Y/n] ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        print("[안내] 다운로드를 건너뜁니다. 나중에 'gsh pet setup'으로 설치할 수 있습니다.")
        return 0

    if answer not in ("", "y", "yes", "네", "예"):
        if startup_mode:
            write_flag_file(skip_flag, "1\n")
        print("[안내] 다운로드를 건너뛰고 오프라인 모드로 시작합니다. (추후 설치: 'gsh pet setup')")
        return 0

    try:
        if need_binary:
            ok_bin = install_ollama_binary(real_home, use_ansi)
            if not ok_bin:
                return 0
            ollama_bin = find_ollama_bin()
            reachable, has_model = check_tags(host, model, timeout=2.0)
            if not reachable and ollama_bin:
                reachable, has_model = wake_ollama_server(ollama_bin, host, model, real_home, timeout=5.0)
            if not reachable:
                print("[안내] Ollama 서버가 아직 응답하지 않습니다. 'ollama serve' 실행 후 'gsh pet setup'을 시도해 주세요.")
                return 0
            if has_model:
                print(f"[안내] '{model}' 모델까지 이미 준비되어 있습니다.")
                return 0

        pull_model_with_progress(host, model, use_ansi)
    except KeyboardInterrupt:
        print()
        print("[안내] 다운로드를 중단했습니다. 나중에 'gsh pet setup'으로 이어서 받을 수 있습니다.")
    return 0


def configure_stdio():
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    if sys.stdin is not None and hasattr(sys.stdin, "reconfigure"):
        try:
            sys.stdin.reconfigure(errors="replace")
        except Exception:
            pass


def main(argv=None):
    configure_stdio()
    args = list(sys.argv[1:] if argv is None else argv)
    startup_mode = "--startup" in args
    return run_setup(startup_mode=startup_mode)


if __name__ == "__main__":
    raise SystemExit(main())
