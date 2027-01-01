---
name: manage-digest
description: Operate the paper digest. Use when asked to run it now, redo a paper's summary, fix an "abstract only" paper, change the research profile or schedule, redesign the site, or find out why a morning run failed.
---

# Manage the paper digest

Run these from the repository root. Pull first: the workflow commits to `main`.

- **Run now:** `gh workflow run digest.yml`
- **Redo a summary:** `gh workflow run digest.yml -f redo="KEY1 KEY2"`
- **Abstract only:** check that Zotero file sync is on and has finished, then redo those keys.
- **Check a run:** `gh run list --workflow digest.yml`, then `gh run view ID --log`.
- **Change the profile:** edit `profile.md`, then `gh secret set RESEARCH_PROFILE < profile.md`.
- **Change the schedule:** the `cron` line in `.github/workflows/digest.yml` (times use its `timezone`).
- **Change the design:** edit `src/website.py`, run `python3 src/digest.py --build`, commit
  `src/` and `docs/`.
