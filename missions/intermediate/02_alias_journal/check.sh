#!/usr/bin/env bash

# function cannot be in a subshell because it needs access to aliases defined
# in the main shell.

_mission_check() {
  local cmd
  cmd=$(alias "$(gettext "journal")" 2>/dev/null | cut -f2 -d"=" | tr -d "'")
  if [ -z "$cmd" ]
  then
    local alias_name=$(gettext "journal")
    echo "$(eval_gettext "No alias '\$alias_name' has been found...")"
    return 1
  fi

  # accept the usual terminal editors as well as the one in $EDITOR, so that
  # beginners can use vim without having to set EDITOR first
  local editor_var=${EDITOR:-nano}
  cmd=$(echo "$cmd" | sed "s#\\\$EDITOR#$editor_var#g")

  local editor="" ed
  for ed in "$editor_var" nano vim vi
  do
    case " $cmd " in
      *" $ed "*)
        editor=$ed
        break
        ;;
    esac
  done

  if [ -n "$editor" ]
  then
    # "cd /" to detect
    # alias journal="nano journal.txt"
    # used from the Chest
    local padded=" $cmd "
    padded="${padded/ $editor / readlink-f }"
    local target_path
    target_path="$(cd / ; eval "$padded" 2>/dev/null)"
    if [ "$target_path" = "$(readlink-f "$GSH_CHEST/$(gettext "journal").txt" 2>/dev/null)" ]
    then
      return 0
    else
      target_path="${padded#* readlink-f }"
      target_path="${target_path% }"
      echo "$(eval_gettext "It seems you alias doesn't refer to the appropriate file (\$target_path).
Make sure to use an absolute path...")"
      # save real journal.txt from the chest
      [ -f "$GSH_CHEST/journal.txt" ] && cp "$GSH_CHEST"/journal.txt "$GSH_TMP/journal.txt"
      find "$GSH_HOME" -iname "*$(gettext "journal")*" -print0 | xargs -0 rm -rf
      [ -f "$GSH_TMP/journal.txt" ] && cp "$GSH_TMP"/journal.txt "$GSH_CHEST/journal.txt"
      return 1
    fi
  else
    # shellcheck disable=SC2034
    local EDITOR="nano / vim"
    echo "$(eval_gettext "Your alias doesn't use the command '\$EDITOR'...")"
    # save real journal.txt from the chest
    [ -f "$GSH_CHEST/journal.txt" ] && cp "$GSH_CHEST"/journal.txt "$GSH_TMP/journal.txt"
    find "$GSH_HOME" -iname "*$(gettext "journal")*" -print0 | xargs -0 rm -rf
    [ -f "$GSH_TMP/journal.txt" ] && cp "$GSH_TMP"/journal.txt "$GSH_CHEST/journal.txt"
    return 1
  fi
}

_mission_check
