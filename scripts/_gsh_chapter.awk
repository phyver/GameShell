#!/usr/bin/awk -f

# used by _gsh_chapter, with variables
#   MODE          "list" or "start"
#   TARGET        chapter number (MODE=start)
#   CURRENT       current mission number
#   COLOR         non-empty to use colors
#   INDEX_FILE    the flattened index (.config/index.idx)
#   CHAPTER_FILE  chapter definitions (i18n/chapters/<lang>.txt)
# and the missions log as input

function _(s) {
    msg = "";
    sprintf(". gsh_gettext.sh; gettext '%s'", s) | getline msg;
    if (!msg) {
        return s;
    } else {
        return msg;
    }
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

# pad a string with spaces up to the given display width
function pad(s, width,    n) {
    n = width - wcscolumns(s);
    while (n-- > 0) {
        s = s " ";
    }
    return s;
}

function trim(s) {
    sub(/\r$/, "", s);
    sub(/^[[:space:]]+/, "", s);
    sub(/[[:space:]]+$/, "", s);
    return s;
}

BEGIN {
    FS = " ";

    # number the missions, as in "gsh goto" (dummy missions "!..." are not numbered)
    while ((getline line < INDEX_FILE) > 0) {
        line = trim(line);
        if (line == "" || line ~ /^#/ || line ~ /^!/) {
            continue;
        }
        sub(/^\.\//, "", line);
        mission_count++;
        mission_nb[line] = mission_count;
    }
    close(INDEX_FILE);

    # chapters, in the order of the game
    while ((getline line < CHAPTER_FILE) > 0) {
        sub(/\r$/, "", line);
        if (line ~ /^[[:space:]]*(#|$)/) {
            continue;
        }
        split(line, fields, "\t");
        dir = trim(fields[1]);
        if (!(dir in mission_nb)) {
            continue;
        }
        if (chapter_count > 0 && mission_nb[dir] <= chapter_start[chapter_count]) {
            continue;
        }
        chapter_count++;
        chapter_start[chapter_count] = mission_nb[dir];
        chapter_title[chapter_count] = trim(fields[2]);
        chapter_cmds[chapter_count] = trim(fields[3]);
    }
    close(CHAPTER_FILE);

    for (c = 1; c <= chapter_count; c++) {
        chapter_end[c] = (c < chapter_count) ? chapter_start[c+1] - 1 : mission_count;
    }

    if (MODE == "start") {
        if (TARGET !~ /^[0-9]+$/ || TARGET + 0 < 1 || TARGET + 0 > chapter_count) {
            exit 1;
        }
        print chapter_start[TARGET + 0];
        exit 0;
    }
}

/^#/ { next }

$2 == "CHECK_OK" {
    completed[$1 + 0] = 1;
}

END {
    if (MODE == "start") {
        exit;
    }
    if (chapter_count == 0) {
        print _("No chapter is defined for the current missions.") > "/dev/stderr";
        exit 1;
    }

    current = CURRENT + 0;

    label_done = _("done");
    label_current = _("in progress");
    label_open = _("open");
    label_locked = _("locked");

    status_width = wcscolumns(label_done);
    if (wcscolumns(label_current) > status_width) status_width = wcscolumns(label_current);
    if (wcscolumns(label_open) > status_width) status_width = wcscolumns(label_open);
    if (wcscolumns(label_locked) > status_width) status_width = wcscolumns(label_locked);

    print "========================================";
    printf("          %s\n", colorize(_("CHAPTERS"), 6));
    print "========================================\n";

    for (c = 1; c <= chapter_count; c++) {
        nb_done = 0;
        for (m = chapter_start[c]; m <= chapter_end[c]; m++) {
            if (completed[m]) nb_done++;
        }
        nb_total = chapter_end[c] - chapter_start[c] + 1;

        if (current >= chapter_start[c] && current <= chapter_end[c]) {
            status = colorize(pad(label_current, status_width), 3);
            marker = colorize(">", 3);
        } else if (nb_done == nb_total) {
            status = colorize(pad(label_done, status_width), 2);
            marker = " ";
        } else if (chapter_start[c] <= current) {
            status = pad(label_open, status_width);
            marker = " ";
        } else {
            status = colorize(pad(label_locked, status_width), 1);
            marker = " ";
        }

        if (chapter_start[c] == chapter_end[c]) {
            range = sprintf("%d", chapter_start[c]);
        } else {
            range = sprintf("%d-%d", chapter_start[c], chapter_end[c]);
        }

        printf(" %s %2d. %s  %-5s  %2d/%-2d  %s\n",
               marker, c, status, range, nb_done, nb_total, chapter_title[c]);
        if (chapter_cmds[c] != "") {
            # align the key commands under the title
            printf("%s%s\n", pad("", 23 + status_width), colorize("(" chapter_cmds[c] ")", 4));
        }
    }

    print "\n========================================";
    printf(_("  Current mission: %d") "\n", current);
    print _("  \"gsh chapter N\" goes to the first mission of chapter N.");
    print _("  Locked chapters need the admin password.");
    print "========================================";
}
