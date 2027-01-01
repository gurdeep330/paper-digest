# Paper digest

A personal reading queue. Save papers to a Zotero collection called **Inbox**; each weekday
morning Claude summarizes the new ones, rates how relevant they are to a research profile,
picks key figures, and publishes them to a website.

**Site:** https://gurdeep330.github.io/paper-digest/

## How it works

```
Zotero Inbox -> GitHub Actions (Mon-Fri, 01:07 Berlin) -> Claude -> data/papers.json -> docs/ (GitHub Pages)
```

For the full text it uses the PDF attached in Zotero, then looks for a free copy on arXiv,
bioRxiv, medRxiv, PubMed Central (found through PubMed records) and the publisher's page.
If there is none, the summary is marked "abstract only".

Only papers without a saved summary are sent to Claude. Papers saved over a weekend, or missed
by a failed run, are picked up by the next run (up to 30 per run).

## What each paper page contains

A one-minute summary (gist, how you can use it, main limitation), then a folded **Deep dive**:
datasets, architecture, technical details, results with each figure explained, and a plan for
using the paper in your project. The table has a relevance filter and sortable columns.

## Layout

| Path | Contents |
|---|---|
| `src/digest.py` | Reads Zotero, finds PDFs, asks Claude, crops figures |
| `src/website.py` | Builds the website from the saved summaries |
| `data/papers.json` | One saved summary per paper |
| `docs/` | The published website. Generated: do not edit by hand |
| `tests/` | Website checks |
| `.github/workflows/digest.yml` | The schedule |
| `.claude/skills/` | Instructions for Claude Code to operate the digest |

## Setup

1. Turn on Zotero sync, including file sync, and create a collection named `Inbox`.
2. Enable GitHub Pages from the `main` branch, folder `/docs`.
3. Add these repository secrets (Settings, Secrets and variables, Actions):

| Secret | Value |
|---|---|
| `ZOTERO_API_KEY` | Read-only key from https://www.zotero.org/settings/keys |
| `ZOTERO_USER_ID` | Numeric user ID shown on the same page |
| `CLAUDE_CODE_OAUTH_TOKEN` | Output of `claude setup-token` |
| `RESEARCH_PROFILE` | A few paragraphs on your research; see `profile.example.md` |

## Trying changes locally

```bash
export DIGEST_OUT=test-output/preview ZOTERO_LOCAL=1   # write elsewhere, read desktop Zotero
ONLY="KEY" REDO="KEY" python3 src/digest.py             # summarize one paper again
python3 src/digest.py --build                           # redraw pages from saved data
cd test-output/preview/docs && python3 -m http.server 8765
```

`DIGEST_OUT` keeps the published `docs/` and `data/` untouched until you commit.

## Everyday commands

```bash
gh workflow run digest.yml                   # summarize new papers now
gh workflow run digest.yml -f redo="KEY"     # summarize a paper again
python3 src/digest.py --build                # redraw the site (no Claude calls)
python3 -m unittest discover tests           # run the checks
```

A paper's key is the last part of its page address: `papers/KEY.html`.

To change your research profile:

```bash
gh secret set RESEARCH_PROFILE < profile.md
```

## Privacy

This repository and its website are **public**: summaries, relevance notes, the reading list and
figures from papers are visible to anyone. Figures remain the property of their authors and
publishers. Keys and the research profile are stored as encrypted secrets.
