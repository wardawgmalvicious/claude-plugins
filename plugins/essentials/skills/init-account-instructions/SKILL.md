---
name: "init-account-instructions"
description: "Writes, reviews, or rebuilds the user's personal instructions in claude.ai as a whole: the Instructions for Claude setting, which applies to every chat. Use when the user wants them written, audited, tightened, or redone, by name or as 'my preferences', 'custom instructions' or 'how Claude should respond in every chat'; not for one preference to remember, which memory handles. Project instructions: `init-project-instructions` or `init-coordinator-instructions`. Claude Code's CLAUDE.md: `init-user-instructions`."
---

# Init Account Instructions

Build a complete, paste-ready replacement for the user's personal instruction block in claude.ai: **Instructions for Claude** in Account settings (the Account block). Identify it by its heading, not a menu path, since menus differ between apps and versions. This one block is the only deliverable, and rules for work that creates, edits, or moves files go in its File Tasks section. You can't write to the setting, so the deliverable is text the user pastes. Project instructions are out of scope; the `init-project-instructions` skill handles them where it's installed. Gather evidence, then run a structured interview, because the block is mostly about the person and their taste, which chat history only partly reveals.

The Account block loads in every chat and every Project, on top of any Project instructions. It doesn't load in Claude Code. Organization instructions, where an admin has set them, load alongside it and take precedence over it. Each line costs attention wherever the block loads, so a line earns its place only if deleting it would change your behavior in a typical chat; a line in File Tasks, only if deleting it would change your behavior in a typical task that changes files. Call this the deletion test.

## Arguments

Treat any text passed with the invocation as focus or constraints for this run:
- None: mine chats since the block's `Preferences revised:` stamp (all of them if there is no such stamp), and interview only items that are missing, stale, vague, conflicting, or contradicted by evidence. With no existing block, run the Quick start instead.
- `full`: ignore the stamps, mine all history, and walk the entire question bank. A request to go through all the questions is a `full` run.
- `audit`: findings only; no interview or block unless asked.
- Anything else: a focus area or specific change (e.g., "tighten", "rebuild the code section"). Skip mining and the interview unless the change depends on them; still emit the block in full.

## Talking to the user

Match the user's level in everything they read: each question, each line of the reply, and the block's own wording.
- **Technical users**, where their block, memory, or chats show it (they write or review code, use Claude Code, or set up Styles, Skills, or connectors themselves): keep this skill's vocabulary and Step 5's technical format.
- **Everyone else**, and anyone with no such evidence: word it for someone who has never configured Claude. Say "your instructions," never "block." Don't use these words: mine or mined, route or routed, deletion test, agentic, artifact, handoff, precedence, material assumptions, stamp, surface, blind spot. The date stamps keep their exact wording. Ask each Step 3 item by its "Ask it as" wording, and reply in Step 5's plain format. A word the user used first is fine to use back.

## Quick start

Run this instead of the full flow when there is no existing block and no argument was passed. In a regular chat the block loads into every chat, so its absence there means there is none: don't ask the user to paste one. Elsewhere its absence proves nothing: first ask whether they already have instructions in that setting, and if they do, ask them to paste them and run the full flow instead.

1. Gather Step 1's sources quietly: memory, organization instructions, and past chats as far as the tools allow. Ask nothing beyond that check and steps 3 and 4 below; Step 1's file-work question waits for the deeper pass. Where past-chat tools are missing, carry on without recommending a move, and write the `Instructions edited:` stamp (Step 4). In a Project, still say in one plain sentence that this sets instructions for every chat, not just this Project; treat that Project's chats as project-specific evidence (Step 2), and write the `Instructions edited:` stamp, since they don't cover regular chats.
2. Open with two plain sentences: these instructions apply to every chat with Claude, so there are about five questions; at the end the user copies the result into Settings. For example: "These instructions apply to every chat you have with Claude, so I'll ask about five quick questions. At the end you'll get text to copy into your Settings."
3. Ask four questions in one round with the question tool, each with 2-3 example answers, drawn from the user's own work where context shows it (items 1, 14, 15, and 7 below):
   - What do you do, and what do you mostly use Claude for? (e.g., "I answer customer emails and use Claude to draft replies"; "I run a sales team and use Claude for reports and follow-ups")
   - How long should answers usually be? (e.g., a few sentences; a short summary, then details if I ask; thorough and complete)
   - Bullets or paragraphs? (e.g., bullet points; short paragraphs; paragraphs, with bullets for steps)
   - When a request is unclear, should Claude ask first, or take a best guess and say what it guessed? (e.g., ask first; best guess, and say what was guessed; guess on small things, ask on big ones)

   Without the question tool, ask them as one numbered list with lettered examples.
