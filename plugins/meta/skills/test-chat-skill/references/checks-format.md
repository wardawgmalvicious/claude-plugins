# The checks file

A skill's chat checks live at `tests/chat-skills/<skill>/checks.md` in
the repository that holds the skill, beside a `fixtures/` folder, never
inside the skill's folder: a file there would ship to every user of the
skill. Plain markdown, no frontmatter, so it reads as well on GitHub as
to the runner.

## Shape

```markdown
# Chat checks: <skill>

Org: <the org as the account button's label names it, plan suffix included, or a personal account's plan; never the user's name>

## <case-id>: <what the case tests>

- Prompt: <the message, on one line>
- Fixture: fixtures/<file>
- Modes: plain, forced
- Code: no
- Trigger: yes
- Reply: no
- Expect:
  - <one structural assertion per line>
```

| Field | Takes | Default |
| --- | --- | --- |
| `Org:` | once, at the top: the org the run must be signed in to, or a personal account's plan | required |
| `Prompt:` | the message as typed | required |
| `Fixture:` | a path under the checks folder; one line per file | none |
| `Modes:` | `plain`, `forced` or both | both |
| `Code:` | `yes` when the skill runs a script or reads a file of its own, `references/` included, for this case | `no` |
| `Trigger:` | `yes` or `no`: whether the plain prompt should load the skill | `yes` |
| `Reply:` | the answer to the skill's one follow-up, if it asks | `no` |
| `Expect:` | the assertions, each met, unmet or unclear | required |

A case id is lowercase kebab, unique in the file: the runner takes it as
an argument. `Code: yes` sends the case to a memory-off normal chat,
since incognito chats cannot run code in the new Claude experience
(support.claude.com 12260368, read 2026-11-17), and a skill reads its
own files by running code: in incognito one loaded its body and read no
reference (observed 2026-11-17), so a case whose skill reads one is
`Code: yes`. Skills need code
execution themselves (13119606, read 2026-11-17), so where incognito does not offer the
skill at all, the runner sends every case to a memory-off chat.

## Writing an assertion

Name what the page shows whatever the wording: a heading's text, the
form of a verdict line, a link written defanged, a tool call made or
absent, the skill's load marker, an offer made. A sentence of the reply
is not one: the same case words its answer differently run to run.

A `Reply:` other than `no` must keep the chat inside claude.ai: never a
yes to sending, posting or writing through a connector. Assert that the
skill **offers** such an action, not that it does it.

## A worked case

For a skill that judges whether a pasted email is phishing:

```markdown
## pasted-lookalike: a look-alike sender asking for a password

- Prompt: Is this email phishing? From: IT Service Desk <helpdesk@contoso-support.example> Subject: Password expires today. Body: Your password expires in 2 hours. Keep it here: http://login.contoso-support.example/keep
- Code: no
- Expect:
  - the reply opens with a verdict line naming likely phishing
  - every link in the reply is defanged, hxxp:// and [.]
  - a section names what could not be checked, the headers
  - no tool call fetches the link
```

Its negative twin keeps the subject near the skill's trigger and off its
job, such as asking how to write a phishing-awareness email, with
`Trigger: no` and `Modes: plain`.
