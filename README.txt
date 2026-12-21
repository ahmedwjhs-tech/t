Bati5a PS4 — Cloudflare-connected website

This package preserves the complete original index.html and changes only the PS4 automatic-search connection to use the deployed Cloudflare Worker.

Worker endpoint:
https://green-violet-f381.teamespaniol.workers.dev/api/search?q=GAME_TITLE

GitHub Pages installation (phone-friendly):
1. Open your existing GitHub repository.
2. Open the existing index.html file and choose Edit (pencil), then replace its full contents with this package's index.html; or upload this index.html and confirm replacement.
3. Commit the change. Do not delete the other project files.
4. Open the website, open a game's details, and check “بيانات PS4 التلقائية”.

Notes:
- The Worker must remain deployed.
- Search results are extracted from web search snippets and may be missing or inaccurate; verify CUSA, size, and version before saving.
- This feature does not provide game download files or download links.
- The website's saved game information and favorites remain in the visitor's local browser storage.
