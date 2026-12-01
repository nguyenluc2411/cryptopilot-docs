# ERD figures of Report 4 (sections 2.1-2.2)

`CryptoPilot_SDD_ERD.drawio`: page 1 = Figure 2.1 (conceptual, `concept.py`), pages 2-16 = Figures 2.2-2.16
(logical, `erd.py`), page 17 = Figure 2.17 logical overview (`overview.py`: all 68 tables on one page for the
whole picture; not for print, Figures 2.2-2.16 are the readable detail). Every logical figure fits a printed page with column names at 6 pt or more
(`python erd.py --size` prints the scale; k >= 0.8). Figure 2.1 goes on a landscape page.

## Regenerate (from this folder)

`$BE` is the path of a `cryptopilot_project` checkout (the code repository).

1. Columns and FKs replayed from the migration files:
   `python erd_schema.py "$BE" erd_schema.json`
2. Constraints from a real database: apply V1..latest to an empty database in the `cryptopilot-db` container
   (placeholders `${...}` replaced by any value), dump the catalog and add the notes:
   ```sh
   cd "$BE/backend/src/main/resources/db/migration"
   docker exec cryptopilot-db psql -U cryptopilot -d postgres -c "drop database if exists erd_tmp" -c "create database erd_tmp"
   for f in $(ls V*__*.sql | sort -t_ -k1.2 -n); do sed 's/\${[a-z_]*}/x/g' "$f" | docker exec -i cryptopilot-db psql -U cryptopilot -d erd_tmp -q -1 -v ON_ERROR_STOP=1 >/dev/null || break; done
   cd -
   docker exec -i cryptopilot-db psql -U cryptopilot -d erd_tmp -At < erd_catalog.sql > erd_catalog.json
   python erd_notes.py        # stops if the replay and the database differ; value lists come from the database
   ```
3. Draw and check: `python erd.py`, `python concept.py`, `python overview.py` (about 6 min),
   `python erd_verify.py` (must end with `problems 0`; it also checks the overview: every table and FK once,
   the same crow's foot ends as Figures 2.2-2.16, no line on another line or through a table),
   `python erd_states_check.py` (status columns vs `../state/STM-01..10`).
4. PNG: `SCALE=2.2 bash export.sh 2`, `SCALE=2.6 bash export.sh 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17`, `SCALE=1 bash export.sh 18`
   (key n = page n-1, output `png_erd/erd-n.png`).

## Notes under a table

Value lists of CHECK constraints; UNIQUE other than one column (UK in the row); every other CHECK, as its rule when
short, else by constraint name (the name in the migrations); every INDEX. A long table puts them in a `NOTE:<table>`
box beside it (see `SPECS` in `erd.py`).
