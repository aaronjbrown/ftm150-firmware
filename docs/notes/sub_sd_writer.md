# SUB CPU: how the SD backup file `I:\FTM150\BACKUP\CLNFTM150nn.dat` and `$index.dat` are written

*Source: SUB SD job layer, file system and SDHI (`sub_sd` table). Dated 2026-11-15. Cleaned copy of the workspace findings file.*

Scope: SUB image `FTM-150_SUB_V0102.SFL.FFE00000.flash.bin` (little-endian). Addresses are SUB unless marked MAIN.
Tags: **C** = CONFIRMED (seen in code or data), **I** = INFERRED.

Several handlers are missing from the analysis bundle because Ghidra never disassembled them. I disassembled and
decompiled them on a scratch project: `FUN_ffe69056`, `FUN_ffe69250`, `FUN_ffe69493`, `FUN_ffe695d9`,
`FUN_ffe696f1`, `FUN_ffe697da`, `FUN_ffe6988d`, `FUN_ffe6993e`, `FUN_ffe699ee`, `FUN_ffe6a513`, `FUN_ffe6a66c`,
`FUN_ffe6b738`, `FUN_ffe6bb4e`, `FUN_ffe6b64c`, `FUN_ffe6dc39`, `FUN_ffe6dc65`, `FUN_ffe6e7bf`, plus the type-0 case
blocks `ffe68915`–`ffe68bd4` of `FUN_ffe688b4`.

## 0. Summary

- SUB is a **generic file server**. It adds **no header, no framing, no checksum and no padding**. MAIN sends 512-byte
  payloads as ASCII hex inside link frames. SUB decodes them to binary and passes them to `fwrite(buf,1,len,fp)` on a
  file it keeps open. **C**
- ALL backup on the wire: op 5 (create the file with `"w"`, write chunk 0), then op 6 repeated (write the next chunk to
  the same open handle), then op 0x11 (`fclose`). The offset field is carried but **ignored** by ops 5, 6 and 0x11. The
  file is therefore the plain concatenation of MAIN's 0x200-byte chunks. **C**
- SUB itself accepts a CLN/ALL file only if it is exactly **0x18000 bytes** and named `*.dat`. SYS files must be
  0x400 bytes, and MEM files (in `I:\FTM150_MEMORY-CH`) 0xA200 bytes. SUB enforces this when it rebuilds `$index.dat`. **C**
- **SUB, not MAIN, writes `$index.dat`.** SUB rebuilds it only on card mount (power-up/card insertion) or op 0x73 by scanning the directories. It is
  0x2D0 bytes: 3 sections × 10 entries × 24 bytes, each entry `[YY MM DD hh mm ss BCD][16-byte name without .dat][2 × 00]`,
  newest first. MAIN only reads it (ops 0xD, 0xC, 0x11). **C**
- The file system is **not ChaN FatFs's `f_*` API.** It is a POSIX/stdio-style FAT library: `fopen` with mode strings
  `"r" "w" "a" "r+"`, plus `fwrite`, `fread`, `fseek`, `fclose`, `remove`, `rename`, `mkdir`, `opendir` and `readdir`, with
  negative errno codes. No `FA_*` flag bytes appear. **C** for the API shape; the vendor is unknown (**I**).

## 1. File-system API map (the functions used by the SD paths)

All public entry points have the same shape: lock `FUN_ffe44320`, inner function, unlock `FUN_ffe44330`, then the error
goes to `FUN_ffe4d2cb(err,0)` / `FUN_ffe4d326`. `FUN_ffe4d2bd` returns the last error (errno).

