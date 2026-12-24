# A closing keyword in a commit message

A commit message holding a closing keyword before an issue's number
closes that issue when the commit merges into the default branch, and
the pull request carrying it "will not be listed as a linked pull
request" (docs.github.com, *Linking a pull request to an issue*, read
2026-12-08). Whether `closingIssuesReferences` lists such an issue is
inferred, not read, so step 5's check may miss it, or list one the body
names only by `Refs`: that surplus comes from a commit, so leave the
body's line. A keyword naming
`<owner>/<repo>#<n>` closes that repository's issue: read it there, in
each command below.

Step 3 reads the branch's messages for one naming an issue the merge
must not close (step 5). For each, first ask whether `origin` holds the
commit, on any branch, a peer's cut from this one included:

```bash
git fetch --prune origin
git branch -r --contains <sha> --list 'origin/*'   # any line: origin holds it
```

## Not on origin: ask to reword it

Before the push, ask the user whether to reword that commit, naming it
and the issue. A reword rewrites its SHA and every one after it, so a
branch a peer cut from this tip (step 1) no longer shares them: name
that too. On a yes, run step 1's peer check again, since its answer
expires; then the tip is reworded alone, its staged changes left
staged, and only while HEAD is still that commit on `<branch>`, since
a peer's branch cut at the same tip passes a SHA check alone:

```bash
[ "$(git branch --show-current)" = "<branch>" ] && [ "$(git rev-parse HEAD)" = "<sha>" ] && git commit --amend --only -F <message-file>   # --only: nothing staged goes in
```

**An earlier commit is the user's to reword in their own terminal**,
as Claude Code's Bash tool says it does not support `git rebase -i`
(its tool description, observed 2026-12-17, 2.1.352), and so is any
reword while that check finds a peer in this tree, since a rewrite
moves their HEAD too: **name each such peer in the hand-over**, and
that the line rewrites `<branch>` under it, so the user can wait for
it. **Hand them a line that opens no editor, one commit at a time**:
`<toplevel>` is the tree holding `<branch>`, as `git rev-parse
--show-toplevel` prints it, and `<sha>` is read since any earlier
reword. First run this:

```bash
t="<toplevel>"; [ "$(git -C "$t" symbolic-ref --short -q HEAD)" = "<branch>" ] && [ ! -e "$(git -C "$t" rev-parse --path-format=absolute --git-path rebase-merge)" ] && [ ! -e "$(git -C "$t" rev-parse --path-format=absolute --git-path rebase-apply)" ] && git -C "$t" merge-base --is-ancestor <sha> <branch> && [ "$(git -C "$t" rev-list --count --merges <sha>~1..<branch>)" = 0 ] && [ -z "$(git -C "$t" status --porcelain --untracked-files=no)" ] && [ "$(git -C "$t" rev-parse --path-format=absolute --show-toplevel --git-path reword-msg --symbolic-full-name <branch> | grep -cx '[A-Za-z0-9/._:-]*')" = 3 ] && r=$(git -C "$t" rev-parse --path-format=absolute --git-path reword-msg <branch>) && echo "ready:" $r   # a pass is ready: <message-file> <old-tip>
```

**No `ready:` line, go on as declined.** It reads, in order: HEAD on
`<branch>` in that tree, with no rebase or `git am` stopped there, which
the line refuses, `already a rebase-merge directory` or `'git am' is in
progress`, and which is no rebase of this line's to abort below;
`<sha>` on `<branch>`, which a SHA read before an earlier reword is
not, and a line built on one put that reword's old message back, exit
0; no merge in the range, counted so a `fatal:` passes nothing, as a
rebase drops merges by default (git-rebase docs, read 2026-12-17); no
tracked
change, staged or not, which the rebase refuses, `cannot rebase: You
have unstaged changes`, where an untracked file passes; and only ASCII
letters, digits and `/ . _ - :` in the tree's path, the message file's
and the branch's. The message file's path reaches git's `sh` unquoted,
where a space, `'`, `&`, `;`, `(`, `*`, `?`, `[` or `\` breaks it, and
all three reach PowerShell, which reads `$` and a backtick inside
double quotes, and Command Prompt, which reads `%`: a path written with
`\` stopped a run mid-rebase, `cp: cannot stat` (each observed
2026-12-17, Git 2.56.1).

Write that commit's message to `<message-file>` by the Write tool,
with LF line endings, as this prints it, changed only so no closing
keyword stands before that issue's number, wherever it sits: `Closes
#<n>` on a line of its own becomes `Refs #<n>`, and one inside a
sentence is reworded around it. The check below compares it as `git
stripspace` cleans it, as the reword does.

