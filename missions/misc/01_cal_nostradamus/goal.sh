#!/usr/bin/env sh

YYYY=$(cut -d"-" -f1 "$GSH_TMP"/date)
MM=$(cut -d"-" -f2 "$GSH_TMP"/date)
DD=$(cut -d"-" -f3 "$GSH_TMP"/date)

GOAL_FILE="$MISSION_DIR/goal/en.txt"

case "${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in
  ko*)
    [ -f "$MISSION_DIR/goal/ko.txt" ] && GOAL_FILE="$MISSION_DIR/goal/ko.txt"
    ;;
esac

sed -e "s/\\\$YYYY/$YYYY/g" \
    -e "s/\\\$MM/$MM/g" \
    -e "s/\\\$DD/$DD/g" \
    "$GOAL_FILE"

unset YYYY MM DD GOAL_FILE
