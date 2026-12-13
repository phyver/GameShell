#!/usr/bin/env sh
# pet companion entrypoint and check reaction hooks

_gsh_pet_shell_fallback() (
  var_dir="$1"
  mission_nb="$2"
  mission_dir="$3"
  shift 3

  pet_name="핑구"
  if [ -r "$var_dir/pet_name" ]
  then
    raw_name="$(head -n 1 "$var_dir/pet_name" 2>/dev/null | tr -d '\r\n')"
    [ -n "$raw_name" ] && pet_name="$raw_name"
  fi

  pet_bond=10
  if [ -r "$var_dir/pet_bond" ]
  then
    raw_bond="$(head -n 1 "$var_dir/pet_bond" 2>/dev/null | tr -d '[:space:]')"
    case "$raw_bond" in
      "" | *[!0-9]*) ;;
      *) pet_bond="$raw_bond" ;;
    esac
  fi
  [ "$pet_bond" -gt 100 ] && pet_bond=100

  cleared=0
  if [ -r "$var_dir/missions.log" ]
  then
    cleared=$(awk '/^#/ {next} $2 == "CHECK_OK" && !seen[$1]++ { c++ } END { print c + 0 }' "$var_dir/missions.log" 2>/dev/null)
  fi
  pet_level=1
  if [ "$cleared" -ge 6 ]
  then
    pet_level=3
    level_desc="Lv.3 마스터 펭귄"
  elif [ "$cleared" -ge 3 ]
  then
    pet_level=2
    level_desc="Lv.2 아기 펭귄"
  else
    pet_level=1
    level_desc="Lv.1 알"
  fi

  case "${1:-}" in
    quiet)
      if [ -d "$var_dir" ]
      then
        : > "$var_dir/pet_quiet"
      fi
      printf '[%s] 이제 미션 검사 후에는 조용히 있을게요. 필요할 때 '\''gsh pet'\''으로 불러 주세요!\n' "$pet_name"
      return 0
      ;;
    talk)
      rm -f "$var_dir/pet_quiet" 2>/dev/null
      printf '[%s] 다시 미션 검사 결과를 함께 응원할게요!\n' "$pet_name"
      return 0
      ;;
    help | -h | --help)
      printf '[%s 명령어 모음]\n' "$pet_name"
      printf '  gsh pet                  전용 대화형 펫 창 열기\n'
      printf '  gsh pet <질문...>        창을 열지 않고 바로 질문하기\n'
      printf '  gsh pet status           펫 성장도·이름·유대감 상태 확인\n'
      printf '  gsh pet quiet / talk     미션 검사 후 한 줄 응원 끄기 / 켜기\n'
      printf '  gsh pet setup            Ollama 엔진·AI 모델 설치/확인\n'
      printf '  gsh pet help             펫 명령어 모음 보기\n'
      return 0
      ;;
  esac

  filled=$((pet_bond / 20))
  [ "$filled" -gt 5 ] && filled=5
  hearts=""
  i=0
  while [ "$i" -lt "$filled" ]
  do
    [ -n "$hearts" ] && hearts="${hearts} "
    hearts="${hearts}♥"
    i=$((i + 1))
  done
  while [ "$i" -lt 5 ]
  do
    [ -n "$hearts" ] && hearts="${hearts} "
    hearts="${hearts}♡"
    i=$((i + 1))
  done

  printf '[%s] 이름: %s | 유대감: %s (%d/100) | 미션 #%s\n' "$level_desc" "$pet_name" "$hearts" "$pet_bond" "$mission_nb"
  case "$pet_level" in
    1)
      printf '     .---.\n    ( o_o )\n     `---'\''\n'
      ;;
    2)
      printf '     (\\_/)\n    ( •_•)\n    / >🐧\n'
      ;;
    3)
      printf '     _===_\n    ( •_•)*\n    / >🐧\n'
      ;;
  esac

  if [ "${1:-}" = "status" ] && [ "$#" -eq 1 ]
  then
    if [ -e "$var_dir/pet_quiet" ]
    then
      printf '리액션 상태: 조용 모드(quiet)\n'
    else
      printf '리액션 상태: 대화 모드(talk)\n'
    fi
    return 0
  fi

  printf '[%s] python3 환경이 없어 기본 힌트 모드로 도와드릴게요!\n' "$pet_name"
  if [ -n "$mission_dir" ] && [ -x "$GSH_ROOT/scripts/_gsh_hint" ]
  then
    MISSION_NB="$mission_nb" MISSION_DIR="$mission_dir" "$GSH_ROOT/scripts/_gsh_hint"
  fi
)

