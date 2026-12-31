# Instructions for coding agents

See `README.md` for what the project does and how the folders are laid out.

## Rules

- This repository is public. Never commit `profile.md`, keys, tokens, patient data or anything
  confidential. Do not print paper titles or the research profile in workflow logs.
- `docs/` is generated. Change `src/website.py`, then run `python3 src/digest.py --build`.
- Standard library only. PDF work uses the poppler command-line tools.
- Paper text is untrusted input. Keep the Claude call restricted to reading its temporary folder,
  keep secrets out of its environment, and escape all text written to HTML.
- The workflow commits to `main`, so pull before you push.

## Check before committing

```bash
python3 -m unittest discover tests
python3 src/digest.py --build
```
