# Names-table spec (input to ghidra_scripts/FTM150ApplyNames.java)

One TSV per topic: `annotations/<prog>/<topic>.tsv`. UTF-8, tab-separated, first line is the header below, `#` lines are comments. Columns:

```
program	address	kind	name	type	confidence	comment
```

| Column | Values |
|---|---|
| program | `main` or `sub` |
| address | hex, no `0x`, e.g. `fffadc4d` or `393d4` |
| kind | `func` (rename a function; the address must be a function entry in functions.tsv), `global` (label in RAM/PERIPH/const data), `comment` (a comment only, name empty; see below), `local` (a label inside a function, see below) |
| name | C identifier, snake_case. Functions: `<subsys>_<verb>_<object>` e.g. `ee_read_block`, `bk_build_header`, `link_send_frame`, `sd_f_write`. Globals: `g_` prefix, e.g. `g_backup_mode`. Peripheral registers: Renesas name, e.g. `SCI6_TDR`. Must be unique per program. |
| type | Optional. For `func`: a full C prototype using only `void char uchar byte short ushort int uint long ulong undefined1/2/4` and pointers, or a struct from the program's type specs (by pointer, or by value for a struct on the stack), e.g. `void ee_read_block(ushort addr, uchar *dst, ushort len)`; the function name in it must equal `name`. For `global`: a data type (`byte`, `word`, `dword`, `char[16]`, `byte[128]`). Leave empty if unsure. |
| confidence | `C` = confirmed in code/data, `I` = inferred |
| comment | One line: what it does, with evidence (callers, constants). Becomes the plate comment, prefixed `[C]`/`[I]`. |

Rules:
- Never rename compiler/runtime helpers you have not verified. Never name MAIN `0x3017C`–`0x30187` (compiler virtual registers); `g_scratch_r0`–`r2` are the only names there.
- Only name things you have actually read in `bundle_v2`. Prefer fewer, correct names to many guesses; use `I` honestly.
- Don't duplicate another topic's addresses (topic ownership is listed in the agent prompts); if you need to refer to them, use the name from the other topic's existing findings or leave it alone.

### `local` rows (function-local labels)

A `local` row names a code address **inside** a function body, such as a loop head or an error exit. The `name` column holds only the label (`entry_invalid`), not `function::label`. FTM150ApplyNames creates the label in the namespace of the function whose body contains the address, so Ghidra shows it as `medit_parse_rx_freq::entry_invalid`, and it
follows the function when the function is renamed. `type` stays empty. The comment becomes the plate comment at the label, like every other row.

`names_check.py` checks that the address lies inside a function body listed in `annotations/<prog>/functions.tsv`. The same label name may appear in different functions, but only once per function.

```
main	fffa111a	local	entry_invalid		I	(example) label inside medit_parse_rx_freq
```

### `comment` rows

A `comment` row sets a comment without naming anything; `name` stays empty. Its `type` column says which comment:

| type | Comment | Text |
|---|---|---|
| empty or `plate` | plate comment, like every other row's comment | prefixed `[C]`/`[I]` and tagged with the table, replaced on re-run |
| `pre`, `eol`, `post` | the pre, end-of-line or post comment | verbatim, no prefix (`\n` = line break); set only where the address has no such comment or the same text, otherwise kept and reported |

`names_check.py` allows one `pre`, `eol` and `post` row per address. `tools/state.py harvest --baseline` writes these rows for comments added in the GUI.

```
main	fff80010	comment		eol	I	sets ISP to 0x4410
```
