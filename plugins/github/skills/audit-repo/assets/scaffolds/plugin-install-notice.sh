#!/bin/sh
# plugin-install-notice.sh: a SessionStart hook that names each plugin a
# repo's committed .claude/settings.json enables and this clone has not
# installed. Copy it to .claude/hooks/plugin-install-notice.sh, and merge
# plugin-install-notice.settings.json's SessionStart entry into the repo's
# .claude/settings.json.
#
# WHY A HOOK IN THE REPO. Committed enabledPlugins installs nothing: each
# clone owes `claude plugin install <name>@<marketplace> --scope project`,
# and until then the only sign is a line ending in "isn't installed here"
# in /plugin's Errors tab (plugins/loading, "Enabled in project settings
# but not installed", read 2026-12-03). A plugin's own hook cannot say so,
# since it runs only once its plugin is installed, so the notice lives in
# the repo. It runs only in a folder the developer has trusted, as every
# project hook does.
#
# WHAT IT READS. enabledPlugins entries set to true in the project's
# .claude/settings.json, less any .claude/settings.local.json sets false,
# against the plugins root's installed_plugins.json and
# known_marketplaces.json. The plugins root is CLAUDE_CODE_PLUGIN_CACHE_DIR,
# else <config>/plugins, <config> being CLAUDE_CONFIG_DIR, else .claude in
# the home folder. Where uname -s reads MINGW, MSYS or CYGWIN that is
# USERPROFILE before HOME, since Claude Code on Windows reads the profile
# folder; elsewhere it is HOME alone, since WSL passes in a USERPROFILE its
# WSLENV lists (Learn, "Share environment variables between Windows and WSL
# with WSLENV", read 2026-12-07), and a Linux Claude Code keeps no install
# record in the Windows profile. A plugin counts as installed here where a
# record's scope is user or managed, or its projectPath is this project's
# folder or, from a linked worktree, the main checkout's, which the .git
# file's gitdir and commondir name. Claude Code documents the file and its
# scope field, not projectPath or the version key (plugins/loading, read
# 2026-12-03); version 2 was observed (2026-12-03, 2.1.336).
#
# WHAT IT SKIPS. Every plugin where CLAUDE_CODE_PLUGIN_SEED_DIR is set,
# since a seed directory's plugins load with no install record; a plugin
# from a marketplace registered from a local directory or file, where one
# listed by relative path loads in place, and one listed by an external
# source is skipped too, unread, since telling the two apart means
# reading that marketplace.json; one the local settings switch off; and
# every plugin, silently, where a file it
# reads does not parse or installed_plugins.json names another version,
# so a format change quiets it rather than crying wolf each session. A
# plugin present only as the claude.ai account's synced copy, <name>@synced,
# is still named, since that copy has no install record to read.
#
# WHAT IT SAYS. Nothing when no plugin is owed. Else one JSON object:
# systemMessage, for the developer, lists the plugins, the marketplace add
# for any marketplace not yet on the machine, each install line, and the
# desktop app's plugin browser, + then Add plugins (plugins/install, read
# 2026-12-03; its project scope for a private catalog's plugin not yet
# tried); additionalContext tells Claude the same, so a request for
# what a missing plugin carries gets the install line. The settings entry's matcher leaves
# out compact, so a compaction repeats neither.
#
# WHY sh AND awk. Every machine that runs the repo's sessions has both, with
# Git for Windows on Windows, and the developer this speaks to may have
# nothing else: no jq, no Python, no claude on PATH in a desktop-only
# setup. So the JSON is read by the POSIX awk program below, and the
# script exits 0 on every path. On Windows without Git Bash, Claude Code
# runs the entry in PowerShell, where `sh` is not found: a hook error, not
# the notice (hooks, "Exec form and shell form", read 2026-12-03).
gitfile=0
[ -f "${CLAUDE_PROJECT_DIR:-}/.git" ] && gitfile=1
windows=0
case $(uname -s 2> /dev/null) in MINGW* | MSYS* | CYGWIN*) windows=1 ;; esac
exec awk -v gitfile="$gitfile" -v windows="$windows" '
function slurp(f,    line, s, r, got) {
    s = ""
    got = 0
    while ((r = (getline line < f)) > 0) {
        s = s line "\n"
        got = 1
    }
    close(f)
    FOUND = (r >= 0 || got)
    return s
}