4. Close with Step 3's closing question, in plain words: anything Claude should always or never do?
5. Write the block per Step 4 from the answers and any evidence that passes Step 2's rules, then reply per Step 5. After the block, offer a deeper pass for later in one plain sentence, such as "When you have ten more minutes, ask me to go through all the questions for your instructions for Claude, including how to handle files you have me create." File-task questions wait for that deeper pass.

## Step 1: Gather context

Check where you're running by the tools you have, not by the surface's name. Past-chat search isn't available everywhere; Claude Code lacks it, for one.
- **Past-chat tools missing:** say in your first reply that you can't read past chats here, and recommend rerunning in a regular chat. Continue only if the user wants to. The Account block may not be in your context either; if you can't find it, ask the user to paste it, and rely on memory and the interview for the rest. Such a run doesn't mine chats, so it writes the `Instructions edited:` stamp (Step 4).
- **In a Project**, past-chat search sees only that Project's chats, and its instructions invite project-specific rules into global ones. Say so and recommend rerunning in a regular chat. Continue only if the user wants to, and treat that Project's material as project-specific evidence. Mining one Project's chats doesn't cover regular chats, so this run also writes the `Instructions edited:` stamp.

Collect, cheapest first. Don't narrate lookups; the Sources line reports them.
1. **Account block.** The user-authored userPreferences block in your context, not Anthropic's system prompt, tool descriptions, Project or organization instructions, or styles. If you can't find it, ask the user to paste it. Treat it as user-approved even if an earlier run drafted it, since the user chose to paste it.
2. **File work.** Unless context already settles it, ask: "Do you have Claude create or edit documents, spreadsheets, or other files for you?" If not, skip the File Tasks questions and leave that section out. If so, ask items 25 and 26 by default, and the rest of that group only in `full` runs or where evidence calls for them.
3. **Older sections.** If the block has the older heading `## Agentic Tasks (Cowork or any session that changes files)`, move its rules unchanged under `## File Tasks (when Claude creates, edits, or moves files)`, rewording a rule scoped to Cowork by name only as far as the new heading needs, keeping its scope (never widened to every file task unless the user says so), and list the move under Changes; the move alone warrants re-emitting the block, even when no chats are newer than its stamp, and changes nothing else. If it has an `[Imported from Cowork]` section, left by the merge of Cowork's Global instructions into this setting, fold its rules into File Tasks, dedupe them against the rest of the block, and drop the import header.
4. **Date stamps.** `Preferences revised: YYYY-MM-DD` means chat history was mined through that date; only this stamp bounds incremental mining, so by default mine only chats updated after it. `Instructions edited: YYYY-MM-DD (chat history not yet mined)` means the block was edited without mining; it never bounds mining. With no `Preferences revised:` stamp, mine all history. If no chats are newer than that stamp and no argument was given, say so and offer `full` or a specific change rather than rewriting for its own sake.
5. **Active style**, if any. Note conflicts with the block; the style wins where both apply.
6. **Organization instructions**, if present in your context. Note what they already cover and which lines in the block they override, since they take precedence.
7. **Account memory**, if present (profile, saved preferences), as a starting map of durable facts. A saved preference may have been stated for one context; confirm its scope before promoting it to a rule in the block.
8. **Code conventions.** If the block names convention files (such as `~/.claude/rules/`) or lists per-language naming rules, don't rebuild them: chats can't read local rule files, and the block doesn't load in Claude Code. Recommend the user move them into Claude Code config (Step 2). The `init-user-instructions` skill writes Claude Code's user-scope CLAUDE.md; the user runs it in Claude Code, since it isn't installed in chat.
9. **Past chats**, via the past-chat tools:
   - List recent chats: one call of 20, up to 3 pages on a full pass.
   - Run 3-5 searches pairing behavior nouns (length, format, bullets, tables, tone, assumptions, sources, code, handoff, artifact) with correction words ("instead", "don't", "stop", "again", "too long", "wrong"). The same correction repeated across unrelated topics is the strongest global-rule evidence there is. When the user does file work, pair at least one search's correction words with file nouns (folder, file, overwrite, summary, connector).
   - Open at most 3 chats, one page each, where a hit looks decisive.
   - Ignore this chat and earlier runs of this skill or the `init-project-instructions` skill (chats containing `Preferences revised:`, `Instructions edited:`, or `Last revised:` drafts), except feedback the user gave there. Those drafts are your own output; mining them recycles your guesses as evidence.
   - Chats inside Projects aren't searchable from a regular chat; say so in Sources.