| Address | Name (role) | Evidence | Tag |
|---|---|---|---|
| `FUN_ffe443d2` (inner `ffe4440c`) | `fopen(path, mode)` → FILE* in R1 (0 = fail) | parses `*mode=='a'/'w'`, `'r','+'`; mode strings `FFE8FD28 "w"`, `FD2A "a"`, `FD2C "r+"`, `FD2F "r"`, also `FD4C "r"`, `FD4F "w"`, `FD51 "r+"`, `FD54 "a"` | C |
| `FUN_ffe4699d` (inner `ffe469e8`) | `fwrite(buf, 1, n, fp)` → count | `FUN_ffe6b78a` @`ffe6b8c6`: result compared with the requested length (32-bit). On mismatch, errno −11 sets `[0x9640]` bit 1 (probably card full) | C (role), I (meaning of −11) |
| `FUN_ffe4633b` (inner `ffe46384`) | `fread(buf, 1, n, fp)` → count | `FUN_ffe6bb4e`, `FUN_ffe6c16c` | C |
| `FUN_ffe477d9` (inner `ffe47817`) | `fseek(fp, off, SEEK_SET=0)` | `FUN_ffe6b78a` @`ffe6b89f`: R3=0; −1 = error | C |
| `FUN_ffe452a4` (inner `ffe452da`) | `fclose(fp)` | wrapped by `FUN_ffe6c752` (close if non-NULL) | C |
| `FUN_ffe456b4` (inner `ffe456ea`) | `fflush(fp)` | called after a successful fwrite in `FUN_ffe6b78a` and `FUN_ffe6cc24` | I |
| `FUN_ffe4880c` (inner `ffe48842`) | `remove(path)` | wrapper `FUN_ffe6bd66`; used to delete `$index.dat`, `I:\RECBACKUP`, `Backup.bin` | C |
| `FUN_ffe480db` (inner `ffe48115`) | `rename(old, new)` | wrapper `FUN_ffe6bd3b(Backup.bin, original)` | C |
| `FUN_ffe59690` (inner `ffe596c6`) | `mkdir(path)` | wrapper `FUN_ffe6b712`; op 0x32; folder creation in `FUN_ffe6667b` | C |
| `FUN_ffe59d14` (inner `ffe59d4a`) | `rmdir(path)` | wrapper `FUN_ffe6b738`; op 0x46; inner opens the dir and checks it is empty with the readdir core `ffe5a805` | C (role), I (details) |
| `FUN_ffe5a195` (inner `ffe5a1cb`) | `opendir(path)` → DIR* | `FUN_ffe6b75e` (exists test = opendir+closedir), index scan | C |
| `FUN_ffe5a780` (inner `ffe5a7b6`) | `readdir(dir)` → dirent; name at `dirent+0x0A` (24 bytes copied) | index scan loop in `FUN_ffe6667b` | C |
| `FUN_ffe5a706` | `closedir(dir)` | | C |
| `FUN_ffe571c2` | `fsize/fstat(fp, &size)` | `FUN_ffe6bcd5` = "stat size": `fopen(path,"r")`, `FUN_ffe571c2`, `fclose` | C |
| `FUN_ffe55b6d` (inner `ffe55ba7`) | `stat(path, &st)` with an embedded `struct tm` (sec, min, hour, mday, mon, year since 1900) | used for the file date in the index (year −100, mon +1) | I (the struct layout is inferred from use) |
| `FUN_ffe55df2` | `chmod/attrib(path, attr)` | `FUN_ffe6a825` sets `attr|3` on `I:\RECBACKUP` | I |
| `FUN_ffe5408a('I',4,…)` | **CORRECTED (2nd pass):** not "mount". It opens or creates the fail-safe journal file `X:\LMREPAIR` (4 × 512 B), replays it if valid (`ffe544c9`), and sets vol+0x6C bit 4 (journal on). Mounting is driver command 7 via `FUN_ffe53ad6`, started by the card-detect poll `FUN_ffe610da` | `FUN_ffe540cf` uses string `FFE8FBD4 ":\LMREPAIR"`, `fopen`, `ffe543a3` (create = fopen + `ffe56d5c` set size + `ffe55df2` attr) | I |
| `FUN_ffe57aaa('I')` | format drive `I:` | op 0x50 → `FUN_ffe699ee` → `FUN_ffe6b64c`, then remount | I |
| `FUN_ffe5725d` / `FUN_ffe5741a` | total / free capacity of `I:` (64-bit values, returned in MB by `FUN_ffe6b687`) | op 0x6E answer | I |
| `FUN_ffe52363`, `FUN_ffe5247f`, `FUN_ffe523f5` | FAT12/16/32/exFAT detection; FSInfo `RRaA`/`rrAa` | strings `FFE8FBB0..` | C |
| `FUN_ffe4ee22` | LFN illegal-char check (`+,;=[]`) | `FFE8FB8C` | C |

Thin SUB helpers on top: `FUN_ffe6b78a` (write job: modes 0 `"w"`, 1 `"a"`, 2 `"r+"`+fseek), `FUN_ffe6b916` (streamed
write, handle kept in `[0x24E20]`), `FUN_ffe6bb4e` (streamed read with the same handle), `FUN_ffe6ba24` (one-shot read),
`FUN_ffe6bcd5` (file size), `FUN_ffe6bd66` (remove), `FUN_ffe6bd3b` (rename). **C**

The "job" struct these helpers take (built on the stack by the op handlers): **C** (`FUN_ffe68d8d` @`ffe68daf..ffe68e0f`)

| Off | Size | Meaning |
|---|---|---|
| +0x00 | u16 | −1 = write job (0 for read jobs, see `FUN_ffe6bb4e`) |
| +0x04 | ptr | full path (`0x923B`) |
| +0x08 | u32 | file offset (used only for `r+` and read ops 0xB/0xE/0xF/0x10) |
| +0x0C | ptr | data buffer |
| +0x10 | u32 | length |
| +0x14 | u16 | mode/op |

## 2. Request intake from MAIN (what SUB receives)

MAIN→SUB frames land at RAM `0xEF50` (0xDC bytes) and are handled by `FUN_ffe40678`. The full frame format is in
`link_protocol.md`; this section covers only the SD-job fields. **C** (disasm `ffe40bbd–ffe40d34`, `ffe40f08–ffe40ffb`)

Header (status) frame, consumed when `[0xF00D]` (sequence id) differs from the previous one:

| Frame off | Content | → SUB request (`0xEB28`) | Meaning |
|---|---|---|---|
| 0x86–0x89 | 4 ASCII-hex chars | `EB28` u16 | length (MAIN `[0x39A78]`) |
| 0x8A–0x91 | 8 ASCII-hex chars | `EB2C` u32 | offset (MAIN `[0x300E8]`) |
| 0xBD | byte | `EB30` | sequence id |
| 0xC7 | byte | `EB31` | **op** |
| 0xC8 | byte | `EB32` | **type** (1 = write with data; 0 = control/read). `link_protocol.md` calls it "p1". |
| 0xC9 | byte | `EB33` | **folder index** into `FFE37414` ("p2") |
| 0xCA–0xD9 | 16 bytes | `EB34` | file name (e.g. `CLNFTM150nn`, `$Index`) |

- If type == 1 and len > 0, SUB waits for data frames: `[FF][01][id][count≤0x40][blk 1..16][total 1..16][count×2 hex chars]`.
  Bytes are hex-decoded (`FUN_ffe400ae`) into `EB49 + (blk−1)*0x40`. When `blk ≥ total`, it calls `FUN_ffe6861a`. **C**
  MAIN sends 8 frames × 64 bytes for one 0x200 chunk (MAIN `FUN_fffa7025` writes `FF` at `0x36DE8` and `01` at
  `0x36DE9`). **C**
