# MAIN <-> SUB serial link used for SD-card backup (link_protocol)

*Source: MAIN `fffac000`–`fffadfff` link/backup/clone code and SUB link handler. Dated 2026-11-14. Cleaned copy of the workspace findings file.*

Scope: how MAIN ships settings-memory data to SUB, which writes `CLNFTM150nn.dat` (and the MEM/SYS files).
Every claim is marked **CONFIRMED** (seen in code/data) or **INFERRED** (reasoned).

## 0. Correction to the starting hypothesis

The 131-byte `[u16 addr][128 data][sum8]` packets assembled by `FUN_fffae7da` from the ring buffer at
`0x309F0` are **not** the SD backup transport. They belong to the **radio-to-radio CLONE** protocol on
MAIN **SCI1** (the external data-jack port):

- `FUN_fffae7c5` (dispatches to `fffae7da` RX / `fffaea80` TX) is called only from `FUN_fffb4790` and
  `FUN_fffb48b3`. `fffb4790` calls `FUN_fffaec33` (clone send start), `fffb48b3` calls `FUN_fffaea57` (clone receive start).
  The strings `CLONETX` (`FFF832B7`) and `CLONERX` (`FFF832BF`) are in ROM. **CONFIRMED** (call graph, strings).
  That these two functions are the CLONETX/CLONERX menu handlers is **INFERRED**.
  **[main_backup, text bundle] Now CONFIRMED:** they are entries 57/58 of the SET-item handler table `0xFFF85DDC`,
  matching the menu strings `CLONETX`/`CLONERX` (item 46 `BACKUP` = `fffb3dae`, 48 `FORMAT` = `fffb40ca`).
- The SD backup instead uses MAIN **SCI6** at 500 kbit/s and SUB **SCI2**, with fixed-length 220-byte (MAIN->SUB) and
  210-byte (SUB->MAIN) frames. The backup data travels as **hex ASCII**, 64 bytes per frame, in 512-byte
  transactions. Block addresses and checksums are not sent. **CONFIRMED** (sections 2-4).

Section 6 still documents the SCI1 clone protocol, because it shares the 131-byte block format and the
`AH086$` header.

## 1. Channels and baud rates

| CPU | Channel | Registers | Role | SMR / BRR / SEMR | Baud | Evidence |
|---|---|---|---|---|---|---|
| MAIN | SCI6 | `0x8A0C0`..`C7` | **link to SUB** | SMR=0x00, BRR=0x02, SEMR=0x00 (`FUN_fff90c31`) | PCLK/(32*3) = **500 000** @ PCLK 48 MHz | regs CONFIRMED; PCLK INFERRED |
| SUB | SCI2 ("port 0") | `0x8A040`..`47` | **link to MAIN** | config word 5000 (=500 000/100) at `FFE2F33C`; table entry `FFE00128` = SMR 0x00, BRR 0x05, SEMR=0x10 (ABCS) | PCLK/(16*6) = **500 000** @ 48 MHz | CONFIRMED (table + init `FUN_ffe4203f`, `FUN_ffe42d69`) |
| MAIN | SCI1 | `0x8A020`..`27` | external clone / PC-command port | SMR=0x01, BRR=0x4D, SEMR=0x40 (`FUN_fff90c31`, `FUN_fffb49d0`) | PCLK/(32*2*78) = **9600** @ 48 MHz (SEMR bit 6 = BGDM halves the divisor; open_OJ.md §1) (an alternative SMR=0/BRR=0x26 -> 38 400 setting exists in `fffb4790`) | regs CONFIRMED; baud INFERRED |

**[main_backup edit]** The SMR=0/SEMR=0/BRR=0x26 setting (**38 400 bit/s** at 48 MHz, I) is the **clone** speed: both `fffb4790` (CLONETX) and `fffb48b3` (CLONERX) program it right before `fffaec33`/`fffaea57`, and `fffb49d0` restores the 9600-baud PC-port setting afterwards (SMR=1, SCMR=0xF2, SEMR=0x40). **CONFIRMED** (register writes). The PC command mode itself is entered at boot by `fff90555`: it sends 0x20 and, if the reply is `'0'` (0x30), sets `[0x397CC]` bit4 (PC mode). **CONFIRMED**.
| SUB | SCI6 ("port 2") | `0x8A0C0` | other (cfg 0x480 -> 115 200) | `FFE2F348` | 115 200 | CONFIRMED (cfg); its purpose (likely Bluetooth) is not checked |
| SUB | SCI1 ("port 3"), SCIFA10 `0xD0040` ("port 1") | | other | cfg 96 -> 9600 | 9600 | CONFIRMED (cfg) |

