#!/usr/bin/env sh

_mission_check() (
  chest="${GSH_CHEST:-$(eval_gettext '$GSH_HOME/Forest/Hut/Chest')}"

  for name in adventure.log todo.txt
  do
    target="$chest/$name"
    if [ -d "$target" ]
    then
      echo "$(eval_gettext "'\$name' is a directory, not a file. Use 'touch' instead of 'mkdir'.")"
      return 1
    fi
    if [ ! -f "$target" ]
    then
      echo "$(eval_gettext "File '\$name' does not exist in your chest.")"
      return 1
    fi
  done

  return 0
)

_mission_check