- Otherwise `FUN_ffe6861a` is called at once (except op 0x13). **C**

`FUN_ffe6861a(req)` (single job slot 0 at `0x22E8C`, stride 0x24; buffers come from init table `FFE372F4`, copied by
`FUN_ffe66518`): **C**

| Slot field | From | Note |
|---|---|---|
| +0x00 u16 | op (`req+9`) | |
| +0x02 u16 | type (`req+0xA`) | |
| +0x04 u16 | folder (`req+0xB`) | |
| +0x08 ptr→`0x9643` | `FFE37414[folder]`, only for folder ∈ {1,3,4} | 1 = `FTM150\BACKUP`, 3 = `FTM150_MEMORY-CH`, 4 = `QSOLOG` |
| +0x0C ptr→`0x9843` | name `req+0xC` (≤16 chars); **`".dat"` (`FFE8FCB7`) appended for folder ∈ {1,3,4}** | |
| +0x10 u32 | length | |
| +0x14 u32 | offset | |
| +0x18 u16 | length | |
| +0x20 ptr→`0x98C3` | 0x400 bytes copied from `req+0x21` (full 1024-byte copy, @`ffe68879..ffe6889d`) | |

It then sets `[0x9239]=4`. The SD task `FUN_ffe6b412` sees state 4 and runs `FUN_ffe688b4`. If SUB is busy
(`[0x9238]==1` or `[0x9239]==4`), the request is silently dropped and MAIN times out. **C**

Path construction (`FUN_ffe68d8d` and the others): `"I:\"` (`FFE8FCA5`) + dir + `"\"` (`FFE8FCA9`) + name → `0x923B`, so
`I:\FTM150\BACKUP\CLNFTM150nn.dat`. **C**

Acknowledgement to MAIN: on success the handler sets `[0xEF4A]=1`, or `[0xEF49]=1` when data is returned. The next
SUB→MAIN frame (`FUN_ffe41051`) then echoes the request id (`EB30`) at frame offset 0x4E. Read data is sent as 64-byte
pieces of ASCII hex at offset 0x52 (`ffe415e9..`), with count, block and total at 0x4F/0x50/0x51. **C**
On failure the handler does not set `EF4A`, but the result byte `0x9641` gets bit `0x40`, and `link_build_reply` echoes the id with it. MAIN aborts on that bit at once (`link_sm_poll` MAIN fffabf44); it does not wait for its timeout. **C** (open_OM.md). The handlers also fill a "reply" block at `0xE3FC` (`[0x90+len][1][[0xE410]][status]`), but
`FUN_ffe69f51` clears it after every job and no reader of it was found. It is probably vestigial. **I**

### Op dispatch in `FUN_ffe688b4` (per slot) **C**

| type | op | Handler | Action |
|---|---|---|---|
| 1 | 1 / 2 / 3 | `FUN_ffe68d8d` → `FUN_ffe6b78a` | one-shot write: `"w"` / `"a"` / `"r+"`+`fseek(offset)`; fwrite; fflush; fclose |
| 1 | **5** | `FUN_ffe68d8d` → `FUN_ffe6b916` | **`fopen(path,"w")`** (retried once), handle kept in `[0x24E20]`, fwrite(len) |
| 1 | **6**, 7 | same | fwrite(len) to the open handle, no seek |
| 1 | 8, 9 | same | fwrite(len), then fclose |
| 0 | **0x11** | case `ffe68b72` → `FUN_ffe68d8d` → `FUN_ffe6b916` | **fclose** the stream handle. The code then calls `fwrite(…,0,…)` on the stale handle, which is harmless (**I**); `[0x24E20]` is not cleared |
| 0 | 0x0A–0x10 | `FUN_ffe69250` → `FUN_ffe6bb4e`/`FUN_ffe6ba24` | reads. **0xD** = `fopen "r"`+fread; **0xC** = fread on the open handle; 0xE = fseek+fread; 0xF = fseek+fread+fclose; 0x10 = open+seek+read; 0xA/0xB = one-shot. Data goes to the slot buffer and `EB49`; datalen goes into the reply |
| 0 | 0x12 | `FUN_ffe69056` | read the whole file in 1 KiB pieces into external buffer `0x070E1000` (not used by the backup) |
| 0 | 0x14 / 0x1E / 0x28 | `FUN_ffe69493` / `FUN_ffe695d9` / `FUN_ffe696f1` | file size / rename / remove |
| 0 | 0x32 / 0x3C / 0x46 | `FUN_ffe697da` / `FUN_ffe6988d` / `FUN_ffe6993e` | mkdir / dir-exists / rmdir |
| 0 | 0x50 | `FUN_ffe699ee` | format `I:` and remount |
| 0 | 0x64 | `FUN_ffe6a66c` | dir-exists for every entry of `FFE37414` |
| 0 | 0x6E | `FUN_ffe6a513` | card id plus total and free space |
| 0 | **0x73** | `FUN_ffe6667b` | **mount, create folders and management files, rebuild `$index.dat`** |
| 4 | 1–3 | `FUN_ffe68f0b` | write from the external buffer `0x070E1000`, length `[0x5A1D8]` |
| 5 / 6 | – | `FUN_ffe6a825`, `FUN_ffe6ab94` | recording jobs with `I:\RECBACKUP` journal (see §6) |
| 2 / 3 | – | `FUN_ffe69f51` → `FUN_ffe6a1bf` → `FUN_ffe6db08` | "append stream" set-up; its producer `FUN_ffe6dc65` → `FUN_ffe6e7bf` has no callers, so it is dead code (**I**) |