PCLK = 48 MHz is **INFERRED**. Every SUB baud-table entry (`FFE00118`–`FFE0012B`, keyed by baud/100: 0x30, default,
0x90, 0xC0, 0x180, 0x1E0, 0x9C4, 0x480, 5000, 0x3C0) gives its nominal rate to within 0.2 % at 48 MHz with ABCS=1,
and MAIN's SCI6 setting gives exactly 500 k only at 48 MHz. The two ends therefore match. **INFERRED (strong)**.

Interrupt vectors (vector numbers match the RX64M/RX65x layout, where RXIn/TXIn are fixed vectors and TEI/ERI go through GROUPBL0 = 110):

| CPU | Vector | Handler | Function | Evidence |
|---|---|---|---|---|
| MAIN | 86 (RXI6) | `FUN_fffa6ed5` | SUB->MAIN frame receiver into `0x37158` | CONFIRMED (table `FFF86318`) |
| MAIN | 87 (TXI6) | `FUN_fffa6e84` | sends bytes 1..0xDB of `0x3707C` | CONFIRMED |
| MAIN | 60 (RXI1) | `FUN_fffacb7f` | SCI1 RDR -> ring `0x309F0[64]`, head `[0x39A64]` | CONFIRMED |
| MAIN | 61 (TXI1) | `FUN_fffacc65` | SCI1 TX from `0x37C2E` (or `0x37B9E` when `[0x397CC]&0x10`), count `[0x39A6A]` | CONFIRMED |
| MAIN | 110 (GROUPBL0) | `FUN_fffba468` -> `fffacbef` | SCI1 error clear | CONFIRMED (callers) |
| MAIN | 110 (GROUPBL0) | `FUN_fffba468` -> `fffa6fed` | **[main_backup edit]** SCI6 error: GRPBL0 bit13 (bit3 = SCI1). Clears SSR errors and drops the frame (`[0x374FD]=0xD2`) | CONFIRMED |
| MAIN | 129 | `FUN_fff90f8f` | periodic tick; sets `[0x3979E]` bit0 (send a data frame) and `[0x3979C]` bit5 (send a status frame) | CONFIRMED (table); meaning INFERRED |
| SUB | 62 (RXI2) | `FUN_ffe430bb` | RDR -> callback `[0xF0D4]` = `FUN_ffe41e76` -> RX ring `0x02C4` (size 0x1000) | CONFIRMED (table `FFE3D96C`, `FUN_ffe418e4`) |
| SUB | 63 (TXI2) | `FUN_ffe4313e` | callback `[0xF0D0]` = `FUN_ffe41dc8` <- TX ring `0x12C4` (size 0x800) | CONFIRMED |

SUB generic serial API: `FUN_ffe41c60(port, buf, len)` = write to TX ring, `FUN_ffe41f91(port, buf, len)` = read RX ring;
the ring descriptors are at `0xF070 + 0x18*port`, initialised from ROM `FFE36FD8`. **CONFIRMED**.

## 2. Frame formats on the MAIN<->SUB link

The frames are raw binary and fixed-length, with **no length field and no checksum**. Framing relies on a sync byte with the top bit(s) set. Every later byte must
stay below 0x80 (MAIN receiver) or below 0xF0 (SUB receiver). This is why bulk data is hex-ASCII encoded.

### 2.1 MAIN -> SUB, 220 bytes (0xDC)

Sender: `FUN_fffa693d` picks a source, `FUN_fffa6a53` copies 0x5F words (0xBE bytes) into `0x3707C`, appends the
trailer and starts TX. TXI6 sends 0xDC bytes. **CONFIRMED**.
Receiver: `FUN_ffe40591` (SUB) reads port 0. A byte with `(b & 0xF0) == 0xF0` restarts the frame at `0xEF50`, and the
frame is complete after 0xDC bytes (`[0xF054]=3`). `FUN_ffe40678` processes it. **CONFIRMED**.

Byte 0 selects the frame kind (`FUN_ffe40678` switch on `[0xEF50]`, values 0xF0..0xFF):

**(a) Data frame, `FF 01`** (source `0x36DE8`, built by `FUN_fffa7025`; sent when `[0x3979E]` bit0 is set):

| Off | Size | MAIN source | SUB dest | Meaning | Evidence |
|---|---|---|---|---|---|
| 0 | 1 | const 0xFF | `EF50` | sync / frame kind | CONFIRMED |
| 1 | 1 | 0x01 (0x00 = idle frame) | `EF51` | 1 = carries file data | CONFIRMED |
| 2 | 1 | `[0x395CD]` | `EF52` | transaction id (1..0x7F), must equal the id from the last status frame (`[0x2C2]`) | CONFIRMED |
| 3 | 1 | `[0x395CA]` | `EF53` | payload byte count in this frame (1..0x40) | CONFIRMED |
| 4 | 1 | `[0x395CB]` | `EF54` | chunk index, 1-based (SUB accepts 1..0x10) | CONFIRMED |
| 5 | 1 | `[0x395CC]` | `EF55` | last chunk index (MAIN uses 8 -> 8*64 = 512 bytes) | CONFIRMED |
| 6 | 0x80 | `0x380D2` | `EF56` | payload: `count` bytes as upper-case hex ASCII, high nibble first, zero padded | CONFIRMED (`FUN_fffac679`, `fffa7025`; SUB `FUN_ffe400ae`) |
| 0x86 | 0x56 | rest of `0x36E6E..` | | unused | INFERRED |

