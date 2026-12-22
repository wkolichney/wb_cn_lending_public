# Git cheat sheet

## Where am I?
```bash
git status                  # current branch + changed/untracked files
git branch                  # list local branches (* = current)
git branch -a               # include remote branches
git log --oneline -10       # last 10 commits
git log --oneline --graph --all   # visual history of all branches
```

## Switching branches
```bash
git switch main                               # go to an existing branch
git switch wb/2026-12-03-insert-project-wb-excel
git switch -                                  # go back to the previous branch
git switch -c wb/2026-12-04-new-topic         # create a new branch AND switch to it
```
> Commit or stash your changes before switching, or git may refuse (or carry them along).

## Saving work (commits)
```bash
git add path/to/file        # stage one file
git add .                   # stage everything in the current folder
git diff                    # see unstaged changes
git diff --staged           # see what's about to be committed
git commit -m "short description of what changed"
```

## Stash (put changes aside temporarily)
```bash
git stash                   # stash uncommitted changes
git stash list              # see stashes
git stash pop               # bring the latest stash back (and remove it from the list)
```

## Syncing with GitHub
```bash
git pull                    # get latest commits for the current branch
git push                    # push current branch
git push -u origin wb/2026-12-04-new-topic   # first push of a new branch
git fetch                   # download remote info without changing your files
```

## Merging a finished branch into main
```bash
git switch main
git pull
git merge wb/2026-12-03-insert-project-wb-excel
git push
```
> For workbench → `database/` work, merge through a pull request instead (see "Promoting workbench to database" below), so the diff gets a look before it lands.

## Undoing things
```bash
git restore path/to/file           # throw away uncommitted edits to a file
git restore --staged path/to/file  # unstage a file (keeps the edits)
git commit --amend -m "new msg"    # fix the last commit message (only if not pushed yet)
git revert <commit-hash>           # make a new commit that undoes an old one (safe after pushing)
```
> Be careful with `git reset --hard`: it permanently deletes uncommitted work.

## Looking at old versions
```bash
git show <commit-hash>                  # what changed in a commit
git show <commit-hash>:path/to/file     # a file as it was at that commit
git log --oneline -- path/to/file       # history of one file
git diff main..my-branch                # compare two branches
```

## Tags (bookmarks for important points)
```bash
git tag                          # list tags (e.g. pre-restructure)
git tag my-tag-name              # tag the current commit
git push origin my-tag-name      # push a tag to GitHub
git switch --detach pre-restructure   # look at the code at a tag (read-only browsing)
git switch main                  # go back afterwards
```

## Deleting branches
```bash
git branch -d old-branch               # delete a local branch (only if already merged)
git push origin --delete old-branch    # delete it on GitHub
```

## Promoting workbench to database

### The logic
- One task = one branch `wb/<date>-<topic>` + one folder `workbench/<date>-<topic>/`.
  - `draft/`: messy work. SQL says `USE wb_proj_doc_draft`; `config.py` has `DB_TARGET = "test"`.
  - `final/`: ready to ship. SQL says `USE wb_proj_doc` (no `_draft` anywhere in `.sql`); `config.py` has `DB_TARGET = "real"`.
- Never edit `database/` by hand. It only changes through a promotion commit.
- Promotion **moves** `final/` into `database/` with `git mv` (not copy), so there is never a second copy to drift, and git keeps the file history.
- The promotion goes to `main` through a pull request. The PR diff is the review.

Where things land:

| from `workbench/<task>/final/` | to |
|---|---|
| `create_sql/*.sql` | `database/create_sql/` |
| `insert_sql/` (config, function, main) | `database/insert_sql/<topic>/` |

### Commands (example: country/project task, 2026-12)
Run from the repo root. For the next task, swap the folder and topic names.

1. Start clean, on the task branch.
   ```bash
   git switch wb/2026-12-03-insert-project-wb-excel
   git status                      # should say "nothing to commit"
   ```
2. Test `final/` against the test DB first: in `final/insert_sql/config.py` set `DB_TARGET = "test"`, run it, then set it back to `"real"`.
   ```bash
   cd workbench/2026-12-03-insert_country_project/final/insert_sql
   py main.py                      # first line should say: target db: wb_proj_doc_draft (test)
   cd ../../../..
   ```
3. Check no `_draft` is left in the final SQL. This should print nothing.
   ```bash
   git grep -n "_draft" -- "workbench/2026-12-03-insert_country_project/final/*.sql"
   ```
4. Move the CREATE scripts. `-f` is needed where `database/` already has a file (the empty placeholders).
   ```bash
   git mv -f workbench/2026-12-03-insert_country_project/final/create_sql/country.sql           database/create_sql/country.sql
   git mv -f workbench/2026-12-03-insert_country_project/final/create_sql/country_alternate.sql database/create_sql/country_alternate.sql
   git mv -f workbench/2026-12-03-insert_country_project/final/create_sql/project.sql           database/create_sql/project.sql
   git mv -f workbench/2026-12-03-insert_country_project/final/create_sql/democracy.sql         database/create_sql/democracy.sql
   git mv    workbench/2026-12-03-insert_country_project/final/create_sql/load_log.sql          database/create_sql/load_log.sql
   ```
5. Move the pipeline folder. The destination folder must not exist yet; git creates it.
   ```bash
   git mv workbench/2026-12-03-insert_country_project/final/insert_sql database/insert_sql/country_project
   ```
6. Look, then commit.
   ```bash
   git status                      # R = renamed (moved); M/D pairs are fine for the old empty placeholders
   git commit -m "promote: country/country_alternate/project create + insert pipeline"
   ```
7. Push and open the pull request.
   ```bash
   git push
   gh pr create --base main --fill      # or open the PR on github.com
   ```
   Read the "Files changed" tab, then merge on GitHub.
8. After the merge, update local `main` and clean up.
   ```bash
   git switch main
   git pull
   git branch -d wb/2026-12-03-insert-project-wb-excel
   git push origin --delete wb/2026-12-03-insert-project-wb-excel
   ```
9. Build and load the real DB.
   - In MySQL Workbench, run `database/create_sql/` in FK order: `country.sql`, `country_alternate.sql`, `project.sql`, `democracy.sql`, `load_log.sql`.
   - Then run the pipeline:
   ```bash
   cd database/insert_sql/country_project
   py main.py                      # first line should say: target db: wb_proj_doc (real)
   ```