## 3. Call chain for writing an ALL backup

```
MAIN FUN_fffadc4d  builds hdr + 3 blocks in 0x33800, [0x38164]='B'
MAIN FUN_fffac06e  'B'  -> FUN_fffac0fc: op=5, type=1, folder=1 (3 if [0x395D4]==1), len=0x200, off=0
MAIN FUN_fffad8d2  next 4 blocks -> 0x33800, [0x38164]=2 -> FUN_fffac0a7 -> FUN_fffac0ef: op=6 ... (repeat)
MAIN end           [0x38164]=0x80 -> FUN_fffac1b0: op=0x11, type=0, len=0
        |  frames (0x3707C header, 0x36DE8 data; FUN_fffa6a53 / FUN_fffa7025)
        v
SUB FUN_ffe40678 (frame dispatcher; header + 8 data frames -> EB28/EB49)
  -> FUN_ffe6861a          (build slot 0x22E8C: dir "FTM150\BACKUP", name "CLNFTM150nn"+".dat", 512 B data, [0x9239]=4)
SUB FUN_ffe6b412 (SD task, state 4)
  -> FUN_ffe688b4          (type 1 -> case ffe68bd5;  type 0 op 0x11 -> case ffe68b72)
     -> FUN_ffe68d8d       (path "I:\FTM150\BACKUP\CLNFTM150nn.dat" at 0x923B, job struct)
        -> FUN_ffe6b916    op 5: fopen(path,"w") -> [0x24E20]; fwrite(0x98C3,1,0x200)
                           op 6: fwrite(0x98C3,1,0x200) on [0x24E20]
                           op 0x11: fclose([0x24E20])
     -> on success [0xEF4A]=1 -> id echoed in next SUB frame (MAIN waits for it, 100-tick timeout)
  -> FUN_ffe69ad9 / FUN_ffe69f51 (no-ops for this request: no 0x5A queue entry, type not 2/3)
($index.dat on the card is NOT rebuilt here; see section 9)
```
SUB side **C**. MAIN sequencing **C** for the functions listed (see `main_backup_content.md` (in the ftm150-backup repo) / `link_protocol.md`).
**CORRECTED (2nd pass):** MAIN does not send op 0x73 after a backup (review: op 0x73 comes only from MAIN's SD FORMAT handler `fffb40ca`), and SUB never rebuilds the index from the write path. See section 9.

## 4. Byte layout of `CLNFTM150nn.dat` as SUB writes it

SUB writes each request's decoded payload verbatim and in arrival order. Nothing is inserted between, before or after. **C**

| File offset | Size | Content | Source | Tag |
|---|---|---|---|---|
| 0x00000 | 0x200 | payload of op 5 (the first chunk) | `fopen "w"` truncates/creates, then `fwrite` | C |
| 0x00200 + 0x200·k | 0x200 each | payload of the k-th op 6 | `fwrite` on the same handle; the offset field (always 0) is ignored | C |
| end | – | nothing; op 0x11 only closes the file | `FUN_ffe6b916` | C |
| total | **0x18000** (1 + 191 chunks) | the only size SUB accepts as a CLN/ALL entry when it builds the index | `CMP #0x18000` @`ffe67008` | C |

Each 0x200 payload is MAIN's buffer `0x33800..0x339FF`. MAIN fills it with 4 raw 0x80-byte blocks; the first block of
chunk 0 is the `AH086$` header (MAIN `FUN_fffadc4d`, `FUN_fffad8d2`). So the file is 768 raw 128-byte blocks. It does
**not** contain the 131-byte `[addr][data][sum]` packets: those belong only to MAIN's PC-clone serial path. **C** (MAIN
code); the block order is documented in `main_backup_content.md`.

The other sizes SUB accepts: SYS = 0x400 (2 chunks, `CMP #0x400` @`ffe6769f`, BACKUP folder); MEM = 0xA200 (81 chunks,
`CMP #0xA200` @`ffe67d6f`, folder `FTM150_MEMORY-CH`). **C**

### Restore/read path (SUB side)

MAIN `FUN_fffac267` sends op 0xD (len 0x200). SUB runs `FUN_ffe69250` → `FUN_ffe6bb4e`: `fopen "r"`, `fread 0x200`, and
the data goes back as 8×64-byte hex pieces into MAIN `0x33800`. MAIN `FUN_fffac25a` then sends op 0xC (fread of the
next 0x200 on the same handle), and the final op 0x11 closes the file. **C**

SUB performs **no** content validation. Its only checks are: fopen succeeds, and fread returns exactly the requested
length (otherwise status 0xFFFF). Header and checksum checks happen on MAIN (`FUN_fffadf1d`). **C** A truncated file
therefore fails at the first short read (**I**).

## 5. `$index.dat` (`I:\FTM150\BACKUP\$index.dat`, 0x2D0 = 720 bytes)

Writer: SUB `FUN_ffe6667b`, called on card insertion (`FUN_ffe6b412`, `[0xE1E2]` 0→1) and on op 0x73. **C**

1. If `$index.dat` exists, remove it. Create it again as 0x2D0 zero bytes (`"w"`). **C**
2. `opendir(I:\FTM150\BACKUP)`. Read up to 50 entries into a 0x30-byte-stride table: `+0` 6-byte BCD date,
   `+6` name (24 bytes), `+0x1E` size, `+0x26` reject flags. **C**