Idle form: `FF 00 (00|08) ...`. Byte 2 is 0x08 when `[0x397A4]&0x10` is clear. **CONFIRMED**.
The payload source is the 512-byte buffer `0x33800`: chunk k carries bytes `0x33800[(k-1)*64 .. +count]`. **CONFIRMED** (`fffac679` builds chunk 1, `fffa7025` builds the next chunk after each send).

**(b) Status/command frame** (sources `0x36C44`/`0x36AA0`/`0x36D0C`/`0x36B68`, chosen by `[0x3979C]`; byte 0 is a
0xF? value; `FUN_ffe40678` handles 0xF0, 0xF3, 0xFB etc.). Its trailer, written by `FUN_fffa6a53`, carries the SD-job request:

**[main_backup correction]** Only sources `0x36AA0`/`0x36C44` (built by `fffa7170`) get the trailer below. For
`0x36B68`/`0x36D0C` (built by `fffa79fc`) and for the data frame `0x36DE8`, `fffa6a53` copies all 0xDC bytes from the
source and appends nothing (it tests the source pointer after the 0x5F-word copy against `0x36C26`/`0x36DCA`/`0x36EA6`).
The job id therefore reaches SUB only in A-type status frames. `fffa6a53` also stores the id it sent in `[0x395CF]`,
and `fffa7025` sends payload only while `[0x395CF]==[0x395CD]`, i.e. after the status frame announcing the job. **CONFIRMED**.

| Off | Size | MAIN source | SUB dest | Meaning | Evidence |
|---|---|---|---|---|---|
| 0x86 | 4 | hex of `[0x39A78]` (u16) | `EFD6`->`EB28` | transfer length in bytes, as **big-endian hex text** | CONFIRMED |
| 0x8A | 8 | hex of `[0x300E8]` (u32) | `EFDA`->`EB2C` | 32-bit file offset/parameter; MAIN always sends 0 | CONFIRMED (all writers store 0); meaning INFERRED |
| 0xBD | 1 | `[0x395CD]` | `F00D` -> `EB30`, `[0x2C2]` | transaction id; 0 = no job. A **new id starts a job on SUB** | CONFIRMED |
| 0xBE..0xC6 | 9 | `3980E`,table,`397C9`,flags,`3956F`,`39808`,`39809`,`3980D`,PMG flag | `F00E`..`F016` | backlight colour, dimmer level, mic/TX line flags, BT/VOX flags, BT request, VOX threshold, VOX delay, LCD contrast, PMG active (not part of backup); byte table in open_OI.md §3.1 | CONFIRMED |
| 0xC7 | 1 | `[0x395D1]` | `F017`->`EB31` | **opcode** (table 2.3) | CONFIRMED |
| 0xC8 | 1 | `[0x395D2]` | `F018`->`EB32` | p1: 1 = data follows in data frames | CONFIRMED (SUB waits for data when p1==1 && len!=0) |
| 0xC9 | 1 | `[0x395D3]` | `F019`->`EB33` | p2: directory selector: 1 -> `FTM150\BACKUP`, 3 -> `FTM150_MEMORY-CH`, 4 -> `QSOLOG` (ptr table `FFE37414`) | CONFIRMED |
| 0xCA | 16 | `0x38152..0x38161` | `F01A`->`EB34` | file name, NUL padded (e.g. `CLNFTM150nn`, `$Index`) | CONFIRMED |
| 0xDA | 2 | | | unused | INFERRED |

Bytes 0x86..0x91 and 0xBD.. are zeroed when `[0x395CD]==0`. **CONFIRMED**.

### 2.2 SUB -> MAIN, 210 bytes (0xD2)

Built by `FUN_ffe41051` in SUB RAM `0x31..0x102`, sent with `FUN_ffe41c60(0, 0x31, 0xD2)`. It is sent once after each MAIN
frame is processed (end of `FUN_ffe40678`). **CONFIRMED**. MAIN RXI6 `FUN_fffa6ed5`: a byte with bit7 set = sync
(stored in `[0x393E3]`, index=1). Bytes 1..3 are **added** 7-bit-wise to the previous values (they look like delta counters). Bytes 4..0xD1 are stored
plainly into `0x37158+i`. When the frame is complete, `[0x397AF]|=1` is set and `FUN_fff92b96` -> `FUN_fffb0706` parses it. **CONFIRMED**.

