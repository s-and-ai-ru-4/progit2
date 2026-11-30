| Fact | Expected | Actual |
|---|---|---|
| Current branch | main | main (asserted) |
| Commit count on main | 4 (amend replaces, not adds) | 4 (asserted) |
| Amended commit id | differs from pre-amend id | differs (asserted, ids captured dynamically) |
| Parent of amended commit | C | C (asserted) |
| Root commit | A | A (asserted) |
| topic | still at B | B (asserted) |
| forgotten_file in HEAD tree | yes | yes (asserted) |
| Message / author | Initial commit / Course Student | match (asserted) |
| Working tree | clean | clean (asserted) |
| Amend omitted (negative control) | check exits non-zero | exit 1 |
| Temp dir | removed | removed (asserted) |
