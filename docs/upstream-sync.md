# Updating this fork from Divinum Officium
The **Review Divinum Officium upstream sync** Action runs Mondays after
this workflow is installed on the fork's `master`. It fetches upstream
`master`, creates a separate candidate branch and opens a draft PR. An
existing draft for the same fork base and upstream target is reused as-is.
A newer cumulative draft closes an older, untouched bot draft only after
the new checks finish successfully and both histories have been carried
forward. A human-edited or discussed draft is left alone. Closed drafts and
their branches are retained. The workflow's run summary
links to the candidate and its checks. The candidate is never merged,
marked ready, or deployed automatically by this workflow.

The job uses GitHub's built-in token with contents/pull-requests write
access solely to prepare and open the draft. If draft creation is blocked,
check **Settings → Actions → General → Workflow permissions → Allow GitHub
Actions to create and approve pull requests**. This workflow never uses
the approval capability. Successful pushes to a candidate branch can be
reused on rerun without forcing or replacing it. Tests run within the same
parent workflow and use read-only permissions, without repository secrets.

## Catch up in order

1. On upstream, choose the **full SHA** of an older commit on the
   first-parent history of `master`. A merged upstream PR's merge commit
   is a good stopping point. Defaults to the latest upstream commit.
2. On the fork, select **Actions → Review Divinum Officium upstream sync →
   Run workflow**, leave the workflow branch on `master`, and enter the SHA
   under `through`. A newer sync draft may stay open while you review a smaller batch. The
   smaller batch never supersedes a larger one.
3. Review the draft's file summary and the calendar, Office/Mass, Perl and
   EPUB results. The saved 110-calendar snapshot is a comparison baseline,
   **not** proof that every upstream delta is correct. Inspect the differences
   and preserve the original snapshot. The separate **parish-parity** gate
   verifies local calendar files and compares the current and next year of
   rendered Ordo rows with the current fork across the registered snapshot
   calendars. Any row difference, even a legitimate change in presentation,
   blocks automatic closure of older drafts and needs review. Confirm the
   fork base has not moved.
4. Mark ready and use **Create a merge commit**, not squash or rebase.
   A merge commit records upstream ancestry, so the next batch adds only the
   remaining upstream history. Repeat with the next upstream SHA.

The workflow stops on conflicts instead of picking a side, and stops for
upstream changes to automation files. Use a separate, human-reviewed draft
for those batches. Keep particular calendars in their existing overlays.
Verify that the fork's Ascension Vigil precedence and English `Qui tecum`
corrections remain in effect until upstream includes equivalents.
