#!/usr/bin/env sh

[ -z "$GSH_CHEST" ] && GSH_CHEST="$(eval_gettext '$GSH_HOME/Forest/Hut/Chest')"
mkdir -p "$GSH_CHEST"
rm -rf "$GSH_CHEST/adventure.log" "$GSH_CHEST/todo.txt"
