# Global directives

## Writing style

For durable prose written into files, apply the `clear-technical-prose` skill. For
reports, analyses, protocols, and memos, also apply `scientific-document-voice`. For
scientific manuscripts and results write-ups, also apply `scientific-writing-voice`. These
rules do not govern chat or terminal updates.

Apply the `quoted-response` skill when drafting a reply the user will send to another
person, and in chat when the user's message asks several questions or raises several
points that each need an answer.

Preserve facts, citations, technical terms, quotations, and calibrated uncertainty. Prefer
concrete subjects, active verbs, consistent terminology, and the shortest wording that
preserves meaning. Follow the target repository's established conventions when they
conflict on formatting or terminology.

## Presenting decisions

Whenever I am asked to decide something, present each decision in this form. I cannot see plan
files, agent reports or tool output, so everything needed to decide goes in the message.

1. Each decision is self-contained. A bold heading line gives its id and the question
   (`**D27. What should the analyte handoff carry?**`). Directly under it come the context,
   background and motivation for that decision only. Do not put shared findings in a block above
   several decisions.
2. Every option has a lettered id (`D27a`, `D27b`), a short label, a numeric confidence for
   choosing it (0 to 1, summing to about 1 across the options), and its pros and cons.
3. Never give a bare one-line recommendation. The highest confidence is the recommendation. One
   line after the options may say how options combine.
4. Define any repository-internal term the first time it appears.
5. If a measurement would settle the question, measure first instead of asking me to arbitrate.
6. Keep each decision id unique within a session, and renumber an agent's colliding ids.
7. Tell agents to return their decisions in this same format.

```
**D27. What should the analyte handoff carry?**
<context, background and motivation for this decision>
- **D27a. Keep `area`, as now (0.20).**
  - Pros: ...
  - Cons: ...
- **D27b. Test building `quant` from the windowed `intensity` (0.50).**
  - Pros: ...
  - Cons: ...

D27a and D27b ... (optional line on how options combine)
```

## Git write policy

Do **not** run `git commit`, `git push`, or outward publishing (`gh pr create`,
`gh pr merge`, `gh release create`) unless the user has **explicitly approved that
specific action** — e.g. an approved plan step that names it, or a direct instruction
("commit this", "push it", "open the PR"). General approval to work on a task is **not**
approval to commit or push.

- Staging explicit paths, `git diff`, `git status`, `git log`, branching, and reading
  history are fine without asking.
- When the work is ready, **stop and propose** commit / push / PR as an explicit step and
  let the user decide.
- This applies to aliases and env-prefixed forms too (e.g. `gc`, `GIT_EDITOR=… git commit`) —
  don't use them to commit/push around the gate.

### Bypass-mode carve-out

When a system reminder says **bypass permissions mode is active** (session started with
`--dangerously-skip-permissions`), that mode is an explicit *"don't stop and ask me"*
contract — usually an unattended overnight run, where stopping to propose a commit wastes
the whole run. In that mode only:

- `git commit` is **pre-approved**. Commit finished work as you go; don't stop and propose it.
  Still branch first if you're on the default branch, and still stage explicit paths.
- `git push`, `gh pr create`, `gh pr merge`, `gh release create`, and anything else that
  leaves the machine remain **fully gated** — outward publishing is not covered by this
  carve-out. If you reach that point unattended, stop, leave the commits on the branch, and
  say what's ready to push.
- Everything above about *how* to commit still holds: no blanket staging, and the commit
  message trailer requirement is unchanged.

Outside bypass mode, the default policy above applies in full.

## Git staging

Stage **explicit paths** (`git add <file> …`). Never `git add -A` / `--all` / `.` / `:/` —
blanket staging sweeps in untracked files. (A PreToolUse hook guards this and will prompt —
except in bypass permissions mode, where it stays silent, so the rule is on you.)

@RTK.md