# flat(text, ns): stores each scalar of a JSON document in J, keyed by ns
# and its path of keys and array indexes joined by SUBSEP; 0 where the
# text does not parse.
function flat(s, ns,    n, i, c, d, v, j, e) {
    n = length(s)
    i = 1
    d = 0
    while (i <= n) {
        c = substr(s, i, 1)
        if (c == " " || c == "\t" || c == "\n" || c == "\r") {
            i++
            continue
        }
        if (c == "{" || c == "[") {
            d++
            FP[d] = (d == 1) ? ns : FP[d - 1] SUBSEP FK[d - 1]
            FT[d] = c
            FK[d] = (c == "[") ? 0 : ""
            FW[d] = (c == "{")
            i++
            continue
        }
        if (c == "}" || c == "]") {
            if (d < 1) return 0
            d--
            i++
            continue
        }
        if (c == ",") {
            if (d < 1) return 0
            if (FT[d] == "[") FK[d]++
            else FW[d] = 1
            i++
            continue
        }
        if (c == ":") {
            if (d < 1 || FT[d] != "{") return 0
            FW[d] = 0
            i++
            continue
        }
        if (c == "\"") {
            v = ""
            i++
            while (i <= n) {
                c = substr(s, i, 1)
                if (c == "\"") break
                if (c == "\\") {
                    i++
                    e = substr(s, i, 1)
                    if (e == "n") c = "\n"
                    else if (e == "t") c = "\t"
                    else if (e == "r") c = "\r"
                    else if (e == "b" || e == "f") c = ""
                    else if (e == "u") {
                        c = "?"
                        i += 4
                    } else c = e
                }
                v = v c
                i++
            }
            if (i > n || d < 1) return 0
            i++
            if (FT[d] == "{" && FW[d]) FK[d] = v
            else J[FP[d] SUBSEP FK[d]] = v
            continue
        }
        j = i
        while (i <= n && substr(s, i, 1) ~ /[A-Za-z0-9.+-]/) i++
        if (i == j || d < 1 || (FT[d] == "{" && FW[d])) return 0
        J[FP[d] SUBSEP FK[d]] = substr(s, j, i - j)
    }
    return d == 0
}

function has_prefix(p,    k) {
    for (k in J) if (index(k, p) == 1) return 1
    return 0
}

function absolute(p) {
    return p ~ /^\// || p ~ /^[A-Za-z]:/
}

# norm(path): one spelling per folder, for comparing: forward slashes, a
# Git Bash /c/ drive as c:, dot segments resolved, lower case, no trailing
# slash.
function norm(p,    n, i, m, seg, out) {
    gsub(/\\/, "/", p)
    if (p ~ /^\/[A-Za-z](\/|$)/) p = substr(p, 2, 1) ":" substr(p, 3)
    p = tolower(p)
    n = split(p, NA, "/")
    m = 0
    for (i = 1; i <= n; i++) {
        seg = NA[i]
        if ((seg == "" && i > 1) || seg == ".") continue
        if (seg == "..") {
            if (m > 1) m--
            continue
        }
        NB[++m] = seg
    }
    out = NB[1]
    for (i = 2; i <= m; i++) out = out "/" NB[i]
    if (out == "") out = "/"
    return out
}

function first_line(f,    line) {
    line = ""
    if ((getline line < f) <= 0) line = ""
    close(f)
    sub(/\r$/, "", line)
    return line
}

function jstr(s,    i, n, c, o) {
    o = ""
    n = length(s)
    for (i = 1; i <= n; i++) {
        c = substr(s, i, 1)
        if (c == "\\") o = o "\\\\"
        else if (c == "\"") o = o "\\\""
        else if (c == "\n") o = o "\\n"
        else if (c == "\t") o = o "\\t"
        else if (c != "\r") o = o c
    }
    return "\"" o "\""
}

# add_source(marketplace): what `claude plugin marketplace add` takes for
# the source the project declares, or "" where it takes none.
# declared(marketplace): the key the project declares it under, extraKnownMarketplaces
# or its alias additionalMarketplaces (settings-reference, "Marketplace key
# aliases", read 2026-12-03).
function declared(m) {
    if (has_prefix("S" SUBSEP "extraKnownMarketplaces" SUBSEP m SUBSEP)) return "extraKnownMarketplaces"
    return "additionalMarketplaces"
}

function add_source(m,    p, t, r) {
    p = "S" SUBSEP declared(m) SUBSEP m SUBSEP "source" SUBSEP
    t = J[p "source"]
    if ((p "path") in J || (p "sparsePaths" SUBSEP 0) in J) return ""
    r = ((p "ref") in J) ? "#" J[p "ref"] : ""
    if (t == "github" && J[p "repo"] != "") return J[p "repo"] r
    if (t == "git" && J[p "url"] != "") return J[p "url"] r
    if (t == "url" && J[p "url"] != "") return J[p "url"]
    return ""
}

