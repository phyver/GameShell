#!/usr/bin/env sh

GOAL_FILE="$(eval_gettext '$MISSION_DIR/goal/en.txt')"
case "${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in
  ko*)
    [ -f "$MISSION_DIR/goal/ko.txt" ] && GOAL_FILE="$MISSION_DIR/goal/ko.txt"
    ;;
esac

maze="$(eval_gettext '$GSH_HOME/Garden/Maze')"
maze=$(echo "$maze" | sed 's/\//\\\//g')
sed "s/\\\$maze/$maze/g" "$GOAL_FILE"
unset maze GOAL_FILE
