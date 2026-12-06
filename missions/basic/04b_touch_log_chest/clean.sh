#!/usr/bin/env sh

if [ "$GSH_LAST_ACTION" = "check_false" ] || [ "$GSH_LAST_ACTION" = "reset" ]
then
  chest="${GSH_CHEST:-$(eval_gettext '$GSH_HOME/Forest/Hut/Chest')}"
  rm -rf "$chest/adventure.log" "$chest/todo.txt"
  unset chest
fi