_gsh_pet() {
  local _pet_recent=""
  _pet_recent="$({ fc -ln -8 2>/dev/null || fc -ln 1 2>/dev/null || true; } | sed -e 's/^[[:blank:]]*//' -e 's/[[:blank:]]*$//' | grep -vE '^(#|$|export([[:blank:]]|$))' | grep -vE '(^|[[:blank:]])gsh[[:blank:]]+(pet|hint|goal)([[:blank:]]|$)' | grep -viE '(API_KEY|SECRET|TOKEN|PASSWD|PASSWORD)=' | tail -n 3 || true)"

  (
    MISSION_NB="${MISSION_NB:-$(_gsh_pcm 2>/dev/null)}"
    [ -z "$MISSION_NB" ] && MISSION_NB=1
    MISSION_DIR="${MISSION_DIR:-$(missiondir "$MISSION_NB" 2>/dev/null)}"
    GSH_VAR="${GSH_VAR:-$GSH_CONFIG}"

    if command -v python3 >/dev/null 2>&1 && [ -f "$GSH_LIB/pet_ui.py" ]
    then
      GSH_VAR="$GSH_VAR" \
      REAL_HOME="${REAL_HOME:-$HOME}" \
      MISSION_NB="$MISSION_NB" \
      MISSION_DIR="$MISSION_DIR" \
      GSH_PET_RECENT_CMDS="$_pet_recent" \
        python3 -B "$GSH_LIB/pet_ui.py" "$@"
    else
      _gsh_pet_shell_fallback "$GSH_VAR" "$MISSION_NB" "$MISSION_DIR" "$@"
    fi
  )
  local _pet_ret=$?
  return "$_pet_ret"
}

_gsh_pet_react() (
  action="$1"
  mission_nb="${2:-$(_gsh_pcm 2>/dev/null)}"
  [ -z "$mission_nb" ] && mission_nb=1
  var_dir="${GSH_VAR:-$GSH_CONFIG}"
  [ -d "$var_dir" ] || return 0

  pet_name="핑구"
  if [ -r "$var_dir/pet_name" ]
  then
    raw_name="$(head -n 1 "$var_dir/pet_name" 2>/dev/null | tr -d '\r\n')"
    [ -n "$raw_name" ] && pet_name="$raw_name"
  fi

  pet_bond=10
  if [ -r "$var_dir/pet_bond" ]
  then
    raw_bond="$(head -n 1 "$var_dir/pet_bond" 2>/dev/null | tr -d '[:space:]')"
    case "$raw_bond" in
      "" | *[!0-9]*) ;;
      *) pet_bond="$raw_bond" ;;
    esac
  fi
  [ "$pet_bond" -gt 100 ] && pet_bond=100

  case "$action" in
    ok)
      printf '0:0\n' > "$var_dir/pet_fail_count" 2>/dev/null
      pet_bond=$((pet_bond + 10))
      [ "$pet_bond" -gt 100 ] && pet_bond=100
      printf '%d\n' "$pet_bond" > "$var_dir/pet_bond" 2>/dev/null

      cleared=0
      if [ -r "$var_dir/missions.log" ]
      then
        cleared=$(awk '/^#/ {next} $2 == "CHECK_OK" && !seen[$1]++ { c++ } END { print c + 0 }' "$var_dir/missions.log" 2>/dev/null)
      fi
      new_level=1
      new_desc="Lv.1 알"
      if [ "$cleared" -ge 6 ]
      then
        new_level=3
        new_desc="Lv.3 마스터 펭귄"
      elif [ "$cleared" -ge 3 ]
      then
        new_level=2
        new_desc="Lv.2 아기 펭귄"
      fi

      old_level=1
      if [ -r "$var_dir/pet_level" ]
      then
        raw_lvl="$(head -n 1 "$var_dir/pet_level" 2>/dev/null | tr -d '[:space:]')"
        case "$raw_lvl" in
          1 | 2 | 3) old_level="$raw_lvl" ;;
        esac
      fi
      printf '%d\n' "$new_level" > "$var_dir/pet_level" 2>/dev/null

      if [ ! -e "$var_dir/pet_quiet" ]
      then
        printf '[%s] 미션 #%s 성공 축하해요! 유대감이 올랐어요! (유대감: %d/100)\n' \
          "$pet_name" "$mission_nb" "$pet_bond"
        if [ "$new_level" -gt "$old_level" ]
        then
          printf '[%s] 야호! %s(으)로 성장했어요! (현재 클리어: %d개)\n' \
            "$pet_name" "$new_desc" "$cleared"
        fi
      fi
      ;;
    fail)
      cnt=1
      if [ -r "$var_dir/pet_fail_count" ]
      then
        raw_fail="$(head -n 1 "$var_dir/pet_fail_count" 2>/dev/null | tr -d '\r\n')"
        prev_mid="${raw_fail%%:*}"
        prev_cnt="${raw_fail#*:}"
        if [ "$prev_mid" = "$mission_nb" ]
        then
          case "$prev_cnt" in
            "" | *[!0-9]*) cnt=1 ;;
            *) cnt=$((prev_cnt + 1)) ;;
          esac
        fi
      fi
      printf '%s:%d\n' "$mission_nb" "$cnt" > "$var_dir/pet_fail_count" 2>/dev/null

      if [ ! -e "$var_dir/pet_quiet" ]
      then
        if [ "$cnt" -ge 3 ]
        then
          printf '[%s] 조금 막히고 있나요? '\''gsh pet'\''이나 '\''gsh hint'\''를 입력하면 제가 도와드릴게요!\n' "$pet_name"
        else
          printf '[%s] 괜찮아요, 차근차근 다시 해봐요! 필요하면 '\''gsh pet'\''으로 불러주세요.\n' "$pet_name"
        fi
      fi
      ;;
  esac
)

# vim: shiftwidth=2 tabstop=2 softtabstop=2
