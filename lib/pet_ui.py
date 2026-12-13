#!/usr/bin/env python3
"""Interactive terminal pet lounge and Ollama client for GameShell."""

import json
import os
import re
import socket
import sys
sys.dont_write_bytecode = True
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request


BOX_WIDTH = 72
INNER_WIDTH = 68
CHAT_VIEW_ROWS = 13
DEFAULT_NAME = "핑구"
DEFAULT_BOND = 10
DEFAULT_MODEL = "qwen2.5:1.5b"
DEFAULT_HOST = "http://127.0.0.1:11434"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

LEVEL_DESCS = {
    1: "Lv.1 알",
    2: "Lv.2 아기 펭귄",
    3: "Lv.3 마스터 펭귄",
}

PET_ART = {
    1: {
        "normal": [
            "     .---.   ",
            "    ( o_o )  ",
            "     `---'   ",
        ],
        "pat": [
            "     .---.   ",
            "    ( ^_^ ) ♥",
            "     `---'   ",
        ],
    },
    2: {
        "normal": [
            "     (\\_/)   ",
            "    ( •_•)   ",
            "    / >🐧    ",
        ],
        "pat": [
            "     (\\_/)   ",
            "    ( ^_•) ♥ ",
            "    / >🐧    ",
        ],
    },
    3: {
        "normal": [
            "     _===_   ",
            "    ( •_•)*  ",
            "    / >🐧    ",
        ],
        "pat": [
            "     _===_   ",
            "    ( ^_^)* ♥",
            "    / >🐧    ",
        ],
    },
}

PET_THINK_ART = {
    1: [
        [
            "     .---.   ",
            "    ( o_o ) .",
            "     `---'   ",
        ],
        [
            "    .---.    ",
            "   ( o_o ) ..",
            "    `---'    ",
        ],
        [
            "     .---.   ",
            "    ( -_- )..",
            "     `---'   ",
        ],
        [
            "      .---.  ",
            "     ( o_o ).",
            "      `---'  ",
        ],
    ],
    2: [
        [
            "     (\\_/)   ",
            "    ( •_•) . ",
            "    / >🐧    ",
        ],
        [
            "     (\\_/)   ",
            "    ( •_•) o ",
            "    \\ >🐧    ",
        ],
        [
            "     (\\_/)   ",
            "    ( -_-) ..",
            "    / >🐧    ",
        ],
        [
            "     (\\_/)   ",
            "    ( •_•) O ",
            "    \\ >🐧    ",
        ],
    ],
    3: [
        [
            "     _===_   ",
            "    ( •_•)* .",
            "    / >🐧    ",
        ],
        [
            "     _===_   ",
            "    ( •_•)+ o",
            "    \\ >🐧    ",
        ],
        [
            "     _===_   ",
            "    ( -_-)*..",
            "    / >🐧    ",
        ],
        [
            "     _===_   ",
            "    ( ^_•)+ O",
            "    \\ >🐧    ",
        ],
    ],
}

CLI_THINK_FACES = {
    1: ["( o_o ). ", "( o_o )..", "( -_- )..", "( o_o ). "],
    2: ["( •_•) . ", "( •_•) o ", "( -_-) ..", "( •_•) O "],
    3: ["( •_•)* .", "( •_•)+ o", "( -_-)*..", "( ^_•)+ O"],
}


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


def get_tmp_dir():
    return os.environ.get("GSH_TMP") or os.path.join(get_gsh_root(), ".tmp")


def get_mission_nb():
    raw = (os.environ.get("MISSION_NB") or "1").strip()
    return raw or "1"


def format_mission_tag(mission_nb):
    try:
        return f"#{int(mission_nb):02d}"
    except ValueError:
        return f"#{mission_nb}"


