# Names-table spec (input to ~/ghidra_scripts/FTM150ApplyNames.java)

One TSV per topic: `main_output/analysis/names/<topic>.tsv`. UTF-8, tab-separated, first line is the header below,
`#` lines are comments. Columns:

```
program	address	kind	name	type	confidence	comment
```

| Column | Values |
|---|---|
| program | `main` or `sub` |
| address | hex, no `0x`, e.g. `fffadc4d` or `393d4` |
| kind | `func` (rename a function; the address must be a function entry in functions.tsv), `global` (label in RAM/PERIPH/const data), `comment` (plate/pre comment only, name empty) |
| name | C identifier, snake_case. Functions: `<subsys>_<verb>_<object>` e.g. `ee_read_block`, `bk_build_header`, `link_send_frame`, `sd_f_write`. Globals: `g_` prefix, e.g. `g_backup_mode`. Peripheral registers: Renesas name, e.g. `SCI6_TDR`. Must be unique per program. |
| type | Optional. For `func`: a full C prototype using only `void char uchar byte short ushort int uint long ulong undefined1/2/4` and pointers, e.g. `void ee_read_block(ushort addr, uchar *dst, ushort len)`; the function name in it must equal `name`. For `global`: a data type (`byte`, `word`, `dword`, `char[16]`, `byte[128]`). Leave empty if unsure. |
| confidence | `C` = confirmed in code/data, `I` = inferred |
| comment | One line: what it does, with evidence (callers, constants). Becomes the plate comment, prefixed `[C]`/`[I]`. |

Rules:
- Never rename compiler/runtime helpers you have not verified. Never name MAIN `0x3017C`–`0x30187` (compiler virtual registers).
- Only name things you have actually read in `bundle_v2`. Prefer fewer, correct names to many guesses; use `I` honestly.
- Don't duplicate another topic's addresses (topic ownership is listed in the agent prompts); if you need to refer to them, use the name from the other topic's existing findings or leave it alone.