| Off | SUB source | MAIN dest | Meaning | Evidence |
|---|---|---|---|---|
| 0 | `0x80 | FUN_ffe654ef()` | `393E3` | sync (bit7) + data | CONFIRMED |
| 0x40 | `[0x963F]` | `37198` | SUB SD state: 0 boot, 1 no usable card, 5 ready, 6 writing, 7 reading; SUB never sends 2–4 (open_OK.md) | CONFIRMED |
| 0x41 | `[0x9640]` | `37199`->`395C2` | SD flags; bit 1 = card full (errno −11), the only bit MAIN reads (open_OK.md) | CONFIRMED |
| 0x42 | `[0x9641]` (+4) | `3719A`->`395C3` | job result flags: 0x40 = error (MAIN aborts, `FUN_fffabf24`), 0x08 = done | copy CONFIRMED; bit meanings INFERRED |
| 0x43 | `[0x9642]` | `3719B`->`395C4` | | CONFIRMED |
| 0x4E | `[0xEB30]` | `371A6`->`395C5` | **reply / ACK = transaction id** of the finished job | CONFIRMED |
| 0x4F | `[0x80]` | `371A7`->`395C6` | read-back byte count in this frame (<=0x40) | CONFIRMED |
| 0x50 | `[0x2BF]` | `371A8`->`395C7` | read-back chunk index (1-based, MAIN requires sequence) | CONFIRMED |
| 0x51 | `[0x2C0]` | `371A9`->`395C9` | read-back chunk total (non-zero = hex data present) | CONFIRMED |
| 0x52 | 0x80 | `371AA`->`0x38092` | 64 bytes as hex ASCII (file data read from SD) | CONFIRMED |

### 2.3 Opcodes (`[0x395D1]` -> SUB `EB31`)

| Op | Set by (MAIN) | Trigger `[0x38164]` | p1 / p2 / len | Meaning | Evidence |
|---|---|---|---|---|---|
| 0x05 | `fffac0fc`->`fffac109` | 0x42 'B' | 1 / (3 if `[0x395D4]==1` else 1) / 0x200 | **open/create file + write first 512 bytes** | CONFIRMED (fields); "create" INFERRED |
| 0x06 | `fffac0ef`->`fffac109` | 0x02 | same | **write next 512 bytes (append)** | CONFIRMED (fields); "append" INFERRED (the offset is always 0) |
| 0x11 | `fffac1b0` | 0x80 | 0 / 1or3 / 0 | **finish/close** (also sent after a read sequence) | CONFIRMED (fields); meaning INFERRED |
| 0x0D | `fffac267`->`fffac274`, `fffac6f3` | 0x21 '!' | 0 / 1or3 / 0x200 | open + read first 512 bytes (restore; `$Index`) | CONFIRMED (fields); meaning INFERRED |
| 0x0C | `fffac25a`->`fffac274`, `fffac791` | 0x01 | 0 / … / 0x200 or 0xD0 | read next block | as above |
| 0x50, 0x73 | `fffac5d0`, `fffac5bf` | 0x10, 0x08 | 0 / 0 / 0 | other SD jobs without data (200-tick timeout) | CONFIRMED (fields), meaning unknown |
| | **[main_backup correction]** | | | Requested **only** by the SET item `FORMAT` (`fffb40ca`): 0x50 then 0x73, then link state 0 (which re-reads `$Index`). So 0x50 = format (I) and 0x73 = rebuild `$index.dat` (SUB side). MAIN never sends 0x73 after a backup. `[0x395D0]=200` is set but the ack handler `fffac63f` never checks it, so these two ops have **no timeout**. | CONFIRMED |
| 0x13 | (SUB-side special case, never sent by MAIN) | | | wait for the end of a USB upload: acknowledged when vendor request 0xD2 sets `[0x2C3]` (open_OK.md) | CONFIRMED (SUB code) |

Data frames are accepted only while `EB31 < 10`, i.e. for ops 5 and 6. **CONFIRMED** (`ffe40678`).

## 3. Backup ("ALL"/CLN) message sequence

MAIN side: the state machine is a function pointer `[0x300E4]` driven by `FUN_fffabf24`. The state table is at `FFF85CC8` (state 5 =
`fffac06e` idle, 10 = `fffac0a7` after a write, 11 = `fffac0cb` after a read, 7 = abort). The block producer `FUN_fffad86f`
-> `fffadc4d` (first) / `fffad8d2` (next) sets `[0x38164]`. **CONFIRMED**.

