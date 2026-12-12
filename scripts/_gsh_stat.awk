#!/usr/bin/awk -f

function _(s) {
    sprintf(". gsh_gettext.sh; gettext '%s'", s) | getline msg;
    if (!msg) {
        return s;
    } else {
        return msg;
    }
}

function _n(sing, plur, nb) {
    sprintf(". gsh_gettext.sh; ngettext '%s' '%s' %d", sing, plur, nb) | getline msg;
    if (!msg) {
        return s;
    } else {
        return msg;
    }
}

function human_time(seconds) {
    if (seconds >= 24*3600) {
        return sprintf("%.1f %s", seconds/(24*3600), _("days"))
    }
    hours = int(seconds / 3600);
    seconds = seconds % 3600;
    minutes = int(seconds / 60);
    seconds = seconds % 60;
    return sprintf("%d:%02d:%02d", hours, minutes, seconds);
}

function colorize(text, color_number,    command, color, reset) {
    if (!COLOR) {
        return text;
    }
    command = "tput setaf " color_number;
    command | getline color;
    close(command);
    command = "tput sgr0";
    command | getline reset;
    close(command);
    return color text reset;
}

BEGIN {
    while ((getline index_line < INDEX_FILE) > 0) {
        sub(/\r$/, "", index_line);
        sub(/^[[:space:]]+/, "", index_line);
        sub(/[[:space:]]+$/, "", index_line);
        if (index_line == "" || index_line ~ /^#/ || index_line ~ /^!/) {
            continue;
        }
        mission_count++;
        valid_mission[mission_count] = 1;
    }
    close(INDEX_FILE);
}

/#/ { next }         # ignore comments

# initialize starting time, and last timestamp (only done on the first line)
!start_time {
    start_time = $3 + 0;
    last_time = $3 + 0;
    nb_restart = 1;
}

# increment game_time, but not when the game has been exited
last_action != "EXIT" { game_time += $3 - last_time; }

# update last_time on all lines
{
    last_time = $3;
}

# count number of sessions
last_action == "EXIT" && $2 == "START" {
    nb_restart++;
}

$2 ~ /AUTH_FAILURE/ {
    auth_failure++;
}

$2 == "SKIP" {
    skipped[nb_skipped++] = $1;
}

$2 == "CANCEL_DEP_PB" {
    cancelled[nb_cancelled++] = $1;
}

last_action == "AUTO" && $2 == "CHECK_OK" {
    auto_passed[nb_auto_passed++] = $1;
}

last_action != "AUTO" && $2 == "CHECK_OK" {
    passed[nb_passed++] = $1;
}

$2 == "CHECK_OK" {
    mission_number = $1 + 0;
    if (valid_mission[mission_number] && !completed[mission_number]) {
        completed[mission_number] = 1;
        nb_completed++;
    }
}

# update last_action once everything has been processed
{
    last_action = $2;
}

END {
    bar_width = 20;
    if (mission_count > 0) {
        percent = int(nb_completed * 100 / mission_count);
        filled = int((nb_completed * bar_width + mission_count - 1) / mission_count);
    } else {
        percent = 0;
        filled = 0;
    }
    if (filled > bar_width) {
        filled = bar_width;
    }

    print "========================================";
    printf("          %s\n", colorize(_("ADVENTURER STATUS"), 6));
    print "========================================";
    printf("\n  %s\n\n", _("GAME PROGRESS"));
    progress_bar = "[";
    for (i = 0; i < bar_width; i++) {
        progress_bar = progress_bar (i < filled ? "#" : "-");
    }
    progress_bar = progress_bar "]";
    printf("  %s %d%%\n\n", colorize(progress_bar, 2), percent);
    printf(_("  %d / %d MISSIONS COMPLETED\n"), nb_completed, mission_count);
    print "\n----------------------------------------";
    printf("\n  %s\n\n", _("MISSION RECORD"));
    printf("  %-12s : %d\n", _("CLEARED"), nb_completed);
    printf("  %-12s : %d\n", _("SKIPPED"), nb_skipped);
    printf("  %-12s : %d\n", _("REMAINING"), mission_count - nb_completed);
    print "\n----------------------------------------";
    printf("\n  %-12s : %s\n", _("PLAY TIME"), human_time(game_time));
    printf("  %-12s : %d\n", _("SESSIONS"), nb_restart);
    printf("  %-12s : %s\n", _("TOTAL TIME"), human_time(last_time - start_time));
    print "\n========================================";
    printf("       %s\n", colorize(_("KEEP GOING, ADVENTURER!"), 3));
    print "========================================\n";

    if (nb_auto_passed || nb_skipped || nb_cancelled || auth_failure) {
        print _("OTHER RECORDS");
    }

    if (nb_auto_passed) {
        fmt = _n("%d mission passed using the auto.sh script:",
                 "%d missions passed using the auto.sh script:",
                 nb_auto_passed);
        printf(fmt " ", nb_auto_passed);
        for (i=0; i< nb_auto_passed; i++) {
            if (i > 0) printf(", ");
            printf("%d", auto_passed[i]);
        }
        printf("\n");
    }

    if (nb_skipped) {
        fmt = _n("%d mission skipped:",
                 "%d missions skipped:",
                 nb_skipped);
        printf(fmt " ", nb_skipped);
        for (i=0; i< nb_skipped; i++) {
            if (i > 0) printf(", ");
            printf("%d", skipped[i]);
        }
        printf("\n");
    }

    if (nb_cancelled) {
        fmt = _n("%d mission cancelled for missing dependencies:",
                 "%d missions cancelled for missing dependencies:",
                 nb_cancelled);
        printf(fmt " ", nb_cancelled);
        for (i=0; i< nb_cancelled; i++) {
            if (i > 0) printf(", ");
            printf("%d", cancelled[i]);
        }
        printf("\n");
    }

    if (auth_failure) {
        fmt = _n("%d authentification failure",
                 "%d authentification failures",
                 auth_failure);
        printf(fmt "\n", auth_failure);
    }

}
