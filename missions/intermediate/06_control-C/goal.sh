#!/usr/bin/env sh

command="$(gettext 'charmiglio')"

GOAL_FILE="$(eval_gettext '$MISSION_DIR/goal/en.txt')"
case "${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in
  ko*)
    [ -f "$MISSION_DIR/goal/ko.txt" ] && GOAL_FILE="$MISSION_DIR/goal/ko.txt"
    ;;
esac

sed "s/\\\$command/$command/g" "$GOAL_FILE"
unset command GOAL_FILE