```
 MAIN                                                         SUB
 1. FUN_fffac3bb: name -> 0x38152 ("CLNFTM150nn")                                  [CONFIRMED per the context briefing]
 2. FUN_fffadc4d: 0x33800 = header(0x80, "AH086$"...) + 3 settings
    blocks (mode-dependent, see 5); [0x38164]=0x42 'B'                             [CONFIRMED]
 3. state 5 (fffac06e) sees 'B' -> op=5, len=0x200, id=++[0x395CE],
    chunks 1..8 of 64 bytes, timeout [0x395D0]=100                                 [CONFIRMED]
 4. STATUS frame: id, op=5, p1=1, p2, len "0200", name  ---------->  ffe40678: new id -> EB28.. filled
                                                                    (p1==1 && len!=0 -> wait for data) [CONFIRMED]
 5. DATA frames FF 01 id cnt=40 idx=1..8 last=8 hex... ---------->  hex->bin into EB49[(idx-1)*64+i];
    (one per [0x3979E] tick; after idx==last [0x395CC]=0)          when idx >= last: FUN_ffe6861a(&EB28)
                                                                    -> SD job ([0x9239]=4)         [CONFIRMED]
 6.                                                   <----------  every reply frame: off 0x4E = EB30 (id)
                                                                    once [0x9641]&0x48 set by the SD job [CONFIRMED]
 7. fffac172: [0x395C5]==id -> [0x38164]=0, state 10               [CONFIRMED]
 8. fffad8d2 refills 0x33800 with the next 4 blocks, [0x38164]=2;
    state 10 -> op=6, new id; repeat 4..7                         [CONFIRMED]
 9. when the address range is exhausted fffad8d2 sets [0x38164]=0x80;
    state 10 -> op=0x11 (len 0), new id; repeat 4,6               [CONFIRMED]
10. fffac215: ACK id -> state 5 (idle)                             [CONFIRMED]
 *  Abort: timeout ([0x395D0] reaches 0) or SUB flag 0x40 in off 0x42 -> FUN_fffacaf4 (state 7) [CONFIRMED code; flag meaning INFERRED]
```

`0x55 -> [0x39851]` and the `[0x38164]=0x80` "header mismatch" belong to the restore/clone paths
(`fffae7da` on a correct `AH086$` clone header; `fffadf1d`), not to this backup sequence. **CONFIRMED** (writers).

## 4. Hand-off to the SD writer (SUB)

- Request block at **`0xEB28`** (passed as `param_1` to **`FUN_ffe6861a`**, from `FUN_ffe40678` only). **CONFIRMED**:

| Off | Addr | Field |
|---|---|---|
| +0x00 | `EB28` u16 | length (0x200 for ops 5/6) |
| +0x04 | `EB2C` u32 | offset/param (0) |
| +0x08 | `EB30` | transaction id |
| +0x09 | `EB31` | opcode |
| +0x0A | `EB32` | p1 |
| +0x0B | `EB33` | p2 (directory index) |
| +0x0C | `EB34` 16 B | file name |
| +0x21 | `EB49` up to 0x400 B | **decoded binary payload** |

- `FUN_ffe6861a` copies op -> `[0x22E8C]`, p1 -> `[0x22E8E]`, p2 -> `[0x22E90]`; the directory string from `FFE37414[p2]`
  -> `*[0x22E94]`; the name with `.dat` appended (`FFE8FCB7`, only for p2 in {1,3,4}) -> `*[0x22E98]`; len -> `[0x22E9C]`/`[0x22EA4]`;
  offset -> `[0x22EA0]`; 0x400 payload bytes -> `*[0x22EAC]`. It then sets `[0x9239]=4` (job pending). The SD job is decoded from there in `sub_sd_writer.md`
  (`FUN_ffe6667b` etc.). **CONFIRMED**.
- The SD writer reports completion through `[0x9641]` (bits 0x48) and `[0x963F]`. `FUN_ffe41051` then echoes the id. **CONFIRMED** (copy path); the exact
  writer functions that set the bits (`ffe688b4`, `ffe6d4f2` write `0x9641`) were not traced.

## 5. What ends up in the `.dat` file (key question)

- The link carries **only 128-byte settings blocks packed four to a 512-byte transaction**. No block addresses and no per-block
  sum8 go over the link (MAIN copies the `0x37F2E` read buffer straight into `0x33800+0x80*k`; `fffadc4d`, `fffad8d2`).
  **CONFIRMED**.
- The 64-byte frames are hex encoded on the wire, and SUB decodes them back to binary before the hand-off (`FUN_ffe400ae` -> `EB49`). The file
  therefore gets **binary** bytes, not hex text. **CONFIRMED** for the hand-off buffer; the writer's use of `len` bytes from `*[0x22EAC]` is **INFERRED**.
- So the `.dat` file should be **a plain concatenation of 128-byte blocks: the 128-byte `AH086$` header block (with sum8 at +0x7F),
  then the raw settings-memory blocks**. It holds no 131-byte packets. **INFERRED (strong)**: it assumes op 6 appends at the file end, because offset is always 0.
- Block order per mode (`[0x395D4]`). Memory "A" is read by `FUN_fff97e34`, memory "B" by `FUN_fff97eb1`. **CONFIRMED** from code:

