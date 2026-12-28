# Open items, job OG: the audio IC at 0x30 (question 8) and the PLL part (question 9)

*MAIN V01.03. Static analysis of `work/bundle/main` and the ROM bytes, compared with public datasheets. Dated 2026-12-27. New rows: `annotations/main/main_oOG.tsv`.*

Summary: the "audio IC" is a **TI TLV320ADC3101** stereo ADC (**C**) and both PLLs are **TI LMX2571** (**C**). Together they appear to form the digital FM modulator: the ADC samples the transmit audio and the PLL takes 16-bit samples over its FSK I2S input (**I** for the wiring, **C** for how each chip is configured).

Tag C here means that the register-level fit is specific to the part among all candidates tested. No board photo or chip marking was seen, so a package or grade suffix (for example `-EP`), or a register-compatible second source, cannot be told apart.

Datasheets read: TLV320ADC3101 [SLAS553B](https://www.ti.com/lit/ds/symlink/tlv320adc3101.pdf), [TLV320ADC3001](https://www.ti.com/lit/ds/symlink/tlv320adc3001.pdf), [TLV320AIC3120](https://www.ti.com/lit/ds/symlink/tlv320aic3120.pdf), [TLV320AIC3111](https://www.ti.com/lit/ds/symlink/tlv320aic3111.pdf), [TLV320AIC3104](https://www.ti.com/lit/ds/symlink/tlv320aic3104.pdf), TLV320AIC3204 register guide [SLAA557](https://www.ti.com/lit/ug/slaa557/slaa557.pdf), LMX2571 [SNAS654A](https://www.ti.com/lit/ds/symlink/lmx2571.pdf), [LMX2572](https://www.ti.com/lit/ds/symlink/lmx2572.pdf), [LMX2582](https://www.ti.com/lit/ds/symlink/lmx2582.pdf), [LMX2594](https://www.ti.com/lit/ds/symlink/lmx2594.pdf), [LMX2541](https://www.ti.com/lit/ds/symlink/lmx2541.pdf), [LMX2470](https://www.ti.com/lit/ds/symlink/lmx2470.pdf).

## Question 8: the audio IC at 0x30

**Verdict: resolved. TI TLV320ADC3100/3101 family, C; exact part I** (the ADC3100 fits every write too, [open_H1](open_H1.md)). One write that the datasheet leads one to expect (unmuting the right PGA) is missing; see "still unknown".

### Evidence

**Address.** `0x30` is the 8-bit address byte, so the 7-bit address is **0x18** with R/W = 0. `aic_i2c_start_addr` puts the literal `0x30` on the bus with no shift (MAIN fff9a64b, sent at fff9a657), `aic_i2c_send_byte` (MAIN fff9a6c5) tests bits 7 down to 0, and the ninth clock then reads the acknowledge on P67 (fff9a65f–fff9a67f). **C** The ADC3101 answers at `0011 0` + two address pins, so 0x18 means both address pins low.

**All writes.** `aic_write_reg` (MAIN fff9a8b3) is the only caller of the start routine. All its call sites were found by searching the disassembly for the branch target `0xfff9a8b3`: 20 in `ifc_init_regs`, 1 each in the two register `0x34` helpers, 3 in `ifc_apply_reg1a_cal` and 6 in `rf_commit_tune_sched_rx`. Register 0 is a page select, which the earlier notes missed: the last group of init writes goes to page 1. Order is as written.

| Page/reg | Value | Where (MAIN) | When | ADC3101 meaning |
|---|---|---|---|---|
| 0/0x00 | 00 | fff8af44 | init | page 0 |
| 0/0x01 | 01 | fff8af4c | init, then 200 short delays | software reset |
| 0/0x04 | 03 | fff8af69 | init | PLL input = MCLK, codec clock = PLL |
| 0/0x05 | 11 | fff8af72 | init | PLL off, P = 1, R = 1 |
| 0/0x06 | 32 | fff8af7b | init | J = 50 |
| 0/0x12 | 84 | fff8af85 | init | NADC on, 4 |
| 0/0x13 | 84 | fff8af8f | init | MADC on, 4 |
| 0/0x14 | 40 | fff8af99 | init | AOSR = 64 |
| 0/0x1B | CC | fff8afa3 | init | left-justified, 16 bit, BCLK and WCLK are outputs |
| 0/0x1D | 03 | fff8afac | init | BCLK divider input = ADC_MOD_CLK |
| 0/0x1E | 82 | fff8afb6 | init | BCLK divider on, N = 2 |
| 0/0x34 | 0C | fff8afbf | init | GPIO1 = general-purpose output, low |
| 0/0x51 | 40 | fff8afc9 | init | right ADC on, left off |
| 0/0x52 | 80 | fff8afd3 | init | left muted, right unmuted, fine gain 0 dB |
| 0/0x00 | 01 | fff8afdb | init | page 1 |
| 1/0x1A | table | fff8affa | init | DC offset into the right ADC (low nibble) |
| 1/0x36 | 3F | fff8b004 | init | left PGA: nothing connected |
| 1/0x37 | F3 | fff8b00e | init | right PGA: IN2R(P) single-ended, 0 dB; others off |
| 1/0x39 | 3F | fff8b018 | init | right PGA: other inputs off, PGA not bypassed |
| 0/0x00 | 00 | fff8b020 | init | page 0 |
| 0/0x05 | 91 | fff8b978 | first tune with either band transmitting (`g_rf_cal_flags` bit 4 clear) | PLL on |
| 0/0x54 | 6F | fff8b99e, fff8b9be | same, transmit VFO band 3 (430) | right digital volume −8.5 dB |
| 0/0x54 | 75 | fff8b9aa, fff8b9ca | same, any other transmit band | right digital volume −5.5 dB |
| 0/0x05 | 11 | fff8b9ec | first tune after both bands stop transmitting | PLL off |
| 0/0x34 | 0D | fff8b02c | PLL needs the alternate reference (`pll_tune_current_band` fff8a310; adjust mode; PC command 0x39) | GPIO1 high |
| 0/0x34 | 0C | fff8b036 | PLL back to the normal reference (fff8a302; adjust mode; PC command 0x39) | GPIO1 low |
| 0/0x00, 1/0x1A, 0/0x00 | 01, table, 00 | fff8b049, fff8b068, fff8b070 | reference adjust item, PC command 0xFC | rewrite the DC offset |

**Why the fit is specific.**

- Page 1 register `0x1A` is "Dither Control": a signed-magnitude DC offset in 15 mV steps, right channel in the low nibble. The ROM table `g_aic_reg1a_cal_tbl` (MAIN fff806ba) is `0F 0E 0D 0C 0B 0A 09 00 01 … 07 00`. Read as signed magnitude, indexes 0–14 are −105 mV to +105 mV in order, without the duplicate zero `08`. The adjust code clamps the index to 0–14 (`adj_item0_reference` MAIN fffa5964). **C**
- Every written bit pattern is legal: no reserved bit is set to a forbidden value, and no reserved register is written. The highest registers are `0x54` on page 0 and `0x39` on page 1. **C**
- The clock tree closes. MTU8 toggles its output every 12 counts (`periph_c1xxx_init` MAIN fff90e03, TGRB = 0x0B), so it makes 48 MHz / 24 = 2.000 MHz, and `rf_commit_tune_sched_rx` starts it (fff8b981) together with the ADC PLL. With 2 MHz as MCLK the ADC PLL runs at 100 MHz (the datasheet wants 80–110 MHz), the modulator at 6.25 MHz, the sample rate is 97.656 kHz and BCLK is 3.125 MHz = 32 × fs, exactly two 16-bit slots. The timer settings are **C**; that this output is the ADC's MCLK pin is **I**.
- The datasheet's own example script addresses the part as `w 30 …`.

**Candidates tested.**

| Candidate | Address 0x18 | Result |
|---|---|---|
| TLV320ADC3101 | yes | all writes fit |
| TLV320ADC3001 | yes (fixed) | page 0 registers 48–52 are reserved (no GPIO), so the `0x34` writes make no sense; everything else fits |
| TLV320AIC3120, AIC3111 | yes | page 0 registers `0x34` and `0x54` are reserved, and in the AIC3120 page 1 `0x1A` is too; ruled out |
| TLV320AIC3204 (register map of SLAA557) | yes | page 0 fits, but page 1 `0x1A` is reserved, and `0x36`/`0x37`/`0x39` = `3F F3 3F` would connect nearly every input at 40 kΩ instead of selecting one; ruled out |
| TLV320AIC3104 | yes | page 0 `0x34` is reserved and the low registers have another layout; ruled out |
| Wolfson/Cirrus, AKM, NXP, Rohm | not checked | their register documents were not obtained, so no write-by-write test was made. They would have to copy TI's page register and the points above |

### What is still unknown

- **The right PGA is never unmuted.** SLAS553B gives page 1 register `0x3C` a reset value of `0x80` = "right PGA is muted", and its example unmutes it; this firmware never writes `0x3C`. In the sibling AIC3204 the same bit, with the same reset value, means "gain set to 0 dB" (SLAA557), so the ADC3101 text may be imprecise. This is the only misfit. It does not point to another candidate.
- The computed sample rate, 97.656 kHz, is 1.7 % above the 96 kHz maximum in the datasheet.
- Which signal reaches IN2R(P), and that DOUT/BCLK/WCLK go to the PLL. Both need a board trace.

## Question 9: the PLL part number

**Verdict: resolved. Two TI LMX2571, C.**

### Evidence

**Frame.** `pll_write_reg` (MAIN fff8a6e2): latch low, then 24 bits MSB first, data on PA1, rising clock edge on P67: one constant 0 (= write), 7 address bits (`BTST` 6…0 of the register byte), 16 data bits (`BTST` 15…0 of the value). Then latch high. When `g_sys_flags.5 XOR g_rf_audio_flags.3` is 0 the latch is **PE1** (fff8a717, fff8aafa); when it is 1 the latch is **P01** (fff8ab30, fff8af13). **C** That is the LMX2571 frame. Below, "PLL 0" is the PE1 chip and "PLL 1" the P01 chip.

**Init words.** Reset `R0 = 2003` comes from `band_validate_and_init` (MAIN fff891c2). `pll_init_regs` (MAIN fff89c59) runs when the band task state is 5, and writes in the datasheet's order (R60, R58, R53 … R9; R35 is written later, with the tuning words).

| Reg | Value | LMX2571 meaning |
|---|---|---|
| R60, R58, R53 | A000, 8C00, 7806 | the three fixed words the datasheet tells the user to program ("Program A000h / 8C00h / 7806h to this field"); they differ from the reset values |
| R47, R46 | 0000, 001A | dithering off, VCO start = default |
| R42, R41, R40 | 0210, 0101, 011C | internal charge pump 1 up + 1 down, gain 1×; fixed fields as required |
| R39 | 11FB | fixed field 11F, lock detect on the MUXout pin |
| R34 | D101 | differential reference input with termination, crystal off, **FSK I2S mode**, frame sync active low |
| R33–R25, R16–R9 | 0 | FSK deviation registers |
| R24–R17 | 0010 1004 8584 0101 0028 0 0 0 | F2 bank; mostly reset values, output buffers off |

**Tuning words.** `pll_tune_current_band` (MAIN fff8a25b) writes R35, R8, R7, R6, R5, R4, R3, R2, R1, R0 in that order.

| Reg | Value | Meaning |
|---|---|---|
| R35 | 2337 or 1CB7 | MULT_WAIT = 1126 or 918 reference clocks = 20.0 µs at 56.3 or 45.9 MHz, the settling time the datasheet demands |
| R8 | 4 or 2, + 0400 in transmit | transmit-port output power; bit 10 = FSK enable. It is not a divider, so `pll_calc_out_div` is misnamed. The value 2 is used in receive from 550 MHz up |
| R7 | 0084 | RFoutTx on, RFoutRx off, loop filter R4 = 800 Ω |
| R6, R5 | ROM tables fff853fe … | output dividers, reference multiplier, pre- and post-divider |
| R4 | 3000 + N | third-order modulator, prescaler 2, integer N |
| R3, R1 high byte | 0 | denominator 0 = 2^24, which the datasheet requires for FSK |
| R2, R1 low byte | fraction | 24-bit numerator |
| R0 | 0203 | F1F2_INIT and FCAL_EN. The band tasks later write `0003` (`pll_cal_band_a`/`_b`), which clears F1F2_INIT as the datasheet asks |

**Arithmetic.** The datasheet gives fPD = fOSC / pre × mult / post and fVCO = 2 × fPD × (N + F/2^24). The firmware computes N + F/2^24 = 2 × LO / table, so the ROM "reference" value must be 4 × fPD / (CHDIV1 × CHDIV2). Decoding R6/R5 with the LMX2571 field layout and trying two reference oscillators reproduces the tables: **fOSC = 56.3 MHz for entries 0–12 and 45.9 MHz for entries 13–25**. All 91 valid entries of `g_pll_ref_tbl`, `g_pll_ref_spur20_tbl`, `g_pll_ref_spur10_tbl` and `g_pll_ref_spur08_tbl` agree within 11 Hz, and nearly all within 1 Hz (rounding in the tables). **C**

The range limits in `pll_classify_freq_range` (MAIN fff8a027) also follow: 134.375, 268.8 and 537.5 MHz times their dividers are 4300, 4300.8 and 4300 MHz, the lower VCO limit. For ranges 1–11 the VCO stays within 4300–5376 MHz, the datasheet range. Range 12 has no upper limit in code; it starts at 4300 MHz. **C**

Worked examples (words recomputed from the ROM tables, fOSC = 56.3 MHz):

| Case | PLL | LO, MHz | R6 / R5 / R4 / R2 / R1 | fPD, MHz | VCO, MHz | Divider | Error |
|---|---|---|---|---|---|---|---|
| RX 146.520 | 0 | 203.270 | 8A81 0101 302B 64C6 0053 | 56.3 | 4878.48 | 24 | +7 Hz |
| RX 446.000 | 0 | 389.250 | 8681 0101 3029 AE40 007B | 56.3 | 4671.00 | 12 | +14 Hz |
| TX 146.520 | 0 | 146.520 | 8C84 0102 3014 E489 00D1 | 112.6 | 4688.64 | 32 | < 1 Hz |
| TX 433.000 | 0 | 433.000 | 8581 0101 3026 67AC 0074 | 56.3 | 4330.00 | 10 | < 1 Hz |
| RX 146.520 | 1 | 202.370 | 8A81 0101 302B 4909 0022 | 56.3 | 4856.88 | 24 | +7 Hz |
| RX 446.000 | 1 | 390.150 | 8681 0101 3029 3C1E 0094 | 56.3 | 4681.80 | 12 | +14 Hz |
| RX 850.000 | 1 | 794.150 | 8281 0101 302A 2A63 0051 | 56.3 | 4764.90 | 6 | +28 Hz |

These rows show the plain spur set; a real tune first consults the spur tables, which may choose the 45.9 MHz set.

**What each PLL does.**

- **PLL 0 (latch PE1)** is the first local oscillator of one receiver, first IF **56.75 MHz**, and also makes the **transmit carrier directly at the output frequency** (no IF offset in transmit, fff8a401). `tx_start` copies the main-band bit into `g_rf_audio_flags` bit 3 (MAIN fff89a0f), and the PTT path selects the main band first (`txrx_ptt_event` MAIN fffa20b3), so the select expression is 0 in transmit. Only the PLL 0 spur lookup has transmit tables (fff89d46). **C**
- **PLL 1 (latch P01)** is the first local oscillator of the other receiver, first IF **55.85 MHz**. **C**
- Both inject above the signal below 400 MHz and below it from 400 MHz up. They serve every band; the split is by receiver, not by VHF/UHF. **C**
- The two IFs lie 450 kHz above and below 56.3 MHz, so a shared 56.3 MHz second LO with a 450 kHz second IF fits. **I**

**Two reference oscillators.** For spur avoidance the firmware moves a PLL from 56.3 to 45.9 MHz. For PLL 0 the switch is the ADC's GPIO1 (register `0x34` bit 0, `g_rf_cal_flags` bit 1); for PLL 1 it is P90 (fff8a2c4, fff8a2cd). Each switch is coupled to the +13 table index and the R35 value. **C** The trim values EE block 2 `0x2C` and `0x2D` go to serial-DAC channels 3 and 8 (`dac8_load_cal` MAIN fff90643). The adjust item chooses between them with the same bit (fffa5964), so channel 3 trims the 56.3 MHz oscillator and channel 8 the 45.9 MHz one. **C** for the coupling, **I** for "oscillator trim".

**FM modulation.** In transmit the firmware turns on the ADC clock and PLL (question 8) and FSK_EN in R8, with the PLL in FSK I2S mode. The ADC is the bit-clock and frame master, with 16-bit left-justified data. One step is 2 × fPD / 2^24 / divider = 0.42 Hz at 146 MHz and 0.67 Hz at 433 MHz (4.1 dB apart), and the ADC volume is set 3 dB lower on 430. The offset table at `0x1A` then trims the carrier centre, which explains why it belongs to the REFERENCE adjust item. **I** (consistent, but the wires are not visible in firmware).

**Candidates tested.**

| Candidate | Result |
|---|---|
| LMX2571 | frame, order, fixed words, fields and arithmetic all fit |
| LMX2572, LMX2594 | same 24-bit frame, other map: R34 holds the high bits of N, R60 is the lock-detect delay, R53 is fixed at 0; ruled out |
| LMX2582 | same 24-bit frame, but N is in R38 and the fraction in R40–R45, and its map has no R53, R58 or R60; ruled out |
| LMX2541 | 32-bit frame, address in the last 4 bits; ruled out |
| LMX2470 | 24-bit frame, but the control bits come last; ruled out |
| ADF4351 family | address in the last three bits C3–C1 ([datasheet index](https://www.analog.com/media/en/knowledge-bundles/adf4351.md)); ruled out by the frame. Other ADF4xxx parts were not read one by one |
| SKY72310 | 16-bit writes ([product data](https://www.digikey.cn/htmldatasheets/production/544645/0/0/1/sky72310-362lf.pdf), search extract only; the full datasheet could not be opened); ruled out by the frame |

### What is still unknown

- The grade suffix, and what the two oscillators are physically.
- The 450 kHz second IF and the source of the second LO.
- R41 sets the external charge pump "up" current to 2 while R42 sets "down" to 16; the datasheet wants them equal. The external VCO mode is off (R8 bit 5 = 0), so this has no effect.
- `g_pll_ref_spur08_tbl` (never selected) uses mult 5 / pre 4 in range 8 and fits the same formula.

## Proposed edits

**docs/open-questions.md**, question 8: replace the three bullets with:

> - **Resolved (`notes/open_OG.md`):** the chip is a TI TLV320ADC3101 stereo ADC, 7-bit address `0x18` (**C**, from the full register list). It digitises the transmit audio for the PLL's FSK I2S input (**I**), and its GPIO1 pin (register `0x34` bit 0) switches the reference oscillator of one PLL (**C**).
> - **Left over:** the firmware never clears the documented right-PGA mute (page 1 register `0x3C`). A board trace would confirm the audio input pin and the I2S wiring.

**docs/open-questions.md**, question 9: replace the three bullets with:

> - **Resolved (`notes/open_OG.md`):** both PLLs are TI LMX2571 (**C**: the fixed words `A000`/`8C00`/`7806` in R60/R58/R53, the field layout, and the divider arithmetic with 56.3 and 45.9 MHz references). The chip latched by PE1 is one receiver's first LO (IF 56.75 MHz) and the transmit carrier; the chip latched by P01 is the other receiver's first LO (IF 55.85 MHz).

**docs/writeup/03-main-subsystems.md**

| Old | New |
|---|---|
| `\| PLL part \| the register use (calibration in R0, fractional N in R1/R2, integer in R4, addresses up to R60) matches a **TI LMX2571** \| **I** \|` | `\| PLL part \| two **TI LMX2571**: fixed words in R60/R58/R53, all fields and the divider arithmetic fit, with 56.3 or 45.9 MHz references ([open_OG](../notes/open_OG.md)) \| **C** \|` |
| `\| IF chip \| `ifc_init_regs` (MAIN fff8af36) sets up an IF/baseband chip; register `0x1A` comes from an alignment byte \| **C** \|` | `\| TX audio ADC \| `ifc_init_regs` (MAIN fff8af36) sets up the TLV320ADC3101 (section 3.8); page 1 register `0x1A`, a DC offset, comes from an alignment byte \| **C** \|` |
| `\| an audio IC at `0x30` \| SDA P67, SCL P61 \| `aic_write_reg` MAIN fff9a8b3 \| **C** (bus), **I** (chip unidentified) \|` | `\| TI TLV320ADC3101 stereo ADC, address byte `0x30` (7-bit `0x18`) \| SDA P67, SCL P61 \| `aic_write_reg` MAIN fff9a8b3 \| **C** \|` |
| `#8 (the `0x30`` + line break + `audio IC), #9 (the PLL part), ` | delete |

**docs/notes/main_rA.md**: old `matches a` + line break + `TI LMX2571. **INFERRED**.` → new `matches a TI LMX2571, **CONFIRMED** in open_OG.md.` In the subsystem map, old `IF/baseband chip via fff9a8b3` → new `TX audio ADC (TLV320ADC3101) via fff9a8b3`.

**docs/notes/main_rC.md** line 14: old `Chip identity is INFERRED` → new `The chip is a TI TLV320ADC3101 (open_OG.md)`.

**Names tables** (`file | address | column | old | new`)

- `main_rA.tsv | fff8a0db | name | pll_calc_out_div | pll_calc_tx_pwr`
- `main_rA.tsv | fff8a0db | confidence | I | C`
- `main_rA.tsv | fff8a0db | comment | 0x39af0 (PLL R8 value) = 2 for freqs above ~500 MHz RX, else 4 | LMX2571 R8 OUTBUF_TX_PWR value in 0x39af0: 2 in RX from 550 MHz up, else 4 (an output power, not a divider)`
- `main_rA.tsv | 39af0 | comment | PLL R8 value (pll_calc_out_div) | LMX2571 R8: output power (pll_calc_tx_pwr); pll_tune_current_band adds FSK_EN 0x400 in TX`
- `main_rA.tsv | fff8a6e2 | comment | Bit-bangs a 24-bit word (7-bit reg after a 0 bit, then 16 data bits, MSB first) on PA1 data / P67 clock; latch P01 (one PLL) or PE1 (other) chosen by g_sys_flags.5 XOR 0x39796.3. Register layout matches TI LMX2571 (INFERRED) | Writes a TI LMX2571 register: 24 bits MSB first (0, 7-bit reg, 16 data) on PA1 data / P67 clock; g_sys_flags.5 XOR 0x39796.3 = 0 latches PE1 (PLL 0: IF 56.75 MHz and TX), = 1 latches P01 (PLL 1: IF 55.85 MHz)`
- `main_rA.tsv | fff89d46 | comment | …returns flag byte (bit0 IF chip reg34, bits1-3 VCO/table select) | …returns flag byte (bit0 = use the 45.9 MHz reference via ADC GPIO1, bits1-3 R5/R6 table select)`
- `main_rA.tsv | fff89e71 | comment | …result drives PORT9.0 | …result drives PORT9.0 (1 = 45.9 MHz reference for PLL 1)`
- `main_rA.tsv | fff8af36 | comment | Writes init sequence to the IF/baseband chip via fff9a8b3 (regs 0,1,4,5,6,0x12..0x52; reg 0x1A from ROM fff806ba[EE block2[0x2F]&0xF]); called from sys_init_and_run | Initialises the TLV320ADC3101 (TX audio ADC): page 0 clocks, interface, right ADC on; page 1 DC offset (reg 0x1A from fff806ba) and input IN2R; called from sys_init_and_run`
- `main_rA.tsv | fff8b027 | comment | fff9a8b3(0x34,0x0D) (spur-avoid setting, 0x397be.1 set) | ADC GPIO1 high: 45.9 MHz reference for PLL 0 (with 0x397be.1 set)`
- `main_rA.tsv | fff8b031 | comment | fff9a8b3(0x34,0x0C) | ADC GPIO1 low: 56.3 MHz reference for PLL 0`
- `main_rA.tsv | fff8b03b | comment | Re-writes IF chip reg 0x1A from ROM fff806ba[EE block2[0x2F]&0xF] (pccmd_fc_handler adjust path) | Rewrites the ADC DC offset (page 1 reg 0x1A) from fff806ba[EE block2[0x2F]&0xF] (adj_item0_reference, pccmd_fc_handler)`
- `main_rC.tsv | fff9a8b3 | comment | Writes reg/val to audio IC at I2C 0x30 … Chip identity I | Writes reg/val to the TLV320ADC3101 (address byte 0x30, 7-bit 0x18) on the P6 bus; reg 0 selects the page`
- `main_vMB.tsv | fff806ba | comment | Audio IC reg 0x1A value by … | TLV320ADC3101 page 1 reg 0x1A (right ADC DC offset, signed magnitude, 15 mV steps: -105..+105 mV) by g_ee_block2[0x2F]&0xF (ifc_init_regs, ifc_apply_reg1a_cal)`
- `main_vMC.tsv | fff85934 | comment | PLL reference divisor values per range 0-12 (and +13 when cal override / PORT9.0) … | 4*fPD/(CHDIV1*CHDIV2) in Hz per range: entries 0-12 for the 56.3 MHz reference, 13-25 for 45.9 MHz (pll_tune_current_band)`
- `main_rB.tsv | fff90e03 | comment | Init of an unidentified peripheral block 0xC1280/0xC1600-0xC1610 plus PORTD.PMR=0x10 (called once from sys_init_and_run) | Sets MTU8 to toggle MTIOC8B every 12 counts (2 MHz, probably the ADC MCLK on PD4) and PORTD.PMR=0x10; started in TX by rf_commit_tune_sched_rx`
- `main_types.spec | RFC_ADJ_OVERRIDE | comment | adjust/PC command overrides PLL/TX power (…) | PLL 0 runs on the 45.9 MHz reference (ADC GPIO1 high); set by spur lookup, adjust mode, PC command 0x39` (a better name would be `RFC_PLL0_REF_ALT`)
- `main_types.spec | RFC_RX_TUNE_SCHED | comment | RX retune scheduled (rf_commit_tune_sched_rx) | TX audio ADC clock and PLL are running (rf_commit_tune_sched_rx)` (a better name would be `RFC_TX_ADC_ON`)

The `ifc_*` prefix ("IF chip") is wrong for this part. Renaming the four functions to `aic_*` would match the driver; that is left to the owner of range A because decompiler text and notes cite the old names.

## New open items

- `pccmd_39_handler` (MAIN fffad088, "meaning not analysed") selects a PLL reference and, unless bit 1 of its flag byte is set, writes the matching trim DAC (channel 3 or 8): a reference-oscillator alignment command. **I**
- EE block 2 byte `0x2F` is a modulator DC-offset index and `0x2C`/`0x2D` are the two reference trims. The settings map should say so. **I**