3. Reject flags: bit0 = stat failed; bit1 = wrong size; bit3 = first char not `[0-9A-Za-z]` (`FUN_ffe6834e`) or any of
   the first 13 chars outside 0x20–0x7E (`FUN_ffe683c9`); bit2 = no `.DAT` (case-insensitive) within the first 13 chars.
   **C** The `CLN`/`SYS` prefix is not checked: classification is by size only. **C**
4. Date: `stat` gives `struct tm`. Only if `tm_year > 99` (year ≥ 2000): `YY = BCD(year−100)`, `MM = BCD(mon+1)`, then
   DD, hh, mm, ss as BCD via the table `FFE001F4` (`FUN_ffe6b610`). **C**
5. Fill each section with up to 10 entries, newest first, by repeatedly picking the maximum (`YYMMDD`, `hhmmss`). The
   compare is a strict `>` against 0, so files with an all-zero date are never listed. **C**
6. Repeat for BACKUP with size 0x400 (SYS) and for `I:\FTM150_MEMORY-CH` with size 0xA200 (MEM). **C**
7. Write the file: `[CLN section][MEM section][SYS section]`, 0x2D0 bytes, `"w"` (`ffe6667b`, end). **C**
8. Set SUB's software clock (`0x5A214..0x5A228`, `FUN_ffe8cd74`→`FUN_ffe8cd99`) from the newest timestamp found. **C**

Layout (MAIN reads it into `0x3722C`: 0x200 via op 0xD, then 0xD0 via op 0xC, then op 0x11, in `FUN_fffac6f3`,
`FUN_fffac791`, `FUN_fffac8fd`; MAIN code indexes `0x3722C + type*0xF0 + slot*0x18`, name at +6, see `FUN_fffac3bb`
`MUL #0xF0`/`#0x18`):

| Offset | Size | Meaning | Tag |
|---|---|---|---|
| 0x000 | 0xF0 | CLN/ALL section (BACKUP, size 0x18000), MAIN type 0 | C |
| 0x0F0 | 0xF0 | MEM section (FTM150_MEMORY-CH, size 0xA200), MAIN type 1 | C |
| 0x1E0 | 0xF0 | SYS section (BACKUP, size 0x400), MAIN type 2 | C |

Entry (slot `s` at `section + s*0x18`, s = 0 is newest; unused entries are all zero):

| Off | Size | Meaning | Tag |
|---|---|---|---|
| +0x00 | 1 | year − 2000, BCD | C |
| +0x01 | 1 | month 1–12, BCD | C |
| +0x02 | 1 | day, BCD | C |
| +0x03 | 1 | hour, BCD | C |
| +0x04 | 1 | minute, BCD | C |
| +0x05 | 1 | second, BCD | C |
| +0x06 | 16 | file name without `.dat` (as stored in the directory, e.g. `CLNFTM150nn`), NUL-padded | C |
| +0x16 | 2 | always 0 | C |

There is no magic, no count and no checksum. MAIN counts the entries by `name[0] != 0` (`FUN_fffaca61`). **C** MAIN's
`FUN_fffac3bb` updates only its RAM copy (it shifts the entries and puts the new name in slot 0). MAIN never writes
`$Index` back; MAIN code only reads it. **C** (only refs to `$Index` are the reads `fffac6f3/791/8fd`, and `fffac3bb`, which
uses only the slot names). MAIN's name `$Index` + SUB's `.dat` gives the same file as SUB's `$index.dat`, because FAT
names are case-insensitive. **C**

## 6. Other items on the same path

- **`\Backup.bin`** (`FUN_ffe6cd48`, `FUN_ffe6bd8c`, `FUN_ffe6c16c`): file **compaction** for the QSO/WAV management files.
  It copies `<dir>\X` in 0x80-byte records into `<dir>\Backup.bin` (`"a"`), dropping records whose first byte lacks
  bit 7 after the first N kept. It then removes X and renames `Backup.bin` to X. It is triggered by a queued job 0x5A
  (`FUN_ffe69ad9`). **Unrelated to the ALL backup.** C (mechanics), I (purpose)
- **`I:\RECBACKUP`** (`FUN_ffe6a825`, `FUN_ffe6ab94`, `FUN_ffe6b1a5`, `FUN_ffe6b2b6`): a recovery journal for
  recording jobs (types 5/6). It stores the full path of the file being recorded and gets attribute `|3`. It is deleted
  when the recording finishes. On mount, if the journal exists, `FUN_ffe6b1a5` reads the path and repairs that file.
  **Unrelated to the ALL backup.** C (mechanics), I (that the jobs are voice/QSO recordings)
- `I:\LMREPAIR` (`sd_repair_journal_reset` ffe683f6, `fs_repair_journal_setup_inner` ffe540cf): file-system fail-safe journal. **Unrelated** to the ALL backup. `sd_repair_journal_reset` (remove `I:\LMREPAIR`, then `fs_repair_journal_setup('I',4,..)`, `[0xE1E4]=1`) is called only from sd_task (ffe6b5fa), and only when `[0xE1E4]==0 && g_sd_journal_reset_en [0xE1E5]==1 && [0xE1E2]==1`. 0xE1E5 is D-initialised 0 (ROM FFE3DD81) and has no writer (direct, base+disp, indexed, block op or pointer), so **the reset never runs**. The journal is still opened/replayed by fs_repair_journal_setup from ffe6b64c and sd_index_rebuild. **C** (open_OC.md §3)
- `FUN_ffe6667b` also creates the folders in `FFE37414` (`FTM150`, `FTM150\BACKUP`, `FTM150_MEMORY-CH`, `QSOLOG`) and the
  QSO/WAV management files (`FFE37438..`). **C**

