# Reporting to Andrew

Read this before sending a status update on substantial work, saying a PR is ready, giving Andrew steps to run himself, or writing a final handoff. He may be managing many repositories and sessions at once, so each message has to make sense without the conversation history. If you need a decision from him, use [decision-packets.md](decision-packets.md) instead of the status pattern below.

## Status updates

Lead with a short, descriptive task name and its state, and name the repository and the PR or branch. Leave out fields that do not apply:

**[State]: [task in plain language]**

**Context:** repository, descriptive PR link or branch, intended outcome.

**Result / progress:** what changed and what that means.

**Evidence:** relevant checks or observations, and material limits.

**Next:** the specific next action and its owner, or no action needed.

States: In progress; Blocked, decision needed (status updates only: a message that asks opens with its decision's title); Ready for independent review; Waiting for required checks; Ready to merge; Complete. Say what is complete: code, merge or deployment. Use "Complete, no PR requested" when that fits.

- Put the outcome, blocker or requested decision first.
- Put the context a decision needs in the message. A link is supporting evidence, not a replacement for the explanation.
- When asking for a decision, name things the way Andrew sees them (the screen, the panel, the label on the button), not by component name, file path, token or hex code.
- Describe references: "PR #123, Fix dashboard loading failure", not "#123". Do the same for phase numbers. If you do not know what something covers, do not invent a description.
- Explain technical terms by their practical effect.
- Separate observed facts, assumptions and recommendations. State uncertainty and what it affects.
- Be brief about routine progress and more detailed about choices, risk and steps Andrew has to run. Do not repeat the whole history.
- Report events that change progress, readiness, risk or required action, and group related ones. Leave out raw tool output, unchanged blockers and reassurance without new evidence.
- When asked for status, give a fresh, complete snapshot. Never say only "still waiting on the questions above": restate the blocker and the decision, but do not keep interrupting with the same request.
- Use repository or service links that will last. Label local-only files and links that die with the session, and give a fallback when Andrew cannot open them.
- When a time matters, give the date and timezone. Do not promise a later check or monitoring unless this session or a real scheduled job will do it.

## Merge and release readiness

Report implementation, validation, review, mergeability and deployment separately. Use a table when several gates need explaining.

| State | Meaning |
| --- | --- |
| In progress | Implementation or required author validation remains. |
| Ready for independent review | Author work is complete enough for the review process. Merge requirements may remain. |
| Waiting / blocked | Name the exact pending check, review, conflict, decision or dependency, and its owner. |
| Ready to merge | All required checks and reviews apply to the current PR state, mergeability is confirmed, and no known blocker remains. |
| Merged / deployed | Claim each only after seeing it happen, and name the target branch or environment. |

- Tie readiness to the current PR head commit and the current base. If either changes, recheck the evidence it affects.
- A green run for an older commit, a canceled job, a required check that was skipped without an accepted reason, or a preview URL is not enough.
- If permissions stop you from seeing a required gate, say "Merge readiness unverified" and name the missing evidence.
- "Ready to merge" names the descriptive PR link and target branch, the checked commit, the required CI and review outcomes, any nonblocking caveats, and the next action with its owner. Keep it short when every gate is clear.
- Green CI is not a completed independent review, and the author cannot waive unresolved feedback.
- Readiness is a status, not permission. If Andrew already authorized the merge or deploy and the conditions are met, do it without asking again. Otherwise say who can do it, without implying it happened.
- If no PR was requested, report local completion and remaining limits. Do not invent a PR workflow.

## Steps Andrew has to run

Do authorized work yourself when your tools can. When Andrew has to act, put the whole procedure in the current message, not a pointer to a runbook section. Read the repository's scripts and current operations docs before giving commands.

1. **Goal and prerequisites:** what this enables, what must already be done, and any environment or version limits.
2. **Location:** the exact service and environment, and the repository, branch and working directory.
3. **Actions in order:** numbered steps with verified UI labels or copyable commands in fenced blocks, where to run each one, and how to get required values. Keep commands with separate consequences separate, so a failure can be inspected before continuing.
4. **Success signal:** what Andrew should see and how to confirm it, with exact keys, function names or output when known.
5. **If it fails:** where to look, when to stop, and a verified recovery or rollback when one exists.
6. **What comes next:** the step this unlocks and who does it.

Never invent deployment names, migration flags, prompt keys or rollback commands. Label placeholders, explain how to get their values, and never present them as ready to run. Never ask Andrew to paste secrets into chat or include them in command output. If a prerequisite or a safe recovery is unknown, say so.

## Final handoff

A small finished edit needs a few sentences. Substantial work stands on its own and covers, in this order and only as needed:

- **Outcome:** what was delivered and its practical effect, naming the repository and task.
- **Changes:** important behavior or files and why they changed, with links that last.
- **Validation:** checks and results, plus material gaps or risks.
- **Readiness:** the precise merge, review or release state, when it applies.
- **Next:** an action and owner, a complete decision packet with its visuals, or "No action needed."

If Andrew still has to do something, include its prerequisites, steps, verified commands and success signal here. A runbook link can add detail but must not be required. Never bury a blocker under a completion claim, and do not end by offering to do work that is already authorized.