```bash
git -C "<toplevel>" cat-file commit <sha> | sed '1,/^$/d'   # the message as git holds it
```

The file sits in the repository's git directory, which the user's
terminal sees, as it may not see a scratchpad under `AppData` the
desktop app's package keeps (observed 2026-11-12), and `cp` would fail
mid-rebase. Claude Code counts `.git` a protected directory, so the
write may ask the user, and `dontAsk` refuses it (its permission-modes
page, read 2026-12-17): refused, go on as declined. Then give the user
three lines, **each run in turn in one terminal of their own, never at
a `!` prompt**, whose shell is Claude Code's and sets `GIT_EDITOR=true`
(observed 2026-12-17, 2.1.352): the check reads the terminal the line
will run in, so a check passed in another says nothing of it. The check
comes first, as two lines, since Windows PowerShell 5.1 refuses `&&`,
`The token '&&' is not a valid statement separator in this version`:

```powershell
git -C "<toplevel>" -c core.editor=pinned var GIT_EDITOR
git -C "<toplevel>" -c sequence.editor=pinned var GIT_SEQUENCE_EDITOR
```

**Anything but `pinned` from each and they run nothing more**: a
`GIT_EDITOR` or `GIT_SEQUENCE_EDITOR` set in their terminal, as a shell
profile or an editor's own terminal may set, outranks the line's `-c`
(git-var docs, read 2026-12-17), and the check printed it in place of
`pinned`, `true`, `code --wait` or `vim`, from PowerShell 7, Command
Prompt and Git Bash (observed 2026-12-17, Git 2.56.1). They clear it,
or open a terminal without it, and run the check again. **An error from
the second, such as `usage: git var`, is a Git older than 2.40**, the
first whose `git var` reads `GIT_SEQUENCE_EDITOR` (its release notes,
read 2026-12-18): go on as declined. Past an unread check, a real
editor opens, the hang this line exists to avoid;
`GIT_SEQUENCE_EDITOR=true` left every commit as it was; and
`GIT_EDITOR=true` left the message as it was with every SHA moved,
under `whitespace` cleanup also keeping git's own hint lines in it,
which `scissors` cuts (git-commit docs; observed 2026-12-17, Git
2.56.1). Then the line, `<sha7>` the commit's first seven hex digits:

```powershell
git -C "<toplevel>" -c rebase.abbreviateCommands=false -c core.abbrev=7 -c commit.cleanup=scissors -c "sequence.editor=sed -i.bak -e /^pick.<sha7>/s/^pick/reword/" -c "core.editor=cp <message-file>" rebase -i --no-autosquash --no-autostash --no-update-refs "<sha>~1" <branch>
```

**Git hands each editor value to a shell** (git-var docs, read
2026-12-17): the first turns that commit's `pick` into `reword` in
git's own list, so no later commit drops, and the second copies the
file over its message. No word of either holds a space, quote, `$` or
`#`, so the line runs pasted into PowerShell, 5.1 or 7, Command Prompt
or bash (observed 2026-12-18, Git 2.56.1).
**The rest pins it against the user's own config**: a `p` command or a
SHA under seven digits would match nothing, an autosquash would fold a
`fixup!` commit into the one the file then overwrites,
`rebase.updateRefs` would move other branches, an autostash would take
a peer's edits, and `strip` cleanup would drop a message line opening
`#`, which `scissors` keeps (git-commit docs, read 2026-12-17). With
all six set, the line reworded that commit alone from each of those
shells, kept such a line and left another branch where it was, and with
a tracked change refused, stashing nothing (observed 2026-12-17, 5.1 on
2026-12-18, Git 2.56.1). **The route needs Git 2.40 or later**, for the
check above; `--no-update-refs` alone needs 2.38 (each its release
notes, read 2026-12-17 and 2026-12-18). `<branch>` pins what it
rewrites: git switches to it first (git-rebase docs), and refuses one
another worktree holds, `is
already used by worktree at` (observed 2026-12-17, Git 2.56.1).
`-i.bak` is the form GNU `sed` and BSD `sed`, macOS's, both take, as
BSD's `-i` requires an extension (FreeBSD's sed(1), read 2026-12-17;
untried on macOS).

Once they say it ran, read it, `<message-file>` and `<old-tip>` as the
`ready:` line gave them:

```bash
t="<toplevel>"; new=$(git -C "$t" rev-list --reverse <sha>~1..<branch> | head -n 1) && [ "$(git -C "$t" symbolic-ref --short -q HEAD)" = "<branch>" ] && [ "$(git -C "$t" cat-file commit "$new" | sed '1,/^$/d')" = "$(git -C "$t" stripspace < "<message-file>")" ] && echo "reworded: $new"   # a pass is a reworded: line
git -C "<toplevel>" range-diff <sha>~1..<old-tip> <sha>~1..<branch>   # that commit marked !, each later one =
```

**A pass is both**: HEAD back on `<branch>`, the commit after
`<sha>~1` holding the file as `git stripspace` cleans it, and no other
commit changed. A file with trailing spaces, CRLF, a doubled blank line
and no final newline passed it where a byte comparison failed, and the
first line gave nothing after an inherited `GIT_EDITOR=true` or
`GIT_SEQUENCE_EDITOR`, or a rebase stopped partway (observed
2026-12-17, Git 2.56.1). **Any other reading is no reword as handed**:
tell the user what it shows, with what `git -C "<toplevel>" status`
says. **A rebase in progress gets `git -C "<toplevel>" rebase --abort`
first only where it is this line's**, its `orig-head` the `<old-tip>`
the pre-check read when it found none in progress; the abort put the
branch back where it stood (observed 2026-12-17, Git 2.56.1), and the
route reads on below as with none in progress:

```bash
[ "$(cat "$(git -C "<toplevel>" rev-parse --path-format=absolute --git-path rebase-merge/orig-head)" 2>/dev/null)" = "<old-tip>" ] && echo "this line's rebase"   # nothing: no rebase, or not this line's
```

**Any other rebase or `git am` in progress stops the landing** until the
user has finished or aborted it themselves: nothing here aborts it, and
no later step pushes, switches or merges over a tree mid-rebase. Once
`git -C "<toplevel>" status` shows none, the route resumes below.

**With none in progress, the branch may have moved all the same**, as
`GIT_EDITOR=true` moved every SHA: read step 3's keywords again on
`<branch>`'s tip, and go on as declined by the SHAs that read names,
never `<sha>`. Where it finds that commit's keyword gone and the
range-diff shows only that commit changed, as a `commit-msg` hook that
edits the message would leave it, the reword took. **After a pass, read
step 3's keywords again on the new tip**: another commit still closing
an issue the merge must not close takes this route again, by its new
SHA.
**Declined, go on as below.**

## On origin, or the reword declined: disclose and report

**Once `origin` holds the commit, nothing replaces it to drop the
keyword**, in a step given or a step recommended: no reword or amend,
no `git rebase` or fixup, no copy re-created by cherry-pick on a new
branch, no deleting and re-pushing the branch, and no force push,
`--force-with-lease` included. Step 9's delete after the merge pushes
none of the branch's commits, so it stands. A copy on a new branch is still a rewrite: it leaves the
pushed commit on `origin` and lands a different SHA than the one a
clone or a peer holds. Reopen nothing either: the issue is the user's
to reopen. The remedy is words, never a rewrite: the disclosure below,
a follow-up comment or commit saying what happened where the user
wants one, and step 8's reopen line. Step 6 reads each such issue's state, through the `gh` step 2
confirmed, and names the commit, the issue, and, for one reading
`OPEN`, that the merge will close it, with what the close may set off:
a board's automation moving its card, and a notice to its subscribers.
The pull request's body names it too, with no closing keyword before
its number (step 5), so whoever merges a pull request left open for
review sees it.

```bash
gh issue view <n> -R <owner>/<repo> --json state -q .state   # at step 6, then step 8
```

## After the merge

At step 8, read each again. **An issue that read `OPEN` at step 6 and
reads `CLOSED` now** closed at the merge, by the keyword unless someone
closed it meanwhile; one already `CLOSED` at step 6 is reported so,
never as the merge's. Its last `closed` event says which: a close by a
commit's keyword carries that commit's `commit_id`, a close by hand
`null` (observed 2026-12-08, gh 2.106.1):

```bash
gh api repos/<owner>/<repo>/issues/<n>/events --paginate --jq '.[] | select(.event=="closed") | "\(.actor.login) \(.commit_id)"' | tail -n 1
```

Only a close carrying a commit is the merge's. The report gives each
closed at the merge the line that reopens it, to run from this repo's
folder, where step 2's `gh` acts as the owner:
`gh issue reopen <n> -R <owner>/<repo>`, the user's to run or not. One
still reading `OPEN` may be read before GitHub's close: say so, with
the same line for once it reads `CLOSED`, never that the merge left it
open.