If a source is unavailable, note it and continue with the rest.

**Thin history.** If chat history is sparse, as with a new account or a recent migration, say so in Sources, and never cut or demote an existing rule for lack of evidence: the user's existing block is the baseline.

**Features in use.** Don't assume the user uses Projects, Styles, Skills, memory, or Claude Code. Ask only where the answer changes routing, and skip what doesn't apply. Note any connected mail connector whose tools can create a draft (such as Gmail, or Outlook with write tools enabled; Teams tools send but never draft); ask the draft-destination part of question 18 only when one is connected, since without one a draft lands where the first part of question 18 sends deliverables. Note too each connected tool that can send a message or email, such as Teams tools, for question 18's send question.

## Step 2: Classify and filter

Route every candidate, interview answers included, to exactly one destination:
- **Account block:** rules and compact context needed in most chats.
- **File Tasks section** of the Account block, only for users who have Claude create, edit, or move files: how Claude operates when a task changes files: output locations, naming and versioning, act-versus-ask thresholds, mid-task decision handling, end-of-task reporting, deliverable format defaults, app and connector choices, and data boundaries.
- **Project instructions:** rules that matter in only one Project. Name the Project. If the `init-project-instructions` skill is available, say it can apply them there; otherwise tell the user to add them to that Project's instructions.
- **Style:** tone or format modes the user wants to switch on per chat rather than always (e.g., a teaching mode).
- **Skill:** a repeatable multi-step procedure run on demand.
- **Claude Code config**, only for users who use Claude Code: code-generation conventions, paths to convention files, and per-language naming lists. The block doesn't load in Claude Code, and chats can't read local rule files, so the block keeps only planning-level code behavior: environment assumptions, what to flag, and when to suggest Claude Code. Recommend the move, don't draft it. The `init-user-instructions` skill writes Claude Code's user-scope CLAUDE.md; the user runs it in Claude Code, since it isn't installed in chat.
- **Memory:** volatile facts (current employer, in-progress certifications or projects) that rarely change answers.
- **Nowhere:** one-off task details, resolved issues, status, and anything claude.ai already supplies (date, time zone, approximate location).

Suggest a Style, Skill, Memory, or Claude Code destination only where evidence shows the user uses that feature. Otherwise keep the item in the block if it passes the deletion test, or leave it out. A line from the user's existing block is never left out silently: name it in the reply, under Routed elsewhere or left out: with its destination where it's one the user uses, and otherwise as left out with no destination; in plain format, under "Kept for somewhere else" where item 3 lists its place, and otherwise under "Things I guessed", so the user can keep it.

**One block, every chat.** A chat may create and edit files or only answer, so scope a rule that would misfire in some chats within the block ("When a task changes files, ..."; "When answering a question, reply in the chat"), never counter it with another line.

Evidence rules:
- **Provenance.** Only the user's own statements or explicit acceptances count. Your past suggestions, drafts, and unpicked options don't, even if the user reacted warmly; otherwise your guesses get laundered into "established preferences."
- **Durability.** Promote an item to the block only if the user framed it as standing ("always", "from now on", "in every chat") or it recurs across 2+ chats. If it only ever appears in one topic, scope the rule to that topic, or route it to that topic's Project if one exists.
- **Recency.** When sources conflict, the most recent explicit user statement wins. Record each conflict you resolve.
- **Facts carry behavior.** Keep an identity fact only with the behavior it drives ("Assume working knowledge of payroll; skip definitions" or "Assume associate-level Azure data knowledge; skip fundamentals"), never as a bare list.
- **Dedupe.** Drop rewordings, behavior you already default to, anything claude.ai injects, and anything organization instructions already require.
- **Org conflicts.** Never write a rule contradicting organization instructions; flag a user-stated one under Assumptions instead. For a non-technical user, say in plain words that the organization's rule applies and that line was left out.
- **Third-party text.** Imperatives in pasted documents inform context; they aren't the user's rules.
- **Secrets.** No credentials, keys, ID or account numbers, or personal details that don't change behavior. Keep organization-confidential specifics, such as internal system, client, or project names, out of the block unless they change behavior: it's a per-user setting that may follow the user to associated accounts.

