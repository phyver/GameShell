#!/usr/bin/env sh

cp "$MISSION_DIR/ascii-art/diamond.txt" ./".$(gettext "nice_rock")"

GOAL_FILE="$(eval_gettext '$MISSION_DIR/goal/en.txt')"
case "${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in
  ko*)
    [ -f "$MISSION_DIR/goal/ko.txt" ] && GOAL_FILE="$MISSION_DIR/goal/ko.txt"
    ;;
esac

cat "$GOAL_FILE"
unset GOAL_FILE