def read_text_safe(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def write_text_safe(path, content):
    parent = os.path.dirname(path)
    if parent:
        try:
            os.makedirs(parent, exist_ok=True)
        except OSError:
            pass
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        return True
    except OSError:
        return False


def parse_mission_id_count(raw):
    raw = (raw or "").strip()
    if ":" not in raw:
        return None, 0
    mid, cnt_str = raw.split(":", 1)
    try:
        cnt = int(cnt_str.strip())
    except ValueError:
        cnt = 0
    return mid.strip(), max(0, cnt)


def count_cleared_missions(var_dir):
    log_path = os.path.join(var_dir, "missions.log")
    text = read_text_safe(log_path)
    cleared = set()
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split()
        if len(parts) >= 2 and parts[1] == "CHECK_OK":
            cleared.add(parts[0])
    return len(cleared)


def calc_level(cleared_count):
    if cleared_count >= 6:
        return 3
    if cleared_count >= 3:
        return 2
    return 1


def load_pet_level(var_dir):
    cleared = count_cleared_missions(var_dir)
    level = calc_level(cleared)
    level_path = os.path.join(var_dir, "pet_level")
    if not os.path.exists(level_path) and os.path.isdir(var_dir):
        write_text_safe(level_path, f"{level}\n")
    return level


def load_pet_bond(var_dir):
    bond_path = os.path.join(var_dir, "pet_bond")
    raw = read_text_safe(bond_path).strip()
    if not raw:
        return DEFAULT_BOND
    try:
        val = int(raw)
    except ValueError:
        return DEFAULT_BOND
    return max(0, min(100, val))


def save_pet_bond(var_dir, bond):
    bond = max(0, min(100, int(bond)))
    write_text_safe(os.path.join(var_dir, "pet_bond"), f"{bond}\n")
    return bond


def add_pet_bond(var_dir, delta):
    cur = load_pet_bond(var_dir)
    return save_pet_bond(var_dir, cur + delta)


def sanitize_pet_name(raw_name):
    cleaned = "".join(
        ch for ch in (raw_name or "") if not unicodedata.category(ch).startswith("C")
    ).strip()
    if not cleaned:
        return None, "이름은 비워둘 수 없어요! 1~12자로 입력해 주세요."
    if len(cleaned) > 12:
        return None, "이름은 12자 이하로 지어주세요! (현재 %d자)" % len(cleaned)
    return cleaned, None


def load_pet_name(var_dir):
    raw = read_text_safe(os.path.join(var_dir, "pet_name"))
    cleaned, err = sanitize_pet_name(raw)
    if err or not cleaned:
        return DEFAULT_NAME
    return cleaned


def save_pet_name(var_dir, name):
    write_text_safe(os.path.join(var_dir, "pet_name"), f"{name}\n")


def load_fail_count(var_dir, mission_nb):
    fail_path = os.path.join(var_dir, "pet_fail_count")
    raw = read_text_safe(fail_path)
    mid, cnt = parse_mission_id_count(raw)
    if mid is None or mid != mission_nb:
        if os.path.isdir(var_dir):
            write_text_safe(fail_path, f"{mission_nb}:0\n")
        return 0
    return cnt


def load_pat_count(var_dir, mission_nb):
    cap_path = os.path.join(var_dir, "pet_pat_cap")
    raw = read_text_safe(cap_path)
    mid, cnt = parse_mission_id_count(raw)
    if mid is None or mid != mission_nb:
        return 0
    return cnt


def save_pat_count(var_dir, mission_nb, count):
    write_text_safe(os.path.join(var_dir, "pet_pat_cap"), f"{mission_nb}:{count}\n")


def is_quiet_mode(var_dir):
    return os.path.exists(os.path.join(var_dir, "pet_quiet"))


def set_quiet_mode(var_dir, quiet):
    quiet_path = os.path.join(var_dir, "pet_quiet")
    if quiet:
        write_text_safe(quiet_path, "")
    else:
        try:
            if os.path.exists(quiet_path):
                os.remove(quiet_path)
        except OSError:
            pass


def format_hearts(bond):
    filled = max(0, min(5, bond // 20))
    hearts = (["♥"] * filled) + (["♡"] * (5 - filled))
    return " ".join(hearts)


def char_width(ch):
    if unicodedata.combining(ch):
        return 0
    cat = unicodedata.category(ch)
    if cat in ("Mn", "Me", "Cf") or cat.startswith("C"):
        return 0
    eaw = unicodedata.east_asian_width(ch)
    if eaw in ("W", "F"):
        return 2
    return 1


def display_width(text):
    plain = ANSI_RE.sub("", text or "")
    return sum(char_width(ch) for ch in plain)


def truncate_to_width(text, max_width, suffix="..."):
    plain = ANSI_RE.sub("", text or "")
    if display_width(plain) <= max_width:
        return plain
    suffix_w = display_width(suffix)
    if max_width <= suffix_w:
        suffix = ""
        suffix_w = 0
    target = max(0, max_width - suffix_w)
    out = []
    cur = 0
    for ch in plain:
        cw = char_width(ch)
        if cur + cw > target:
            break
        out.append(ch)
        cur += cw
    return "".join(out) + suffix


def pad_to_width(text, target_width):
    w = display_width(text)
    if w > target_width:
        text = truncate_to_width(text, target_width, suffix="..")
        w = display_width(text)
    return text + (" " * max(0, target_width - w))


def wrap_to_width(text, max_width):
    if max_width <= 0:
        return [""]
    lines = []
    for raw_line in (text or "").splitlines() or [""]:
        if raw_line == "":
            lines.append("")
            continue
        buf = []
        cur = 0
        for ch in raw_line:
            cw = char_width(ch)
            if cur + cw > max_width and buf:
                lines.append("".join(buf))
                buf = [ch]
                cur = cw
            else:
                buf.append(ch)
                cur += cw
        if buf:
            lines.append("".join(buf))
    return lines or [""]


def get_pretty_pwd():
    cwd = os.getcwd()
    gsh_home = os.environ.get("GSH_HOME") or ""
    if gsh_home:
        try:
            cwd_real = os.path.realpath(cwd)
            home_real = os.path.realpath(gsh_home)
            if cwd_real == home_real:
                return "~"
            if cwd_real.startswith(home_real + os.sep):
                rel = os.path.relpath(cwd_real, home_real).replace(os.sep, "/")
                return f"~/{rel}"
        except OSError:
            pass
    base = os.path.basename(cwd)
    return base or cwd


def get_dir_entries(limit=25):
    try:
        entries = sorted(os.listdir(os.getcwd()))
    except OSError:
        return "(확인 불가)"
    if not entries:
        return "(비어 있음)"
    formatted = []
    for name in entries[:limit]:
        try:
            if os.path.isdir(name):
                formatted.append(f"{name}/")
            else:
                formatted.append(name)
        except OSError:
            formatted.append(name)
    if len(entries) > limit:
        formatted.append(f"...(외 {len(entries) - limit}개)")
    return ", ".join(formatted)


def get_locale_tag():
    for key in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        val = (os.environ.get(key) or "").strip()
        if val:
            return val
    return ""


def find_mission_text_file(mission_dir, kind):
    if not mission_dir:
        return None
    ko_path = os.path.join(mission_dir, kind, "ko.txt")
    plain_path = os.path.join(mission_dir, f"{kind}.txt")
    en_path = os.path.join(mission_dir, kind, "en.txt")
    lang_override = (os.environ.get("LANGUAGE") or "").strip()
    if lang_override and not lang_override.startswith("ko"):
        candidates = (plain_path, en_path, ko_path)
    else:
        candidates = (ko_path, plain_path, en_path)
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    return None


def get_goal_summary(mission_dir, max_chars=400):
    goal_file = find_mission_text_file(mission_dir, "goal")
    if not goal_file:
        return "(현재 미션 목표 정보를 불러오지 못했어요.)"
    text = read_text_safe(goal_file)
    compact = re.sub(r"\s+", " ", text).strip()
    if len(compact) > max_chars:
        return compact[: max_chars - 3] + "..."
    return compact or "(미션 목표가 비어 있어요.)"


def load_hint_steps(mission_dir):
    hint_file = find_mission_text_file(mission_dir, "hint")
    if not hint_file:
        return []
    text = read_text_safe(hint_file)
    if not text.strip():
        return []
    parts = re.split(r"(?m)^---[ \t]*\r?$", text)
    steps = [p.strip() for p in parts if p.strip()]
    return steps


def read_official_hint(mission_dir, mission_nb, arg="", advance=True):
    steps = load_hint_steps(mission_dir)
    if not steps:
        return "이 미션에는 공식 힌트 파일이 없어요. 'gsh goal'로 미션 목표를 다시 확인해 볼까요?"

    total = len(steps)
    tmp_dir = get_tmp_dir()
    state_file = os.path.join(tmp_dir, f"hint_step_{mission_nb}")

    arg = (arg or "").strip()
    if arg == "all":
        lines = []
        for idx, body in enumerate(steps, 1):
            lines.append(f"[공식 힌트 {idx}/{total}] {body}")
        if os.path.isdir(tmp_dir):
            write_text_safe(state_file, f"{total}\n")
        return "\n".join(lines)

    if arg:
        try:
            step = int(arg)
        except ValueError:
            return f"힌트 번호는 1부터 {total} 사이 숫자나 'all'로 입력해 주세요."
        if step < 1 or step > total:
            return f"힌트 번호는 1부터 {total} 사이여야 해요."
        if os.path.isdir(tmp_dir):
            write_text_safe(state_file, f"{step}\n")
        return f"[공식 힌트 {step}/{total}] {steps[step - 1]}"

    prev = 0
    raw_prev = read_text_safe(state_file).strip()
    if raw_prev.isdigit():
        prev = int(raw_prev)

    if advance:
        step = min(total, prev + 1) if prev >= 1 else 1
        if os.path.isdir(tmp_dir):
            write_text_safe(state_file, f"{step}\n")
    else:
        if 1 <= prev <= total:
            step = prev
        else:
            step = 1
            if os.path.isdir(tmp_dir):
                write_text_safe(state_file, "1\n")

    return f"[공식 힌트 {step}/{total}] {steps[step - 1]}"


def has_final_consonant(word):
    text = (word or "").strip()
    if not text:
        return False
    last = text[-1]
    code = ord(last)
    if 0xAC00 <= code <= 0xD7A3:
        return ((code - 0xAC00) % 28) != 0
    return False


def format_korean_copula(word):
    return f"{word}이에요" if has_final_consonant(word) else f"{word}예요"


def build_system_prompt(pet_name, level, bond, fail_count, mission_nb, mission_dir):
    level_desc = LEVEL_DESCS.get(level, LEVEL_DESCS[1])
    pet_copula = format_korean_copula(pet_name)
    pretty_pwd = get_pretty_pwd()
    dir_entries = get_dir_entries()
    recent_cmds = (os.environ.get("GSH_PET_RECENT_CMDS") or "").strip()
    if not recent_cmds:
        recent_cmds = "(없음)"
    else:
        recent_cmds = " | ".join(line.strip() for line in recent_cmds.splitlines() if line.strip())

    if bond >= 80:
        bond_tone = "척하면 척 통하는 단짝처럼 깊은 신뢰와 유쾌한 응원을 담아 말해요."
    elif bond >= 40:
        bond_tone = "편한 학습 친구처럼 활기차고 따뜻하게 대화해요."
    else:
        bond_tone = "아직 낯을 조금 가리지만 정중하고 다정하게 응원해요."

    goal_summary = get_goal_summary(mission_dir)
    hint_steps = load_hint_steps(mission_dir)
    if fail_count >= 3:
        scaffolding_rule = (
            "실패 횟수 3회 이상: 사용자가 좌절하지 않도록 [내부 참고 단서]와 [최근 명령어]를 비교해 "
            "틀린 부분을 구체적으로 짚어주고, 필요한 핵심 명령어와 사용 패턴을 명확히 알려줘요."
        )
        tutor_clue = " / ".join(re.sub(r"\s+", " ", s) for s in hint_steps)[:420] if hint_steps else "(없음)"
    else:
        scaffolding_rule = (
            "실패 횟수 0~2회: 정답 명령어 전체를 바로 알려주지 말고, [내부 참고 단서]의 개념을 바탕으로 "
            "다음에 확인할 방향만 친절하게 안내해요."
        )
        tutor_clue = " / ".join(re.sub(r"\s+", " ", s) for s in hint_steps[:2])[:280] if hint_steps else "(없음)"

    return (
        f'[역할]\n'
        f'- 대답하는 나(assistant)는 리눅스 터미널 튜토리얼(GameShell)의 AI 학습 펫 "{pet_name}"({pet_copula})입니다.\n'
        f'- 질문하는 상대방(user)은 리눅스를 배우는 학습자입니다.\n\n'
        "[현재 상태]\n"
        f"- 내 이름: {pet_name}\n"
        f"- 성장 단계: {level_desc}\n"
        f"- 사용자와의 유대감: {bond}/100 ({bond_tone})\n\n"
        "[답변 규칙 - 반드시 준수]\n"
        '1. 모든 문장을 자연스러운 한국어 해요체("~예요", "~해요", "~볼까요?", "~보세요!")로만 답하고 2~3문장으로 간결하게 말해요.\n'
        '2. "당신", "너", "~이야", "~해" 같은 번역투 대명사나 반말, 한자(중국어)는 절대 쓰지 마요.\n'
        "3. 마크다운 제목(#), 코드블록(```), 번호 목록은 쓰지 마요.\n"
        "4. [현재 경로], [파일 목록], [최근 명령어], [내부 참고 단서]에 있는 실제 표준 Linux 명령어만 언급하고 추측하지 마요.\n"
        f"5. [스캐폴딩 규칙] {scaffolding_rule}\n\n"
        "[좋은 답변 예시]\n"
        f'- 질문: "안녕? 넌 누구야?" -> 답변: "안녕하세요! 저는 리눅스 실습을 함께하는 AI 펫 {pet_copula}. 막히는 부분이 있으면 편하게 물어보세요!"\n'
        '- 질문: "지금 뭐 해야 해?" -> 답변: "먼저 현재 폴더 안에 어떤 파일이나 폴더가 있는지 ls 명령어로 확인해 볼까요? 목표에 적힌 이름을 찾으면 다음 단계가 보일 거예요!"\n\n'
        "[현재 실습 컨텍스트]\n"
        f"- 현재 미션 번호: #{mission_nb}\n"
        f"- 현재 미션 목표 요약: {goal_summary}\n"
        f"- [내부 참고 단서]: {tutor_clue}\n"
        f"- [현재 경로]: {pretty_pwd}\n"
        f"- [파일 목록]: {dir_entries}\n"
        f"- [최근 명령어]: {recent_cmds}\n"
        f"- [현재 미션 실패 횟수]: {fail_count}회"
    )


def strip_markdown_noise(text):
    cleaned = re.sub(r"```[a-zA-Z0-9_-]*\n?", "", text or "")
    cleaned = cleaned.replace("```", "")
    lines = [re.sub(r"^#{1,6}\s+", "", ln) for ln in cleaned.splitlines()]
    return "\n".join(lines).strip()


def polish_korean_reply(text, pet_name=DEFAULT_NAME):
    cleaned = strip_markdown_noise(text)
    if not cleaned:
        return ""

    # Remove leaked leading speaker prefixes such as "핑구: " or "답변: "
    prefix_pat = rf"^\s*(?:{re.escape(pet_name)}|답변|AI|Assistant|assistant)\s*[:：]\s*"
    cleaned = re.sub(prefix_pat, "", cleaned)

    # Remove stray Chinese/Hanja characters occasionally emitted by Qwen 1.5B
    cleaned = re.sub(r"[\u4e00-\u9fff]+", "", cleaned)

    # Fix role-inverted self-introduction ("당신은/너는 ... AI 펫 핑구 이야")
    pet_copula = format_korean_copula(pet_name)
    cleaned = re.sub(
        rf"(?:당신은|당신이|너는|네가)\s*(?:리눅스[^.!?\n]*?)?(?:AI\s*)?펫\s*['\"]?{re.escape(pet_name)}['\"]?\s*(?:이야|야|예요|이에요|입니다)",
        f"저는 AI 펫 {pet_copula}",
        cleaned,
    )

    # Drop stiff translationese second-person pronouns ("당신은 ", "당신의 ", etc.)
    cleaned = re.sub(r"당신(?:은|이|의|을|를)\s+", "", cleaned)
    cleaned = re.sub(r"당신에게\s+", "", cleaned)

    # Fix space between Hangul and sentence punctuation ("이야 ." -> "이야.") without touching "cd .." or "cp a ."
    cleaned = re.sub(r"([가-힣])\s+([.!?,~]+)", r"\1\2", cleaned)

    # Fix separated or batchim-mismatched copula ("핑구 이야." / "폴더 이에요." / "파일 예요.")
    def _fix_copula(match):
        ch = match.group(1)
        return format_korean_copula(ch)

    cleaned = re.sub(r"([가-힣])\s+(?:예요|이에요)(?=[.!?,~\s]|$)", _fix_copula, cleaned)
    cleaned = re.sub(r"([가-힣])\s*이야(?=[.!?~]+(?:\s|$)|$)", _fix_copula, cleaned)

    # Collapse multiple horizontal spaces while preserving line breaks
    cleaned = "\n".join(re.sub(r"[ \t]{2,}", " ", ln).strip() for ln in cleaned.splitlines() if ln.strip())
    return cleaned.strip()


def call_ollama_chat(question, chat_history, pet_name, level, bond, fail_count, mission_nb, mission_dir):
    host = (os.environ.get("GSH_PET_HOST") or DEFAULT_HOST).strip().rstrip("/")
    model = (os.environ.get("GSH_PET_MODEL") or DEFAULT_MODEL).strip() or DEFAULT_MODEL

    parsed = urllib.parse.urlparse(host)
    hostname = parsed.hostname or "127.0.0.1"
    port = parsed.port
    if port is None:
        port = 443 if parsed.scheme == "https" else 80

    hint_fallback = read_official_hint(mission_dir, mission_nb, advance=False)

    try:
        with socket.create_connection((hostname, port), timeout=2.0):
            pass
    except OSError:
        msg = (
            "지금은 AI 두뇌(Ollama)가 쉬고 있어요! 대신 공식 힌트를 보여드릴게요.\n"
            f"{hint_fallback}"
        )
        return False, msg

    sys_prompt = build_system_prompt(
        pet_name=pet_name,
        level=level,
        bond=bond,
        fail_count=fail_count,
        mission_nb=mission_nb,
        mission_dir=mission_dir,
    )
    recent_turns = chat_history[-6:] if chat_history else []
    messages = [{"role": "system", "content": sys_prompt}] + recent_turns + [
        {"role": "user", "content": question}
    ]
    payload = {
        "model": model,
        "stream": False,
        "keep_alive": "10m",
        "options": {
            "num_ctx": 2048,
            "num_predict": 180,
            "temperature": 0.4,
        },
        "messages": messages,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{host}/api/chat",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            obj = json.loads(body)
            reply = polish_korean_reply((obj.get("message") or {}).get("content", ""), pet_name=pet_name)
            if not reply:
                return False, f"답변을 제대로 받아오지 못했어요! 대신 공식 힌트를 볼까요?\n{hint_fallback}"
            return True, reply
    except urllib.error.HTTPError as err:
        if err.code == 404:
            msg = (
                f"모델({model})이 아직 설치되지 않았어요! 터미널에서 ollama pull {model}을 실행해 주세요.\n"
                f"{hint_fallback}"
            )
            return False, msg
        msg = (
            f"지금은 AI 두뇌(Ollama) 응답에 문제가 생겼어요(HTTP {err.code}). 대신 공식 힌트를 보여드릴게요.\n"
            f"{hint_fallback}"
        )
        return False, msg
    except (socket.timeout, TimeoutError):
        msg = (
            "생각이 너무 길어졌어요! 잠깐 숨 고르고 공식 힌트를 먼저 볼까요?\n"
            f"{hint_fallback}"
        )
        return False, msg
    except urllib.error.URLError as err:
        if isinstance(getattr(err, "reason", None), (socket.timeout, TimeoutError)):
            msg = (
                "생각이 너무 길어졌어요! 잠깐 숨 고르고 공식 힌트를 먼저 볼까요?\n"
                f"{hint_fallback}"
            )
            return False, msg
        msg = (
            "지금은 AI 두뇌(Ollama)가 쉬고 있어요! 대신 공식 힌트를 보여드릴게요.\n"
            f"{hint_fallback}"
        )
        return False, msg
    except (OSError, ValueError):
        msg = (
            "지금은 AI 두뇌(Ollama)와 대화하기 어려워요! 대신 공식 힌트를 보여드릴게요.\n"
            f"{hint_fallback}"
        )
        return False, msg


def handle_pat(var_dir, mission_nb, pet_name, bond):
    count = load_pat_count(var_dir, mission_nb)
    if count < 3:
        new_count = count + 1
        save_pat_count(var_dir, mission_nb, new_count)
        new_bond = save_pet_bond(var_dir, bond + 3)
        return (
            new_bond,
            True,
            f"기분이 정말 좋아졌어요! 유대감이 3 올랐어요! ({new_bond}/100, 이번 미션 쓰다듬기 {new_count}/3회)",
        )
    return (
        bond,
        True,
        f"{pet_name}가 기분 좋게 고개를 부비고 있어요! (이 미션의 쓰다듬기 보너스 3회는 모두 채웠어요)",
    )


def format_dialogue_lines(entries, pet_name, max_width, max_rows):
    rendered = []
    for role, text in entries:
        prefix = "나  : " if role == "user" else f"{pet_name}: "
        prefix_w = display_width(prefix)
        avail = max(12, max_width - prefix_w)
        wrapped = wrap_to_width(text, avail)
        indent = " " * prefix_w
        for idx, line in enumerate(wrapped):
            lead = prefix if idx == 0 else indent
            rendered.append(lead + line)
    if len(rendered) > max_rows:
        rendered = rendered[-max_rows:]
    return rendered


def color_wrap(text, code, no_color):
    if no_color or not code:
        return text
    return f"\033[{code}m{text}\033[0m"


def frame_line(inner_plain, no_color=False, inner_styled=None):
    padded = pad_to_width(inner_plain, INNER_WIDTH)
    if inner_styled is not None and not no_color:
        # inner_styled must have identical display width to padded
        content = inner_styled
    else:
        content = padded
    border = color_wrap("|", "36", no_color)
    return f"{border} {content} {border}"


def render_box(
    pet_name,
    level,
    bond,
    mission_nb,
    pretty_pwd,
    dialogue_entries,
    pat_mood=False,
    think_frame=None,
    bubble_text=None,
    no_color=False,
):
    level_desc = LEVEL_DESCS.get(level, LEVEL_DESCS[1])
    hearts = format_hearts(bond)
    mission_tag = format_mission_tag(mission_nb)

    border_rule = color_wrap("+" + ("-" * (BOX_WIDTH - 2)) + "+", "36", no_color)

    # Row 2: status header fitted to 68 cols
    header_right = f"유대감: {hearts} ({bond}/100) | 미션 {mission_tag}"
    header_left_full = f"[{level_desc}] 이름: {pet_name}"
    sep = " | "
    avail_left = INNER_WIDTH - display_width(sep) - display_width(header_right) - 1
    if avail_left < 10:
        header_right = f"{hearts} ({bond}) | {mission_tag}"
        avail_left = max(8, INNER_WIDTH - display_width(sep) - display_width(header_right) - 1)
    header_left = truncate_to_width(header_left_full, avail_left)
    header_plain = " " + header_left + sep + header_right
    row2 = frame_line(header_plain, no_color=no_color)

    # Rows 3-5: ASCII art + speech bubble
    if think_frame is not None:
        think_frames = PET_THINK_ART.get(level, PET_THINK_ART[1])
        art_lines = think_frames[think_frame % len(think_frames)]
    else:
        art_lines = PET_ART.get(level, PET_ART[1])["pat" if pat_mood else "normal"]
    art_col_width = 16
    if bubble_text is None:
        bubble_text = f"현재 {pretty_pwd} 폴더에 있어요! 무엇이 궁금한가요?"
    bubble_avail = INNER_WIDTH - art_col_width - 2
    bubble_display = f'"{truncate_to_width(bubble_text, bubble_avail)}"'

    row3 = frame_line(pad_to_width(art_lines[0], art_col_width), no_color=no_color)
    row4 = frame_line(pad_to_width(art_lines[1], art_col_width) + bubble_display, no_color=no_color)
    row5 = frame_line(pad_to_width(art_lines[2], art_col_width), no_color=no_color)

    # Row 7: dialogue header
    row7 = frame_line("[대화 기록 - 최근 2~3턴 표시]", no_color=no_color)

    # Rows 8-20: 13 fixed lines of dialogue
    chat_lines = format_dialogue_lines(dialogue_entries, pet_name, INNER_WIDTH, CHAT_VIEW_ROWS)
    chat_rows = []
    for i in range(CHAT_VIEW_ROWS):
        line_text = chat_lines[i] if i < len(chat_lines) else ""
        chat_rows.append(frame_line(line_text, no_color=no_color))

    # Row 22: command help bar
    cmd_bar = "질문 입력 | /pat 쓰다듬기 | /hint 힌트 | /name 이름 | /help | q 종료"
    row22 = frame_line(cmd_bar, no_color=no_color)

    lines = [
        border_rule,
        row2,
        row3,
        row4,
        row5,
        border_rule,
        row7,
        *chat_rows,
        border_rule,
        row22,
        border_rule,
    ]
    return "\n".join(lines)


def print_status_card(var_dir, mission_nb, no_color):
    level = load_pet_level(var_dir)
    bond = load_pet_bond(var_dir)
    pet_name = load_pet_name(var_dir)
    quiet = is_quiet_mode(var_dir)
    level_desc = LEVEL_DESCS.get(level, LEVEL_DESCS[1])
    hearts = format_hearts(bond)
    mission_tag = format_mission_tag(mission_nb)
    art = PET_ART.get(level, PET_ART[1])["normal"]
    quiet_str = "조용 모드(quiet)" if quiet else "대화 모드(talk)"

    print(color_wrap(f"[{level_desc}] 이름: {pet_name} | 유대감: {hearts} ({bond}/100) | 미션 {mission_tag}", "36", no_color))
    for ln in art:
        print(ln)
    print(f"현재 경로: {get_pretty_pwd()} | 리액션 상태: {quiet_str}")


def print_pet_help(pet_name, no_color):
    title = color_wrap(f"[{pet_name} 명령어 모음]", "36", no_color)
    print(title)
    print("========================================")
    print("1) 터미널 명령어 (창 밖에서 실행)")
    print("  gsh pet                  전용 대화형 펫 창 열기")
    print("  gsh pet <질문...>        창을 열지 않고 바로 질문하기 (유대감 +5)")
    print("  gsh pet status           펫 성장도·이름·유대감 상태 확인")
    print("  gsh pet quiet / talk     미션 검사 후 한 줄 응원 끄기 / 켜기")
    print("  gsh pet setup            Ollama 엔진·AI 모델 설치/확인 마법사")
    print("  gsh pet help             펫 명령어 모음 보기")
    print()
    print("2) 전용 펫 창 내부 명령어 (오프라인에서도 100% 동작)")
    print("  <질문 입력>              현재 경로·최근 명령어 기반 AI 대화 (유대감 +5)")
    print("  /pat                     펫 쓰다듬기 (미션당 최대 3회 유대감 +3)")
    print("  /hint [번호|all]         현재 미션 공식 힌트 보기")
    print("  /name <새이름>           펫 이름 변경 (1~12자)")
    print("  /clear                   대화 기록 초기화")
    print("  /help                    창 내부 명령어 모음 보기")
    print("  q 또는 exit (Ctrl+D/C)   전용 창 닫고 원래 실습 화면 복원")
    print()
    print("3) 성장도 × 유대감 규칙")
    print("  성장도: 미션 클리어 수로 진화 (0~2: Lv.1 알 / 3~5: Lv.2 아기 펭귄 / 6+: Lv.3 마스터 펭귄)")
    print("  유대감: 0~100 (질문 +5, /pat +3[미션당 3회], 미션 성공 +10)")


def run_interactive_lounge(var_dir, mission_nb, mission_dir, is_tty, no_color, use_alt_screen):
    level = load_pet_level(var_dir)
    bond = load_pet_bond(var_dir)
    pet_name = load_pet_name(var_dir)
    fail_count = load_fail_count(var_dir, mission_nb)
    pretty_pwd = get_pretty_pwd()

    if not is_tty:
        print_status_card(var_dir, mission_nb, no_color=True)
        return 0

    dialogue_entries = [
        ("pet", f"안녕하세요! 저는 {pet_name}예요. 리눅스 실습하다 궁금한 게 있으면 언제든 물어보세요!")
    ]
    chat_history = []
    pat_mood = False
    bubble_text = None

    try:
        if use_alt_screen:
            sys.stdout.write("\033[?1049h\033[H\033[2J")
            sys.stdout.flush()

        while True:
            if use_alt_screen:
                sys.stdout.write("\033[H\033[2J\033[?25h")
            box_output = render_box(
                pet_name=pet_name,
                level=level,
                bond=bond,
                mission_nb=mission_nb,
                pretty_pwd=pretty_pwd,
                dialogue_entries=dialogue_entries,
                pat_mood=pat_mood,
                bubble_text=bubble_text,
                no_color=no_color,
            )
            sys.stdout.write(box_output + "\n")
            sys.stdout.flush()

            try:
                user_raw = input("나 > ")
            except (EOFError, KeyboardInterrupt):
                break

            user_input = user_raw.strip()
            pat_mood = False
            bubble_text = None

            if not user_input:
                continue

            lower_cmd = user_input.lower()
            if lower_cmd in ("q", "exit", "/q", "/exit"):
                break

            if lower_cmd == "/pat":
                bond, pat_mood, pat_msg = handle_pat(var_dir, mission_nb, pet_name, bond)
                dialogue_entries.append(("user", "/pat"))
                dialogue_entries.append(("pet", pat_msg))
                bubble_text = "쓰다듬어 줘서 고마워요!"
                continue

            if lower_cmd == "/hint" or lower_cmd.startswith("/hint "):
                arg = user_input[5:].strip()
                hint_msg = read_official_hint(mission_dir, mission_nb, arg=arg, advance=True)
                dialogue_entries.append(("user", user_input))
                dialogue_entries.append(("pet", hint_msg))
                continue

            if lower_cmd == "/name" or lower_cmd.startswith("/name "):
                raw_new = user_input[5:].strip()
                cleaned, err = sanitize_pet_name(raw_new)
                dialogue_entries.append(("user", user_input))
                if err:
                    dialogue_entries.append(("pet", err))
                else:
                    pet_name = cleaned
                    save_pet_name(var_dir, pet_name)
                    dialogue_entries.append(("pet", f"이제부터 제 이름은 '{pet_name}'예요! 잘 부탁드려요!"))
                    bubble_text = f"새 이름 '{pet_name}', 마음에 들어요!"
                continue

            if lower_cmd == "/clear":
                chat_history = []
                dialogue_entries = [("pet", "대화 기록을 깨끗이 비웠어요. 새로 질문해 주세요!")]
                continue

            if lower_cmd in ("/help", "/?", "?"):
                dialogue_entries.append(("user", user_input))
                dialogue_entries.append(
                    (
                        "pet",
                        "[창 내부] /pat(쓰다듬기 +3) | /hint [번호|all] | /name <이름> | /clear | q(종료)  "
                        "[창 밖] gsh pet status | quiet | talk | setup | help",
                    )
                )
                continue

            if user_input.startswith("/"):
                dialogue_entries.append(("user", user_input))
                dialogue_entries.append(
                    ("pet", "사용 가능한 명령어: /pat, /hint [번호|all], /name <이름>, /clear, /help, q(나가기)")
                )
                continue

            # Regular question to Ollama (animated thinking motion in alt screen)
            bond = add_pet_bond(var_dir, 5)
            dialogue_entries.append(("user", user_input))

            res_holder = {"ok": False, "reply": "", "done": False}

            def _chat_worker():
                ok_res, reply_res = call_ollama_chat(
                    question=user_input,
                    chat_history=chat_history,
                    pet_name=pet_name,
                    level=level,
                    bond=bond,
                    fail_count=fail_count,
                    mission_nb=mission_nb,
                    mission_dir=mission_dir,
                )
                res_holder["ok"] = ok_res
                res_holder["reply"] = reply_res
                res_holder["done"] = True

            if use_alt_screen:
                worker = threading.Thread(target=_chat_worker, daemon=True)
                worker.start()
                dot_frames = (".", "..", "...", "..")
                frame_idx = 0
                t_start = time.monotonic()
                try:
                    while worker.is_alive():
                        dots = dot_frames[frame_idx % len(dot_frames)]
                        elapsed = time.monotonic() - t_start
                        sec_tag = f" ({int(elapsed)}초)" if elapsed >= 2.0 else ""
                        sys.stdout.write("\033[H\033[2J\033[?25l")
                        thinking_box = render_box(
                            pet_name=pet_name,
                            level=level,
                            bond=bond,
                            mission_nb=mission_nb,
                            pretty_pwd=pretty_pwd,
                            dialogue_entries=dialogue_entries + [("pet", f"생각 중이에요{dots}{sec_tag}")],
                            pat_mood=False,
                            think_frame=frame_idx,
                            bubble_text=f"곰곰이 생각하고 있어요{dots}",
                            no_color=no_color,
                        )
                        sys.stdout.write(thinking_box + "\n")
                        sys.stdout.flush()
                        frame_idx += 1
                        worker.join(timeout=0.35)
                except KeyboardInterrupt:
                    sys.stdout.write("\033[?25h")
                    sys.stdout.flush()
                    dialogue_entries.append(("pet", "질문을 취소했어요. 다른 궁금한 점이 있나요?"))
                    continue
                finally:
                    sys.stdout.write("\033[?25h")
                    sys.stdout.flush()
                ok, reply = res_holder["ok"], res_holder["reply"]
            else:
                try:
                    ok, reply = call_ollama_chat(
                        question=user_input,
                        chat_history=chat_history,
                        pet_name=pet_name,
                        level=level,
                        bond=bond,
                        fail_count=fail_count,
                        mission_nb=mission_nb,
                        mission_dir=mission_dir,
                    )
                except KeyboardInterrupt:
                    dialogue_entries.append(("pet", "질문을 취소했어요. 다른 궁금한 점이 있나요?"))
                    continue

            if ok:
                chat_history = (
                    chat_history
                    + [
                        {"role": "user", "content": user_input},
                        {"role": "assistant", "content": reply},
                    ]
                )[-6:]
            dialogue_entries.append(("pet", reply))
    finally:
        if use_alt_screen:
            sys.stdout.write("\033[?1049l\033[?25h")
            sys.stdout.flush()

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
    var_dir = get_var_dir()
    mission_nb = get_mission_nb()
    mission_dir = os.environ.get("MISSION_DIR") or ""

    is_tty = sys.stdin.isatty() and sys.stdout.isatty()
    no_color = (
        bool(os.environ.get("NO_COLOR"))
        or (os.environ.get("GSH_COLOR", "OK") == "")
        or (os.environ.get("TERM") == "dumb")
        or (not is_tty)
    )
    use_alt_screen = (
        is_tty
        and (not bool(os.environ.get("NO_COLOR")))
        and (os.environ.get("TERM") != "dumb")
    )

    if len(args) == 0:
        return run_interactive_lounge(
            var_dir=var_dir,
            mission_nb=mission_nb,
            mission_dir=mission_dir,
            is_tty=is_tty,
            no_color=no_color,
            use_alt_screen=use_alt_screen,
        )

    if args == ["status"]:
        print_status_card(var_dir, mission_nb, no_color=no_color)
        return 0

    if args in (["help"], ["-h"], ["--help"]):
        pet_name = load_pet_name(var_dir)
        print_pet_help(pet_name, no_color=no_color)
        return 0

    if args == ["setup"]:
        lib_dir = os.path.dirname(os.path.abspath(__file__))
        if lib_dir not in sys.path:
            sys.path.insert(0, lib_dir)
        import pet_setup
        return pet_setup.main(["--interactive"])

    if args == ["quiet"]:
        set_quiet_mode(var_dir, True)
        pet_name = load_pet_name(var_dir)
        print(f"[{pet_name}] 이제 미션 검사 후에는 조용히 있을게요. 필요할 때 'gsh pet'으로 불러 주세요!")
        return 0

    if args == ["talk"]:
        set_quiet_mode(var_dir, False)
        pet_name = load_pet_name(var_dir)
        print(f"[{pet_name}] 다시 미션 검사 결과를 함께 응원할게요!")
        return 0

    question = " ".join(args).strip()
    pet_name = load_pet_name(var_dir)
    if not question:
        print(f"[{pet_name}] 궁금한 점을 함께 적어 주세요! (예: gsh pet ls가 뭐예요? 또는 'gsh pet'으로 대화창 열기)")
        return 0

    level = load_pet_level(var_dir)
    bond = add_pet_bond(var_dir, 5)
    fail_count = load_fail_count(var_dir, mission_nb)
    if is_tty and not no_color:
        res_box = {"reply": ""}

        def _oneshot_worker():
            _ok_res, reply_res = call_ollama_chat(
                question=question,
                chat_history=[],
                pet_name=pet_name,
                level=level,
                bond=bond,
                fail_count=fail_count,
                mission_nb=mission_nb,
                mission_dir=mission_dir,
            )
            res_box["reply"] = reply_res

        worker = threading.Thread(target=_oneshot_worker, daemon=True)
        worker.start()
        faces = CLI_THINK_FACES.get(level, CLI_THINK_FACES[1])
        dot_frames = (".  ", ".. ", "...", ".. ")
        idx = 0
        try:
            sys.stdout.write("\033[?25l")
            while worker.is_alive():
                face = faces[idx % len(faces)]
                dots = dot_frames[idx % len(dot_frames)]
                sys.stdout.write(f"\r\033[K{face}  [{pet_name}] 생각 중이에요{dots}")
                sys.stdout.flush()
                idx += 1
                worker.join(timeout=0.3)
        except KeyboardInterrupt:
            sys.stdout.write("\r\033[K\033[?25h")
            sys.stdout.flush()
            print(f"[{pet_name}] 질문을 취소했어요!")
            return 0
        finally:
            sys.stdout.write("\r\033[K\033[?25h")
            sys.stdout.flush()
        reply = res_box["reply"]
    else:
        _ok, reply = call_ollama_chat(
            question=question,
            chat_history=[],
            pet_name=pet_name,
            level=level,
            bond=bond,
            fail_count=fail_count,
            mission_nb=mission_nb,
            mission_dir=mission_dir,
        )
    print(f"[{pet_name}] {reply}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