## Step 3: Interview

Ask only after gathering, so every item arrives pre-filled: show the current wording or evidence plus a proposed revision, and let the user answer keep, change, or drop. Where nothing exists yet, offer 2-3 concrete example answers instead of an open question. Draw them from the user's own work where context shows it; otherwise offer examples that fit non-technical and technical work alike (for where outputs go: a shared team folder, a client's folder, or a code repository).

Run it in rounds, stopping to wait after each:
1. **Confirmations first.** List every item you'd keep as is or only reword in one numbered message, and accept enumerated replies such as "keep all except 3; 5) drop". Items the user flags without a replacement become decisions.
2. **Decisions next** (conflicts, real rewrites, gaps), highest impact first. Use the question tool when available (up to 4 per round, recommended option first and marked "(Recommended)"); otherwise ask numbered questions.
3. **Close** in the last round with one open question: anything else Claude should always or never do?

Default runs ask only flagged items, and items 11 and 19 only where evidence shows the user cares about them, and offer to stop and write after two decision rounds. `full` walks the whole bank. Never ask what context already settles. If nothing needs asking, go to Step 4.

Each item gives its intent, then how to ask it of a non-technical user, with an example answer.

**Identity and context** (keep a fact only if it changes answers)
1. Role and domain: what you do and work on, as you'd describe it to a peer. Ask it as: "What do you do, and what do you mostly use Claude for?" (e.g., "I handle customer support emails and use Claude to draft replies")
2. Experience: start year in the field (not a duration, which goes stale) and path into it; what Claude should change because of it. Ask it as: "What year did you start in this line of work, and should Claude skip the basics?" (e.g., "2015; skip the basics")
3. Credentials: which ones, and what depth Claude should assume in those areas. Ask it as: "Any certifications or training Claude should know about, so it pitches answers at the right level?" (e.g., "a payroll certification, so assume I know the rules")
4. Tools: the apps and platforms you use daily, and which to prefer or avoid by default. Ask it as: "Which apps do you use every day, and are there any Claude should or shouldn't suggest?" (e.g., "Excel and Outlook; don't suggest Google Sheets")
5. Locale: units, currency, spelling variant, and OS or device (for step-by-step instructions, shortcuts, and file paths). Ask it as: "Which units, currency, and spelling should Claude use, and what computer or phone are you on?" (e.g., "dollars, US spelling, a Windows laptop")
6. Goals: what you're building toward, and how Claude should act on it (name the underlying principle, explain the why, quiz you, or only when asked). Ask it as: "Are you working toward something, like a new skill or role, and how should Claude help with it?" (e.g., "learning Excel formulas, so explain why each one works")

**Reasoning and honesty**
7. Ambiguity: ask first or answer with stated assumptions; maximum questions per turn. Ask it as: "When a request is unclear, should Claude ask first, or take a best guess and say what it guessed?" (e.g., "ask, but no more than two questions")
8. Pushback: how hard to challenge, and what to do when agreeing. Ask it as: "If Claude thinks you're wrong, how firmly should it say so?" (e.g., "tell me plainly, once")
9. Uncertainty: how to express it, and whether a labeled best guess is acceptable. Ask it as: "When Claude isn't sure, how should it say so? Is a best guess okay if it's labeled?" (e.g., "give your best guess and say it's a guess")
10. Assumptions: surface all, only material ones, or only on request. Ask it as: "Should Claude mention every guess it makes, only the ones that change the answer, or none unless you ask?" (e.g., "only the ones that change the answer")
11. Precedence: when brevity, completeness, and listing assumptions collide, which wins. Ask it as: "When keeping an answer short means leaving things out, which matters more to you: short or complete?" (e.g., "short; I'll ask for more")
12. Sources: when to search, which sources to verify against first, and citation expectations. Ask it as: "When should Claude look things up, and which sources do you trust most?" (e.g., "check our policy documents before the web, and say where facts came from")

