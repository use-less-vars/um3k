| Field | Value |
| --- | --- |
| Title | Work item filed 2026-12-12 - a host-side measurement campaign requires a locked, preregistered measurement protocol, reviewed before acquisition |
| Status | **NOT STARTED.** No protocol drafted, no preregistration filed, no acquisition performed, no host access granted and none requested. |
| What this is | a **work item**, recorded so that a requirement the reviewer stated is not lost. It is **not** a ruling, it decides nothing, it authorises nothing, and it must not be cited as authority. |
| Filed | 2026-12-12 |
| Source of part 1 | `.thoughtmachine/working_docs/rulings_2026_12_12_inbox.json`, key `sections.host_campaign_and_status_requests`, part `## 4. Host measurement campaign` only. The leading `[2026-12-11 20:17:55] ` timestamp prefix and the `## 4. ` heading were stripped; nothing else was altered. |
| Bears on | DR-57, DR-58, DR-62 - the defects this campaign exists to settle by measurement rather than by further theoretical declaration |
| Fidelity | part 1 is quoted verbatim; parts 2 and 3 are the agent's, and every claim in them is labelled as such. Part 2 must never be mistaken for the reviewer's wording. |

---

## PART 1 - the requirement, verbatim

The reviewer's words, from part 4 of the parked message only. The `## 4. ` heading was removed so that the text reads as a requirement rather than a numbered sub-part; the paragraphs are otherwise character for character as filed.

The same message carries a part 5 (`## 5. Worktree status`). It is **not** quoted here: it is a separate request, it is already satisfied, and it is recorded in part 3 below.

<<<VERBATIM QUOTE BEGINS>>>
The agent is right about the important distinction: DR-57, DR-58 and DR-62 need measurements, not another round of theoretical declarations. The queue specifies an independent Z0 route and an independent port-reflection route as prerequisites to resolving the power-budget dispute.

That is the right next physics campaign to prepare. But it needs its own locked measurement protocol before acquisition, including the independent methods, reference planes, raw capture requirements, uncertainty treatment and stop conditions.

I cannot grant `host_bash` or access your host machine from this conversation. I can review the campaign protocol and its preregistration before the operator runs it.
<<<VERBATIM QUOTE ENDS>>>

## PART 2 - what this obliges, stated plainly (agent note, not the reviewer's words)

Everything in this part is the agent's reading of part 1. It is not quoted from the reviewer and carries no authority of its own; where it and part 1 differ, part 1 governs.

1. **No acquisition may begin until a locked measurement protocol has been drafted, reviewed and preregistered.** The reviewer's constraint is a prerequisite and not a formality: the protocol is reviewed *before* acquisition, and the reviewer offers to review "the campaign protocol and its preregistration before the operator runs it". Acquisition that precedes a reviewed, locked protocol would not satisfy the requirement regardless of how it was later documented.
2. **The protocol must cover, at minimum, the five items the reviewer listed:** independent methods; reference planes; raw-capture requirements; uncertainty treatment; stop conditions. These are named in part 1 and are the floor, not an exhaustive schema.
3. **What the campaign is for.** It exists to settle DR-57, DR-58 and DR-62 by measurement rather than by a further round of theoretical declaration. The reviewer's framing is that these defects "need measurements, not another round of theoretical declarations", and that the queue specifies an independent Z0 route and an independent port-reflection route as prerequisites to resolving the power-budget dispute. A campaign that resolved nothing but added a third declaration would have failed its purpose.
4. **Host access is not the agent's to grant, and it has NOT been granted.** The reviewer states that they cannot grant `host_bash` or access to the host machine from that conversation. Only the operator can grant it. It has not been granted, nothing in this work item requests it, and no work may assume it.
5. **Status: NOT STARTED.** Nothing has been acquired. There is no protocol draft, no preregistration, no capture, no partial dataset and no result. The only artefact of this work item is this page. Whenever the work is taken up, the first step is drafting the protocol and putting it in front of the reviewer - and acquisition stays blocked until that review has happened.

## PART 3 - related request in the same message: worktree status - SATISFIED

Part 5 of the same parked section asked for two commands and stated what each had to show: `git status --porcelain=v1 -uall` "must produce no output to establish a clean tracked and untracked worktree", and `git log -3 --oneline` "should confirm the reported three commits".

Both were run with the agent's own read-only git tooling. The observed result, recorded exactly as issued:

```
$ git status --porcelain=v1 -uall
(no output)

$ git log -3 --oneline
48d191b docs: add the decision queue - one page, sorted by who has to move
2a15701 DR-63 amendment: record the reporting-half repair; the entry stays OPEN
95470f4 DR-63: a passivity bound may not be formed from an |S21| the record does not publish
```

- **`git status --porcelain=v1 -uall`: no output.** Clean tracked and untracked worktree. The only untracked entries seen at any point during this session were the two ruling documents being newly filed, and those have since been committed, which is why the command is clean at that commit.
- **`git log -3 --oneline`: three commits confirmed**, newest first, exactly the three lines above.

One further `docs:` commit followed, recorded as `2ae4dcb`. It contained exactly two files: `docs/design/owner_ruling_2026_12_12_dr46_json_null_convention.md` and `docs/design/te_ruling_2026_12_11_campaign_b_r1_r10_and_c12_authorisation.md`. This work item is not among them, and neither is `docs/handover/te_extract_campaign_b_closure_request_r4_r8_r9_r10_rule23.md`: both went in a separate, later commit, `4eaa21a`. That mapping is stated as reported, and the only part of this paragraph the documents themselves can corroborate is their own self-recorded `content_sha256`, where a header carries one. As before, **a commit cannot confirm its own hash**: this paragraph records what was reported to the agent, not a property the agent could observe, and both lines are checkable by the reader with `git log --oneline -6` and `git show --stat 2ae4dcb 4eaa21a`.

Nothing else was pending in the tree at the time of filing.
