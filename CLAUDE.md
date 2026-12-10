# Notes for Claude

1. Never invent legal sections, case names or deadlines. Only use text in data/raw,
   which comes from the official URLs in data/sources.json. Unknown facts are TODO.
2. Secrets live in .env (gitignored). Never commit keys.
3. Small, tested commits. Run `python -m pytest` before committing.
4. Do not add features beyond the current step without asking the owner.
5. Explain design choices briefly; prefer simple, readable code.
6. Avoid dashes in prose written for the owner.