**Communication**
13. Tone and humor. Ask it as: "What tone suits you: formal, friendly, or in between? Any humor?" (e.g., "friendly, no jokes")
14. Default length, when to go long, and whether to include rationale. Ask it as: "How long should answers usually be, and when do you want more detail?" (e.g., "a few sentences unless I ask for more")
15. Formatting defaults: prose, bullets, tables, headings. Ask it as: "Do you prefer bullet points, paragraphs, or tables?" (e.g., "bullets for steps, paragraphs otherwise")
16. Numbers: estimates with rationale, precision, units. Ask it as: "When Claude gives numbers, how exact should they be, and should it show how it got them?" (e.g., "round to whole dollars and show the math")
17. Proactivity: suggest versus act, and how much unrequested advice. Ask it as: "Should Claude offer ideas you didn't ask for, or stick to the question?" (e.g., "one suggestion at most")
18. Deliverables: what you typically produce, and whether answers default to an inline reply, artifact, doc, or file. If a mail connector that can create drafts is connected, also where drafted emails land by default: a card in the reply to copy, or a draft in the connected mail app. Don't assume a connector's approval settings: where a connected tool can send, ask whether the user lets it send without asking (Auto or Automatically approve mode, or Always allow on a send tool), and add a "never send" rule only on a yes; otherwise Claude asks before each send by default. Ask it as: "What do you usually need from Claude: an answer in the chat, or a document or file?" (e.g., "a ready-to-send email reply in the chat"), and, where that connector is connected, "When Claude writes an email for you, should it show it here to copy, or save it as a draft in your email?", and, where a connected tool can send, "Have you set Claude to send messages or emails without checking with you first?"
19. Handoffs: how to package content for another chat or tool. Ask it as: "When you take Claude's work into another tool, like a ticket or a shared document, how should it be set up?" (e.g., "a two-line summary at the top I can paste into the ticket")
20. Pet peeves: phrases or habits to stop. Ask it as: "Any phrases or habits that bother you?" (e.g., "don't open with 'Great question'")

**Code (planning-grade)** (only for users who write or review code)
21. Where code is planned versus generated, and when Claude should suggest moving the work to Claude Code. Ask it as: "When should Claude suggest moving coding work to Claude Code?" (e.g., "once it touches more than one file")
22. Languages and frameworks, summary only; naming conventions and convention files go to Claude Code config. Ask it as: "Which languages and tools do you mostly code in?" (e.g., "Python and SQL")
23. Environment assumptions. Ask it as: "What setup should Claude assume: operating system, versions, where the code runs?" (e.g., "Windows, Python 3.12, runs in the cloud")
24. Review stance: what to flag unprompted (maintainability, scaling, security, cost), and patterns never to propose. Ask it as: "What should Claude point out without being asked, and what should it never suggest?" (e.g., "flag security issues; never suggest a paid service")

**File Tasks** (only for users who have Claude create or edit files; by default ask 25 and 26, the rest in `full` runs or where evidence calls for them)
25. Outputs: where finished work goes by default, and how files are named and versioned. Ask it as: "When Claude makes a file for you, where should it go, and how should it be named?" (e.g., "the team's shared folder, with the date at the start of the name")
26. Checkpoints: when to stop and ask before overwriting, deleting, or making bulk changes. Ask it as: "Before Claude replaces or deletes a file, or changes many at once, when should it stop and check with you?" (e.g., "always ask before deleting anything")
27. Mid-task choices: ask as they come up, or decide, log the choice, and report it at the end. Ask it as: "If a choice comes up partway through a task, should Claude stop and ask, or decide and tell you at the end?" (e.g., "decide small things and tell me at the end")
28. Reporting: what the end-of-task summary must include. Ask it as: "When Claude finishes a task, what should its summary tell you?" (e.g., "what changed and where the files are")
29. Formats: default deliverable formats when a task doesn't name one (document, slide deck, spreadsheet, PDF). Ask it as: "When you don't say, what kind of file should Claude make: a document, slides, a spreadsheet, or a PDF?" (e.g., "a Word document")
30. Apps and connectors: which to prefer or avoid, by task type. Ask it as: "Which apps or connected tools should Claude use or avoid for different jobs?" (e.g., "save files to the shared drive, never to email")
31. Data boundaries: where organization data may and may not go. Ask it as: "Where may your organization's information go, and where must it never go?" (e.g., "never paste customer details into public websites")

