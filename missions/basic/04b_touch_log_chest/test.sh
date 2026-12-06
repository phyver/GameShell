#!/usr/bin/env sh

gsh assert check false

mkdir "$GSH_CHEST/adventure.log"
gsh assert check false

touch "$GSH_CHEST/adventure.log"
gsh assert check false

touch "$GSH_CHEST/adventure.log" "$GSH_CHEST/todo.txt"
gsh assert check true