## 7. Open questions

1. Where SUB's clock (`0x5A214`) gets the current date from, beyond "newest index timestamp at mount" (MAIN GPS time?).
   This decides the file's FAT mtime and therefore its index date and sort order. The index ignores files dated before 2000.
2. ~~Whether MAIN always sends op 0x73 after a backup~~ Answered in section 9: it does not, and the card's `$index.dat` stays stale until the next mount.
3. The vendor of the FAT/stdio library (it has `C:\stdin`, `ENV1=temp01` and errno-style codes); this does not affect the format.
4. Op 0x11 leaves `[0x24E20]` dangling and issues a 0-byte fwrite. It looks harmless, but this was not verified.
5. The MEM first-chunk composition: 0xA200 implies MAIN starts memory A at 0x800 for mode 1 (**I**; MAIN topic).

## 8. Corrections from the second pass (text bundle + flash only)

- **`FUN_ffe5408a` is not "mount".** It sets up the `X:\LMREPAIR` fail-safe journal (open, replay or create). Mounting is
  `FUN_ffe53ad6` (`fs_mount`), which calls driver command 7. The card-detect poll `FUN_ffe610da` calls it and sets `[0xE1E2]=1`. **C** (call graph, string `FFE8FBD4`)
- **Lock and unlock are stubs.** `FUN_ffe44320` returns the constant `0x1F130` and `FUN_ffe44330` returns 0 (no RTOS). The same is true of the
  FAT and cache locks `ffe441a3/ae`, `ffe4417b/86` and `ffe441cb/d6`. **C** (disasm)
- **Errno:** `FUN_ffe4d2cb(err, fp)` stores `err` in `[0x20980]` and, when fp ≠ 0, in `fp+0x10`. `FUN_ffe4d2bd` and `FUN_ffe44167` both
  return `[0x20980]`. **C**
- **`[0x9641]` bits** (corrects `link_protocol.md`, which had "0x08 = done"): `FUN_ffe688b4` sets **0x40 when any job fails**. It sets **0x08 only when op
  0x12 fails**. `FUN_ffe41051` clears the byte after each reply. **C**. `[0x963F]`: 1 = reset/no card (`ffe6842c`), 6 = writing, 7 = reading,
  5 = idle after the ack (`ffe41051`). **C**
- **The decompiler hides many return values.** Most FS functions return in R1, but the bundle's decomp shows them as `void`, and patterns like
  `x = param_1; FUN(); if (x == 0)` actually test R1. Check the disasm before reading a return value.

## 9. When does SUB rebuild `$index.dat`?

`FUN_ffe6667b` has exactly three call sites (disasm `BSR.W 0xffe6667b`). It is not referenced as a pointer anywhere in flash. **C**

| Call site | Condition | Reached after a backup? |
|---|---|---|
| `ffe68b16` in `FUN_ffe688b4` | op **0x73** (type 0) | No. MAIN sends op 0x73 only from SD FORMAT (`fffb40ca`, review) |
| `ffe6b43c` in `FUN_ffe6b412` (sd_task) | `[0xE1E2]` (card mounted) differs from `[0x963C]` and is 1. This is the mount edge set by `FUN_ffe610da` when the card is present but not mounted: power-up or card insertion | Only on the next power-up or card insertion |
| `ffe6b534` in `FUN_ffe6b412` | `[0x9239]==3` | **Never.** The only live writes of `[0x9239]` are `#4` (`ffe688a5`, `FUN_ffe6861a`) and `#0` (sd_task); `#3` is written only by `sd_request_reindex` `ffe66668`, which nothing calls. This branch is dead code |

The write path never reaches the index rebuild. That path is op 5 → `FUN_ffe68d8d` → `FUN_ffe6b916` (fopen/fwrite), op 6 (fwrite) and op 0x11 (fclose).
`FUN_ffe688b4` calls only `ffe68d8d` for these ops, then `ffe69ad9`/`ffe69f51`, and neither of those calls `ffe6667b`. **C**

**Conclusion (C for SUB):** after a backup, the `$index.dat` on the card is **stale**. It does not list the new `CLNFTM150nn.dat` until SUB
remounts the card, which happens at the next power-up or card re-insertion, or until a FORMAT sends op 0x73. While the radio stays on, MAIN works from its own RAM
copy at `0x3722C`, which `FUN_fffac3bb` updates by shifting the entries and inserting the new name (MAIN side, see section 5). At the next boot SUB rescans the
folder, and the new file appears **if** its FAT timestamp is in 2000 or later and its size is exactly 0x18000. (I) A file
written while SUB's clock (`0x5A214`) is unset may get a pre-2000 date and then never appear in the index.

## 10. Block device driver (SD card below the FS)

**Interface: native SD host interface (SDHI) at `0x8AC00`, 4-bit bus, with DMAC channel 3. It does not use SPI, and there is no software CRC (the SDHI
checks CRC7/CRC16 in hardware; the only CRC in SUB, a CRC-16 0x1021 table at FFE2F354, is used by uncalled code alone, see open_G1.md).** **C**. The peripheral layout (SDHI at 0x8AC00, SDRST 0x8ADC0, SDDMAEN 0x8ADB0,
DMAC3 at 0x820C0, DMRSR3 0x8740C, GROUPBL1 = vector 111) matches the RX64M/RX65N family, not RX62T. **I** (register map from the Renesas manuals; usage **C**)

