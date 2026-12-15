# stale-cites-ranking

_Last modified: 2026-12-15_

- **Source:** `.agents/scripts/stale_cites.py`, `.agents/scripts/test_stale_cites.py`
- **General kernel:** a document's last-checked date, compared with the commit dates of the code and configuration files it cites, ranks the documents to re-read first; each changed file counts 1 over the number of documents citing it, directories and other documents are not citations, and a change made in a commit that also changed the document does not count.
- **Strip/replace:** the `_Last modified:` line template (read from the lint config), the skill and wiki scopes, the file suffix list, and the `just agent` recipe.
- **Evidence:** a skill that taught a retired design while citing two files changed since its date went unflagged until two agents followed it; unweighted, the first design flagged 170 of 204 dated pages, and with these rules 40.
- **Depends on:** a convention that every document carries a last-checked date.
- **Recorded:** 2026-12-15
