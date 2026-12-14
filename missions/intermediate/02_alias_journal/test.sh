#!/usr/bin/env sh

alias "$(gettext "journal")"="nano \"$GSH_CHEST/$(gettext "journal").txt\""
gsh assert check true
unalias "$(gettext "journal")" 2>/dev/null

cd "$GSH_CHEST"
alias "$(gettext "journal")"="nano '$(gettext "journal").txt\""
gsh assert check false

cd
alias "$(gettext "journal")"="nano \"${GSH_CHEST#$GSH_ROOT/}/$(gettext "journal").txt\""
gsh assert check false

EDITOR=vim
alias "$(gettext "journal")"="vim \"$GSH_CHEST/$(gettext "journal").txt\""
gsh assert check true

EDITOR=vim
alias "$(gettext "journal")"="\$EDITOR \"$GSH_CHEST/$(gettext "journal").txt\""
gsh assert check true

# nano, vim and vi are always accepted, whatever EDITOR is
EDITOR=vim
alias "$(gettext "journal")"="nano \"$GSH_CHEST/$(gettext "journal").txt\""
gsh assert check true

unset EDITOR
alias "$(gettext "journal")"="vim \"$GSH_CHEST/$(gettext "journal").txt\""
gsh assert check true

alias "$(gettext "journal")"="vi $GSH_CHEST/$(gettext "journal").txt"
gsh assert check true

alias "$(gettext "journal")"="cat \"$GSH_CHEST/$(gettext "journal").txt\""
gsh assert check false

alias "$(gettext "journal")"="vim $(gettext "journal").txt"
gsh assert check false

EDITOR=nano
alias "$(gettext "journal")"="nano \"$GSH_CHEST/$(gettext "journal").txt\""
gsh assert check true