Layers (top to bottom):

1. **FS → driver.** `fs_dev_read`/`fs_dev_write` (`ffe4d4bd`/`ffe4d54e`) call `vol->drv(vol, cmd, sector, buf, count)` at vol+0x18. For
   drive I: (`vol` = `0x22B0C`) the driver is `FUN_ffe61283` (`sd_drv_entry`). It was registered by `FUN_ffe61364` →
   `fs_attach_drive(vol,'I',0xFFE61283,0,removable=1,512)`. `sd_drv_entry` sets context `0x22E78 = {&card 0x22B7C, &ops FFE37008}` and calls
   `FUN_ffe63035`. **C**
2. **Driver commands** (`FUN_ffe63035`): 1 = read (`ffe62cef`), 2 = write (`ffe62d5c`), 5 = init (`ffe62ff6`), 7 = mount (`ffe62e74`), 8 = unmount
   (`ffe62fd6`), 9 = card present (`ffe62ce1`). Read and write need vol+0x58 bit 6 (card inserted). They add the partition LBA from vol+0x30 and retry up to 3×. **C**
3. **SD protocol layer** (`ffe61484`–`ffe62dc9`):
   - Mount (`ffe62e74`) runs `sd_card_identify` (`ffe6299e`): CMD0 (`ffe61484`), then CMD8 arg 0x1AA, CMD5 probe and
     CMD55+ACMD41 arg 0x41000000 + OCR bits (`ffe61654`). For v1 cards or MMC it falls back to ACMD41 0x00FF8000 or CMD1 (`ffe614da`). Then CMD2 (`ffe618f4`, CID →
     card+0x211) and CMD3 (`ffe61963`, RCA → card+0x2AA).
   - Next come CMD9 (CSD → +0x201) and CMD10 (`ffe62ad0`), CMD7+CMD16 (`ffe62b38`), ACMD51 SCR (`ffe61f5f`), ACMD6 bus width (`ffe6212b`), the CMD6
     high-speed switch (`ffe622e4`/`ffe628be`) and ACMD13 (`ffe621c6`).
   - Finally it reads the MBR and BPB (`ffe62dc9` → `fs_parse_mbr`/`fs_parse_bpb`/`fs_parse_fsinfo`) and sets vol+0x58 bit 7 (mounted).
   - Card type: card+0x2C0 bit1 = high capacity. `[0xE6BA]` = 1 for SDSC/v1 and 2 for SDHC; op 0x6E returns it. Sector reads (`ffe62bbf`) and writes (`ffe62c45`) use a byte
     address (`lba<<9`) on SDSC and the LBA on SDHC, after a CMD13 status check (`ffe61e4f`). **C**
4. **SDHI host ops table `FFE37008`** (26 pointers), table offset → function:

   | Off | Function |
   |---|---|
   | +0x00 | `sdhi_set_clock` `ffe643cc`: SDCLKCR 0x140 (init, /256), then 0x101/0x100 |
   | +0x04 | `sdhi_clock_stop` `ffe64489` |
   | +0x08 | card detect `ffe644bc`: SDSTS1 bit 5 → 0 or −6 |
   | +0x0C | write-protect `ffe644d8`: a stub that always returns 0 |
   | +0x20 | soft reset `ffe6450b` (SDRST) |
   | +0x2C | bus width `ffe64533`: SDOPT 0x40EE (4-bit) or 0xC0EE (1-bit) |
   | +0x44 | wait for event `ffe64571` |
   | +0x48 | send command `ffe647df` → `ffe646c5`: SDARG, then SDCMD from table `FFE36C9C`, or `FFE36D1C` for ACMDs (e.g. CMD0 0x300, CMD8 0x408, CMD17 0x1C11, CMD18 0x3C12, CMD24 0xC18, CMD25 0x2C19, ACMD41 0x769) |
   | +0x4C | get response `ffe64801` (SDRSP10..76 → card+0x2B0) |
   | +0x50 | CMD16 + SDSIZE/SDBLKCNT/SDSTOP `ffe64905` |
   | +0x54 | CMD12 `ffe64983` |
   | +0x58 | read blocks `ffe64a0a` → `ffe64a81` (CMD17/18) |
   | +0x5C | PIO FIFO read `ffe64b81` |
   | +0x60 | write blocks `ffe64be7` → `ffe64c0b` (CMD24/25) |
   | +0x64 | hardware init `ffe64d0b`: pins `ffe64db7`, SDRST, DMAC3 `ffe64f07` |

   Unused slots are stubs. **C**
5. **Data transfer: DMAC3 in block mode, 0x80 longwords per 512-byte block**, between `SDHI_SDBUFR` (0x8AC60) and the buffer (`ffe6430d` read,
   `ffe64367` write; `ffe64fb2`/`ffe6504c` set up DMSAR/DMDAR/DMCRA/DMCRB/DMTMD/DMAMD). DMRSR3 = 44, so the SDHI buffer-access request
   (vector 44, `ffe64d9f`) triggers the transfers. Completion is DMAC3I (vector 123, `ffe64ef9` → event bit 4 in `[0x5A2D0]`), followed by polling DMSTS3.ACT. **C**
6. **Card detect:** the SDHI CD pin, through GROUPBL1 (vector 111, `ffe64d91` → `ffe61048`). SDSTS1 bit 4 (CDIN) sets vol+0x58 bit 6, and bit 3
   (CDRM) clears it. `sd_task` → `ffe610da` then mounts (`fs_mount`, `[0xE1E2]=1`) or unmounts (`[0xE1E2]=0`). Pins (`ffe64db7`): PFS=0x1A on
   P75–P77, P80, P81 and PC2–PC4, i.e. the SDHI CLK/CMD/D0–D3/CD/WP. Which pin carries which signal is **I**. **C** for the rest
