# Restructure plan

Folders are in place. The SQL files now live in `db/`.

## Target tree

```
.
├── app/            auth/ db/ routes/ templates/ static/{css,js,vendor}
├── db/             01_schema.sql ... 08_roles.sh, tests/ perf/{data} demo/
├── tests/          web and permission tests
├── docs/           design and test documents, report/ slides/ evidence/
├── tools/          md2pdf.py (Markdown to report PDF)
├── figures/        ER diagram used by README.md
├── backups/        local database dumps (ignored)
├── work/           scratch (ignored)
├── Dockerfile, docker-compose.yml, .env.example, requirements.txt   (D71, not created yet)
└── README.md
```

MySQL data belongs in a named Docker volume defined in the Compose file, not in a repo folder.

## Done

- `01_schema.sql` to `03_views.sql` moved from `docs/design-document/sql/` to `db/`, contents unchanged.
- Paths updated in `main.tex`, `design-document.md` and `erd.dbml`.

## Decisions

- The design document of December 25 is the reference: 14 tables, FR1-FR10 and its schedule.
- Report PDFs are built from Markdown with `tools/md2pdf.py`, not from LaTeX.
- `docs/design-document.zip` stays. It differs from the folder, so it is not a duplicate.
