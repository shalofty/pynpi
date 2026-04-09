# Examples

## `nppes_batch_demo.csv`

Sample roster for exercising **`pynpi-batch validate`**. Rows use **live NPPES data** (public NPI Registry) as of the date you run the tool:

| Row | NPI | Intent |
|-----|-----|--------|
| 1 | `1003000126` | Individual provider (Ardalan Enkeshafi, MD) — data aligned with registry → expect **match** |
| 2 | Same | Wrong first name and taxonomy → expect **mismatch** |
| 3 | `1003782970` | Organization (Johns Hopkins Regional Physicians LLC) — aligned → expect **match** |
| 4 | Same | Wrong organization name → expect **mismatch** |
| 5 | `1999999999` | Valid-length NPI with **no** registry record → expect **not_found** |

**Practice address column:** Batch validation compares `practice_address` to the registry’s **full** practice location string (street, city, state, ZIP in one line). If you only put the street line, you may see a **practice_address** mismatch even when the row is otherwise correct.

Run:

```bash
pynpi-batch validate -i examples/nppes_batch_demo.csv -o examples/nppes_batch_demo_results.xlsx
```

Generated `*.xlsx` / local `npi_cache.db` are gitignored; re-run the command to reproduce output.