7. **FS caches:** a FAT sector cache at vol+0x44 (buffer `0x1E84`, 0x3296 B, 5 sectors per entry, entries of 0x206 B) and a data/directory cache at vol+0x4C (buffer
   `0x511A`, 0x4100 B, 8 sectors per entry, 0x208 B), both LRU with dirty bits. `fs_sync_volume` (`ffe4b07a`) flushes both. FAT writes are mirrored to
   FAT2 when the cache is off (`ffe52741`). **C**

Volume struct (0x70 B, drive I: at `0x22B0C`): +4 sectors/cluster, +6 reserved sectors, +8 number of FATs, +0xA root entries, +0xC FAT size,
+0x10 FS type (0x0C, 0x10, `' '`=FAT32, `'@'`=exFAT), +0x11 drive letter, +0x14 total sectors, +0x18 driver function, +0x24 driver context,
+0x28 next-free hint, +0x30 partition LBA, +0x34 root cluster, +0x3A FSInfo sector, +0x3C free count, +0x44/+0x4C caches, +0x58 flags
(bit0 removable, bit5 write-protected, bit6 card present, bit7 mounted), +0x5C sector size, +0x6C bit4 = LMREPAIR journal on. **C**

## 11. Function names

Names applied in `annotations/sub/sub_sd.tsv` (program `sub`; 306 functions, 94 globals/registers), grouped by layer:

| Layer | Names (address) |
|---|---|
| Link RX/TX | `link_task` ffe4041d, `link_rx_assemble_frame` ffe40591, `link_handle_frame` ffe40678, `link_build_reply` ffe41051, `link_hex_byte` ffe400ae, `serial_read/write` ffe41f91/ffe41c60, `sci2_rxi_isr` ffe430bb (vec 62), `sci2_txi_isr` ffe4313e (vec 63), `isr_groupbl0` ffe435c5 |
| SD jobs | `sd_job_submit` ffe6861a, `sd_task` ffe6b412, `sd_job_dispatch` ffe688b4, `sd_job_write` ffe68d8d, `sd_job_read` ffe69250, `sd_index_rebuild` ffe6667b, `sd_write_file` ffe6b78a, `sd_stream_write` ffe6b916, `sd_stream_read` ffe6bb4e, `sd_read_file` ffe6ba24, `sd_file_size` ffe6bcd5, `sd_mkdir/rmdir/dir_exists/remove/rename` ffe6b712/b738/b75e/bd66/bd3b, `sd_fclose_if_open` ffe6c752, `sd_backup_bin_paths` ffe6cd48, `sd_compact_start/step` ffe6bd8c/ffe6c16c |
| FS API | `fs_fopen` ffe443d2, `fs_fwrite` ffe4699d, `fs_fread` ffe4633b, `fs_fseek` ffe477d9, `fs_fclose` ffe452a4, `fs_fflush` ffe456b4, `fs_remove` ffe4880c, `fs_rename` ffe480db, `fs_mkdir` ffe59690, `fs_rmdir` ffe59d14, `fs_opendir/readdir/closedir` ffe5a195/ffe5a780/ffe5a706, `fs_stat` ffe55b6d, `fs_chmod` ffe55df2, `fs_fgetsize` ffe571c2, `fs_format` ffe57aaa, `fs_get_total_space/free_space` ffe5725d/ffe5741a, `fs_repair_journal_setup` ffe5408a (each with an `_inner`) |
| FS core | `fs_init` ffe535ca, `fs_attach_drive` ffe536ff, `fs_mount` ffe53ad6, `fs_unmount` ffe53bfb, `fs_dev_read/write` ffe4d4bd/ffe4d54e, `fs_parse_mbr/bpb/fsinfo` ffe525aa/ffe5247f/ffe523f5, `fs_fat_access` ffe52926, `fs_fat_alloc_cluster` ffe52bcf, `fs_fat_free_chain` ffe52821, `fs_fat_next_cluster` ffe52d5a, caches ffe4a764..ffe4b199, `fs_set_errno` ffe4d2cb, `fs_get_errno` ffe4d2bd |
| SD driver | `sd_drv_entry` ffe61283, `sd_drv_dispatch` ffe63035, `sd_card_mount` ffe62e74, `sd_card_identify` ffe6299e, `sd_read_sectors/write_sectors` ffe62bbf/ffe62c45, `sd_poll_card` ffe610da, `sd_card_detect_handler` ffe61048 |
| SDHI/DMA | `sdhi_*` ffe643cc..ffe64d0b, `dmac3_*` ffe64f07..ffe650ac, `isr_dmac3` ffe64ef9 (vec 123), `isr_groupbl1` ffe64d91 (vec 111) |
| Runtime | `strcpy` ffe8d269, `strrchr` ffe8d273, `memcmp` ffe8d28c, `memcpy` ffe8d2b0; the FS's private `fs_mem*/fs_str*`, `ld/st_le16/32`, SJIS↔UCS-2 helpers |

Open: the exact meaning of the FS-internal directory functions `ffe4dc08`/`ffe4d637` (named **I**); the exFAT code paths (exFAT is detected and accepted at
mount, but the exFAT-specific allocation code was not traced); and the FS vendor (it uses SJIS, drive letters and an `LMREPAIR` journal, so it is not FatFs).
