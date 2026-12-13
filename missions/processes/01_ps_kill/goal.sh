#!/usr/bin/env sh

export PS
if ps -c | head -n1 | grep CLS 2>/dev/null >/dev/null
then
  PS="ps"
else
  PS="ps -c"
fi

GOAL_FILE="$(eval_gettext '$MISSION_DIR/goal/en.txt')"

case "${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in
  ko*)
    [ -f "$MISSION_DIR/goal/ko.txt" ] && GOAL_FILE="$MISSION_DIR/goal/ko.txt"
    ;;
esac

sed "s/\\\$PS/$PS/g" "$GOAL_FILE"
unset PS GOAL_FILE