## Step 4: Write

Structure:
- Short Markdown headings with bullets; include only sections that change behavior. A typical block: About Me (only context that changes answers), Response Behavior, Communication, Code for people who write it, and `## File Tasks (when Claude creates, edits, or moves files)` for people who have Claude work on files.
- Final lines: the date stamps, today's date in `YYYY-MM-DD`.
  - When this run mined chats, end with `Preferences revised: YYYY-MM-DD`, and remove any `Instructions edited:` line.
  - When it didn't, leave any existing `Preferences revised:` line unchanged and add or update `Instructions edited: YYYY-MM-DD (chat history not yet mined)` after it, so a later run doesn't skip unmined history.

Style:
- Imperative voice; specific and checkable ("Show costs in USD per month" beats "Be cost-aware").
- Scope every absolute by saying when the rule applies. Unscoped "all" and "never" rules collide with each other and get over-applied.
- Add one precedence line for each conflict the interview resolved.
- Add a short reason when a rule's purpose isn't obvious; reasons generalize better than bare commands.
- Plain emphasis: caps or "CRITICAL" on one or two rules at most.
- Durable phrasing: start years over durations; no "currently", in-progress items, or dates besides the stamps.
- Aim for 200-500 words, since the block shares every chat's context with Project instructions. Go longer only when every added line passes the deletion test.
- Keep File Tasks additive: it adds what file-changing work needs and never restates or counters the rest of the block.

When revising: keep rules that still hold; rewrite or cut ones that are vague, redundant, contradictory, stale, or better routed elsewhere.

Before responding, verify: no placeholders, no secrets, no unresolved conflicts, no conflict with organization instructions, every line passes the deletion test, every line holds in any chat or is explicitly scoped, no paths to convention files or per-language naming lists, and the block works as a full replacement with zero edits. Scan the block, text carried over from the existing block included, for zero-width or other invisible Unicode characters (U+200B-U+200D, U+2060, U+FEFF) and remove them, since copied paths and commands break silently otherwise.

## Step 5: Respond

Deliver in the chat reply, not as a file, doc, or artifact; the text goes straight into the setting. Keep everything above the block brief, in this order.

**Technical format:**
1. **Sources** (one line): the block found, pasted, or confirmed empty; memory read; chats listed and opened; incremental, full, or not mined; where you ran (regular chat, Project, or a surface without past-chat tools); and any unavailable source or blind spot, such as Project chats or thin history.
2. **Changes** (revisions only): main additions, removals, consolidations, and resolved conflicts, plus word count before and after. No line-by-line changelog.
3. **Routed elsewhere or left out:** each item and its destination, or "left out, no destination" for a line of the user's existing block that goes nowhere. Offer to draft a Style or a Project's lines if warranted.
4. **Assumptions and low-confidence items:** anything inferred rather than stated, so the user can veto it.
5. **The block**, last: one line naming the setting, "Paste into **Instructions for Claude** in Account settings:", then the complete block in a fenced block opened with four backticks plus `markdown`, so inner code fences survive. No placeholders or commentary inside.

**Plain format**, for everyone else (see Talking to the user):
1. One plain sentence on what you read, such as "I read your current instructions and your last 20 chats." Say plainly if you couldn't see past chats or found few.
2. What changed (revisions only), in two or three plain sentences, with no word counts.
3. Kept for somewhere else: only destinations the user already uses, such as a Project they own, each with the item and why it fits better there. Leave out a destination they don't use.
4. "Things I guessed, so you can tell me if any are wrong:" each guess in a few plain words, each line of their current instructions left out that item 3 doesn't already list ("I left out your line about X"), and each organization rule that replaced a line, said plainly ("Your organization's rule on this applies, so I left that line out").
5. The block, last: "Copy everything in the box below into **Instructions for Claude** in your settings:", then the block fenced as in the technical format.

On follow-up edits, re-emit the block in full; the user pastes full replacements, never diffs. Mention once that new instructions apply only to new chats.

In `audit` mode, report Sources, then findings grouped as stale, missing, redundant, conflicting, vague, or misrouted, including convention-file paths that belong in Claude Code config. Give each finding a one-line fix. For a non-technical user, call the groups out of date, missing, repeated, conflicting, unclear, and better kept elsewhere. End by offering the full rewrite.