BEGIN {
    root = ENVIRON["CLAUDE_PROJECT_DIR"]
    if (root == "") exit
    # A seed directory loads its plugins with no install record here
    # (plugins/loading, "Enabled in project settings but not installed").
    if (ENVIRON["CLAUDE_CODE_PLUGIN_SEED_DIR"] != "") exit
    gsub(/\\/, "/", root)

    s = slurp(root "/.claude/settings.json")
    if (!FOUND || !flat(s, "S")) exit
    pre = "S" SUBSEP "enabledPlugins" SUBSEP
    ne = 0
    for (k in J) {
        if (index(k, pre) != 1 || J[k] != "true") continue
        name = substr(k, length(pre) + 1)
        if (index(name, SUBSEP) == 0 && index(name, "@") > 1) EN[++ne] = name
    }
    if (ne == 0) exit
    for (i = 2; i <= ne; i++) {
        v = EN[i]
        for (j = i - 1; j >= 1 && EN[j] > v; j--) EN[j + 1] = EN[j]
        EN[j + 1] = v
    }

    s = slurp(root "/.claude/settings.local.json")
    if (FOUND && !flat(s, "L")) exit

    pr = ENVIRON["CLAUDE_CODE_PLUGIN_CACHE_DIR"]
    if (pr == "") {
        cd = ENVIRON["CLAUDE_CONFIG_DIR"]
        if (cd == "") {
            h = windows ? ENVIRON["USERPROFILE"] : ""
            if (h == "") h = ENVIRON["HOME"]
            cd = h "/.claude"
        }
        pr = cd "/plugins"
    }
    gsub(/\\/, "/", pr)
    s = slurp(pr "/installed_plugins.json")
    if (FOUND && (!flat(s, "I") || J["I" SUBSEP "version"] != "2")) exit
    s = slurp(pr "/known_marketplaces.json")
    if (FOUND && !flat(s, "K")) exit
    s = slurp(pr "/known_marketplaces_claudeai.json")
    if (FOUND && !flat(s, "C")) exit

    here = norm(root)
    main = ""
    if (gitfile) {
        line = first_line(root "/.git")
        if (line ~ /^gitdir: /) {
            gd = substr(line, 9)
            gsub(/\\/, "/", gd)
            if (!absolute(gd)) gd = root "/" gd
            cm = first_line(gd "/commondir")
            if (cm != "") {
                gsub(/\\/, "/", cm)
                if (!absolute(cm)) cm = gd "/" cm
                main = norm(cm)
                sub(/\/[^\/]*$/, "", main)
            }
        }
    }

    no = 0
    nm = 0
    for (i = 1; i <= ne; i++) {
        name = EN[i]
        m = substr(name, index(name, "@") + 1)
        if (J["L" SUBSEP "enabledPlugins" SUBSEP name] == "false") continue
        kt = J["K" SUBSEP m SUBSEP "source" SUBSEP "source"]
        st = J["S" SUBSEP declared(m) SUBSEP m SUBSEP "source" SUBSEP "source"]
        known = (kt != "" || has_prefix("C" SUBSEP m SUBSEP))
        if (kt == "directory" || kt == "file") continue
        if (!known && (st == "directory" || st == "file")) continue
        ok = 0
        for (x = 0; !ok; x++) {
            rp = "I" SUBSEP "plugins" SUBSEP name SUBSEP x SUBSEP
            if (!((rp "scope") in J)) break
            sc = J[rp "scope"]
            if (sc == "user" || sc == "managed") ok = 1
            else if ((rp "projectPath") in J) {
                pp = norm(J[rp "projectPath"])
                if (pp == here || (main != "" && pp == main)) ok = 1
            }
        }
        if (ok) continue
        OW[++no] = name
        if (!known && !(m in MK)) {
            MK[m] = 1
            ML[++nm] = m
        }
    }
    if (no == 0) exit

    list = OW[1]
    for (i = 2; i <= no; i++) list = list ", " OW[i]
    one = (no == 1)
    msg = "plugin-install-notice: this project enables " (one ? "a plugin" : no " plugins") \
        " not installed in this clone, so " (one ? "it does" : "they do") " not load: " list "."
    adds = ""
    for (i = 1; i <= nm; i++) {
        src = add_source(ML[i])
        if (src != "") adds = adds "\n  claude plugin marketplace add " src
        else msg = msg "\nMarketplace " ML[i] " is not on this machine yet: add it first, from the source this project\047s extraKnownMarketplaces names."
    }
    msg = msg "\nFrom a terminal in the project, run these, then /reload-plugins:" adds
    for (i = 1; i <= no; i++) msg = msg "\n  claude plugin install " OW[i] " --scope project"
    msg = msg "\nOr, in the desktop app, + then Add plugins, and choose this project."
    ctx = "plugin-install-notice, at session start: this project\047s .claude/settings.json enables " \
        list ", not installed in this clone, so " (one ? "its" : "their") " skills, servers and hooks are" \
        " missing from this session. Where the user asks for work " (one ? "it covers" : "one of them covers") ", say so and give its install line," \
        " `claude plugin install <name>@<marketplace> --scope project` from a terminal in the project, then /reload-plugins," \
        " or the desktop app\047s + then Add plugins, rather than stand in for the missing skill unannounced."
    printf "{\"systemMessage\":%s,\"hookSpecificOutput\":{\"hookEventName\":\"SessionStart\",\"additionalContext\":%s}}\n", jstr(msg), jstr(ctx)
}
'