| `[0x395D4]` | p2/dir | Transaction 1 (op 5) | Following transactions (op 6) | End | Implied size |
|---|---|---|---|---|---|
| other (0) | 1 `FTM150\BACKUP` | hdr, A:0x80, A:0x100, A:0x180 | A:0x200..0xFFFF (in 0x200 steps, 16-bit wrap ends it), then B:0x0000..0x7FFF | B addr > 0x7FFF | 0x18000 = 98 304 B (INFERRED) |
| 1 | 3 `FTM150_MEMORY-CH` | hdr, A:0x180, A:0x200, A:0x480 | A:0x800..0x61FF, then B:0x0000..0x45FF | B addr > 0x45FF | 0x200+0x5A00+0x4600 = 0xA200 B (INFERRED) |
| 2 | 1 `FTM150\BACKUP` | hdr, A:0x80, A:0x100, A:0x180 | one: A:0x280, A:0x500, A:0x6800, A:0x6880 | next call | 0x400 B (INFERRED) |

  Which of CLN/MEM/SYS corresponds to each mode value is **INFERRED** (mode 0 looks like CLN/"ALL" because it covers the
  whole of A and B, like the clone path does; mode 1 = MEM because of the MEMORY-CH directory; mode 2 = SYS).

## 6. SCI1 clone / command protocol (for reference)

- Command mode (`FUN_fffaccd5`, called from `fff902c7`): frame `[cmd][len][len-1 bytes][sum8]`. Total = len+2 bytes; the last byte
  = sum8 of all previous bytes. cmd 0x30–0x3F -> table index 0–15, cmd 0xF0–0xFE -> index 0x10–0x1E. The handler table is
  `FFF85D0C` (big-endian pointers: 0x30->`ffface20`, 0x31->`fffad37b` … 0xFE->`fffad7af`). Bad cmd/sum -> reply **NAK 0x15**
  (`FUN_fffacde8`). OK reply -> **ACK 0x06** (`FUN_fffacdfe`). ASCII strings from `0x37DAE` are sent by `fffad7fb`. **CONFIRMED**.
- Clone RX (`fffae7da`): 131-byte block `[u16 addr BE][128][sum8 of 130]`, reply 0x06 after each good block. addr 0 = header
  checked against `AH086$`, `[0x393D4]`, `[0x3942D]`, then `[0x39851]=0x55`. Phase 1 writes memory A (`fff97e40`), and addr 0xFF80 switches to
  phase 2 (`[0x397B3]|=0x20`). Phase 2 writes memory B (`fff97ebd`); 0xFFFD = A block 0x80; 0xFFFE = end (ACK, then stop). Bad sum -> no ACK. **CONFIRMED**.
- Clone TX (`fffaec33`/`fffaea80`): sends the header (addr 0), then waits for 0x06 per block. Addresses: A 0x100.. (0x400 is replaced by 0x480) until
  the 16-bit wrap, then B 0x0000..0x7F80, then 0xFFFD (A:0x80), 0xFFFE, 0xFFFF = stop. A non-0x06 reply aborts (`fffae9fd`). The address is sent
  **big-endian** (stored as a u16 at `0x37B9E` by big-endian MAIN). **CONFIRMED**.

## 7. Open questions

1. Exact semantics of op 5 vs 6 (create vs append) and of the always-zero 32-bit offset: confirm in SUB's SD job (`[0x22E8C]` consumers).
2. Whether the SD writer writes exactly `len` (0x200) bytes from `*[0x22EAC]` per job (it copies 0x400). Short final blocks don't occur on MAIN (always 0x200).
3. Meaning of the SUB result bits in `[0x9641]` (0x08/0x40) and state `[0x963F]`; meaning of ops 0x50, 0x73, 0x13.
4. Mapping of `[0x395D4]` values to CLN/MEM/SYS (check `fffac3bb`'s `param_1` against the writer of `[0x395D4]`).
5. Tick rate of vector 129 (`fff90f8f`), which sets the data-frame rate and therefore the backup duration.
6. (Resolved) Status-frame bytes 0..0x85 and 0xBE..0xC6: full byte tables for frames A and B are in open_OI.md.
7. PCLK of both CPUs (48 MHz inferred from the baud tables, not from clock-register setup).

All results come from the analysis bundle and the flash images.

## 8. Link job state machine (MAIN) [main_backup, new]

Handler pointer `[0x300E4]`, state number `[0x395C1]`, table `0xFFF85CC8` (read big-endian from flash.bin). **CONFIRMED**.

| State | Handler | Meaning |
|---|---|---|
| 0-2 | `fffabfd3` | reset job variables, 40-tick wait, then `fffac014` |
| 3 | `fffac037` | follow SUB SD state `[0x37198]` while it is <= 2 |
| 4 | `fffac051` | wait for SUB SD state 5, then read `$Index` |
| 5 | `fffac06e` | idle: dispatch on `[0x38164]` (0x42 op 5, 0x21 op 0x0D, 0x10 op 0x50, 0x08 op 0x73) |
| 6, 7 | `fffac0a6` | empty; 7 = aborted (`fffacaf4`). No code sets state 6 |
| 8, 9 | `fffabfd2` | empty |
| 10 | `fffac0a7` | after a write: 2 -> op 6, 0x80 -> op 0x11 |
| 11 | `fffac0cb` | after a read: 1 -> op 0x0C, 0x80 -> op 0x11 |

`$Index` is only ever **read** by MAIN: op 0x0D len 0x200 into `0x3722C`, op 0x0C len 0xD0 into `0x3742C`, op 0x11, then
`fffaca61` recounts the entries per section into `[0x3978D..F]`. After a backup MAIN updates its RAM copy itself
(`fffac3bb`) and never writes `$Index` to SUB. **CONFIRMED**.

SUB SD state `[0x37198]` (SUB frame +0x40) drives it: `fffabf24` drops back to that state whenever it is < 4 while the
link state is > 3. **CONFIRMED** (values' meaning INFERRED: 5 = card mounted and index available).

## Function names

Old Ghidra name -> new name (from `annotations/main/main_backup.tsv`).

| Old | New | Conf. |
|---|---|---|
| `FUN_fffb3dae` | `bk_menu_backup` | C |
| `FUN_fffb40ca` | `sd_menu_format` | C |
| `FUN_fffb41c4` | `bk_show_link_error` | C |
| `FUN_fffac3bb` | `bk_pick_slot_name` | C |
| `FUN_fffac50c` | `bk_select_index_name` | C |
| `FUN_fffac54b` | `bk_name_cmp` | C |
| `FUN_fffac6f3` | `bk_index_read_start` | C |
| `FUN_fffac791` | `bk_index_rx_part1` | C |
| `FUN_fffac8fd` | `bk_index_rx_part2` | C |
| `FUN_fffaca61` | `bk_index_close_wait` | C |
| `FUN_fffad86f` | `bk_poll` | C |
| `FUN_fffad896` | `bk_check_link_abort` | C |
| `FUN_fffadc4d` | `bk_build_header_group` | C |
| `FUN_fffad8d2` | `bk_stream_next_group` | C |
| `FUN_fffadf1d` | `bk_restore_group` | C |
| `FUN_fffae7a3` | `bk_restore_start` | C |
| `FUN_fffabf24` | `link_sm_poll` | C |
| `FUN_fffabf78` | `link_clear_job_result` | C |
| `FUN_fffabf9b` | `link_sm_set_state` | C |
| `FUN_fffabfc4` | `link_sm_set_handler` | C |
| `FUN_fffabfd2` | `link_st_nop` | C |
| `FUN_fffabfd3` | `link_st_reset` | C |
| `FUN_fffac014` | `link_wait_sub_ready` | C |
| `FUN_fffac037` | `link_st3_follow_sub` | C |
| `FUN_fffac051` | `link_st4_wait_card` | C |
| `FUN_fffac061` | `link_start_index_read` | C |
| `FUN_fffac06e` | `link_st5_idle` | C |
| `FUN_fffac0a6` | `link_st6_7_nop` | C |
| `FUN_fffac0a7` | `link_st10_after_write` | C |
| `FUN_fffac0cb` | `link_st11_after_read` | C |
| `FUN_fffac0fc` | `link_req_write_first` | C |
| `FUN_fffac0ef` | `link_req_write_next` | C |
| `FUN_fffac109` | `link_req_write` | C |
| `FUN_fffac172` | `link_wait_write_ack` | C |
| `FUN_fffac1b0` | `link_req_close` | C |
| `FUN_fffac215` | `link_wait_close_ack` | C |
| `FUN_fffac267` | `link_req_read_first` | C |
| `FUN_fffac25a` | `link_req_read_next` | C |
| `FUN_fffac274` | `link_req_read` | C |
| `FUN_fffac2d4` | `link_wait_read_data` | C |
| `FUN_fffac5d0` | `link_req_op50` | C |
| `FUN_fffac5bf` | `link_req_op73` | C |
| `FUN_fffac5e1` | `link_req_nodata` | C |
| `FUN_fffac63f` | `link_wait_nodata_ack` | C |
| `FUN_fffac679` | `link_hex_encode_chunk1` | C |
| `FUN_fffacaf4` | `link_abort` | C |
| `FUN_fffa6878` | `link_frames_init_all_on` | C |
| `FUN_fffa68a1` | `link_frames_init` | C |
| `FUN_fffa68ca` | `link_tick` | C |
| `FUN_fffa693d` | `link_schedule_tx` | C |
| `FUN_fffa6a53` | `link_send_frame` | C |
| `FUN_fffa6e84` | `sci6_txi_isr` | C |
| `FUN_fffa6ed5` | `sci6_rxi_isr` | C |
| `FUN_fffa6fae` | `sci6_rx_enable` | C |
| `FUN_fffa6fed` | `sci6_eri_handler` | C |
| `FUN_fffa7025` | `link_build_data_frame` | C |
| `FUN_fffb0706` | `link_parse_sub_frame` | C |
| `FUN_fffb086f` | `link_set_job_result` | C |
| `FUN_fffba468` | `isr_groupbl0_sci_err` | C |
| `FUN_fff90c31` | `sci_init_sci1_sci6` | C |
| `FUN_fff90555` | `pccmd_probe_at_boot` | C |
| `FUN_fff902c7` | `pccmd_mode_loop` | I |
| `FUN_fffacb2c` | `sci1_rx_reset` | C |
| `FUN_fffacb7f` | `sci1_rxi_isr` | C |
| `FUN_fffacbef` | `sci1_eri_handler` | C |
| `FUN_fffacc20` | `sci1_tx_start` | C |
| `FUN_fffacc65` | `sci1_txi_isr` | C |
| `FUN_fffaccd5` | `pccmd_rx_poll` | C |
| `FUN_fffacde8` | `pccmd_send_nak` | C |
| `FUN_fffacdfe` | `pccmd_send_ack` | C |
| `FUN_ffface14` | `pccmd_send_reply` | C |
| `FUN_fffad7fb` | `sci1_poll_text_tx` | C |
| `FUN_ffface20` | `pccmd_30_recall_mem` | C |
| `FUN_fffad37b` | `pccmd_31_read_adc` | C |
| `FUN_fffacf85` | `pccmd_32_set_bpf_dac` | C |
| `FUN_fffacf34` | `pccmd_33_set_tx_power_dac` | C |
| `FUN_fffad1be` | `pccmd_34_get_smeter` | C |
| `FUN_fffacfd3` | `pccmd_35_tx_on` | C |
| `FUN_fffad003` | `pccmd_36_tx_off` | C |
| `FUN_fffad017` | `pccmd_37_set_tone_level` | C |
| `FUN_fffad061` | `pccmd_38_set_deviation_dac` | C |
| `FUN_fffad088` | `pccmd_39_set_ref_dac` | C |
| `FUN_fffad0d7` | `pccmd_3a_reset` | C |
| `FUN_fffad22f` | `pccmd_3b_get_version` | C |
| `FUN_fffad13b` | `pccmd_3c_set_sql_vol` | C |
| `FUN_fffad176` | `pccmd_3d_send_tone` | C |
| `FUN_ffface83` | `pccmd_3e_set_vfo` | C |
| `FUN_fffad318` | `pccmd_3f_get_destination` | C |
| `FUN_fffad415` | `pccmd_f0_ee_read2` | I |
| `FUN_fffad4e8` | `pccmd_f1_ee_write2` | I |
| `FUN_fffad58c` | `pccmd_f2_factory_reset_off` | C |
| `FUN_fffad5c0` | `pccmd_f3_ee_read64` | C |
| `FUN_fffad635` | `pccmd_f4_ee_write64` | C |
| `FUN_fffad693` | `pccmd_f5_nak` | C |
| `FUN_fffad697` | `pccmd_f6_disable_band_b` | C |
| `FUN_fffacf67` | `pccmd_f7_set_auto_spur` | C |
| `FUN_fffad6c6` | `pccmd_f8_nak` | C |
| `FUN_fffad6ca` | `pccmd_f9_nak` | C |
| `FUN_fffad2a5` | `pccmd_fa_get_sub_version` | I |
| `FUN_fffad6ce` | `pccmd_fb_set_pll_r8_inhibit` | C |
| `FUN_fffad6fd` | `pccmd_fc_set_aic_reg1a` | C |
| `FUN_fffad732` | `pccmd_fd_set_rx_att` | C |
| `FUN_fffad7af` | `pccmd_fe_set_variant` | C |
| `FUN_fffb4790` | `clone_menu_tx` | C |
| `FUN_fffb48b3` | `clone_menu_rx` | C |
| `FUN_fffb49d0` | `clone_sci1_restore` | C |
| `FUN_fffae7c5` | `clone_poll` | C |
| `FUN_fffae7da` | `clone_rx_poll` | C |
| `FUN_fffae9fd` | `clone_abort` | C |
| `FUN_fffaea0d` | `clone_finish` | C |
| `FUN_fffaea15` | `clone_stop` | C |
| `FUN_fffaea3a` | `clone_send_ack` | C |
| `FUN_fffaea57` | `clone_rx_start` | C |
| `FUN_fffaea80` | `clone_tx_poll` | C |
| `FUN_fffaec33` | `clone_tx_start` | C |
