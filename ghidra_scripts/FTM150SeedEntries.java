// Sets up the FTM-150 MAIN CPU image for analysis. Import FIRST with the big-endian RX language:
//   file     FTM-150_MAIN_EXP_V0103.SFL.FFF80000.ghidra.bin  (tools/sfl_decode.py output: code words in
//            fetch order, data and vector tables exactly as in flash)
//   language rx62t:BE:32:default, Raw Binary, base FFF80000, do not auto-analyse yet.
// The script then
//  * adds RAM and PERIPH blocks so references to globals and I/O registers become XREFs;
//  * reads INTB/EXTB from the reset code and splits the image into reset / const_BE / intvect / code / extvect;
//  * seeds the reset entry, both vector tables and the code-pointer tables inside const_BE.
// It refuses to run on a little-endian language or on an image whose vector tables are word-swapped
// (e.g. the old make_hybrid.py output), because both would silently seed garbage.
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.PointerDataType;
import ghidra.program.model.lang.Register;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.scalar.Scalar;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

public class FTM150SeedEntries extends GhidraScript {

    // Fixed by the image layout: a 0x100-byte reset stub, then the big-endian constant section.
    // (tools/sfl_decode.py's blocks.json shows the same boundary.)
    private static final long RESET_STUB_LEN = 0x100;
    private static final int INTB_ENTRIES = 256;
    private static final int EXTB_ENTRIES = 31;      // followed by [reset pointer][image checksum]

    private void seed(Address a, String name) throws Exception {
        if (getInstructionAt(a) == null) disassemble(a);
        if (getFunctionAt(a) == null) createFunction(a, name);
    }

    private MemoryBlock splitAt(long at, String name, boolean exec, String comment) throws Exception {
        Memory mem = currentProgram.getMemory();
        Address a = toAddr(at);
        MemoryBlock b = mem.getBlock(a);
        if (!b.getStart().equals(a)) {
            mem.split(b, a);
            b = mem.getBlock(a);
        }
        b.setName(name);
        b.setExecute(exec);
        b.setComment(comment);
        return b;
    }

    private void addUninitialized(String name, long start, long len, boolean vol, String comment) throws Exception {
        Memory mem = currentProgram.getMemory();
        Address s = toAddr(start), e = toAddr(start + len - 1);
        if (mem.intersects(s, e)) return;
        MemoryBlock b = mem.createUninitializedBlock(name, s, len, false);
        b.setRead(true); b.setWrite(true); b.setExecute(false); b.setVolatile(vol);
        b.setComment(comment);
    }

    private long dword(Address a) throws Exception {
        return getInt(a) & 0xFFFFFFFFL;               // big-endian under rx62t:BE
    }

    private boolean isCodePtr(long v) {
        MemoryBlock b = currentProgram.getMemory().getBlock(toAddr(v));
        return b != null && b.isExecute() && b.isInitialized();
    }

    private boolean isFill(long v) throws Exception {
        return v == 0xFFFFFFFFL || (isCodePtr(v) && dword(toAddr(v)) == 0xFFFFFFFFL);
    }

    private static int regIndex(Register r) {
        return r.getOffset() < 0x40 ? (int) (r.getOffset() / 4) : -1;     // SP,R1..R15
    }

    /** INTB and EXTB from the reset code: MOV.L #imm,Rn / MVTC Rn,INTB|EXTB / MVTC #imm,INTB|EXTB. */
    private long[] vectorBases(Address reset) {
        long[] regs = new long[16];
        long intb = 0, extb = 0;
        Instruction insn = getInstructionAt(reset);
        for (int n = 0; insn != null && n < 64; n++, insn = insn.getNext()) {
            String m = insn.getMnemonicString();
            if (m.startsWith("BSR") || m.equals("RTS")) break;
            if (insn.getNumOperands() < 2) continue;
            Object[] src = insn.getOpObjects(0), dst = insn.getOpObjects(1);
            if (src.length != 1 || dst.length != 1 || !(dst[0] instanceof Register)) continue;
            Long value = null;
            if (src[0] instanceof Scalar) value = ((Scalar) src[0]).getUnsignedValue();
            else if (src[0] instanceof Register && regIndex((Register) src[0]) >= 0) value = regs[regIndex((Register) src[0])];
            if (value == null) continue;
            Register rd = (Register) dst[0];
            if (m.startsWith("MOV") && regIndex(rd) >= 0) regs[regIndex(rd)] = value;
            else if (m.equals("MVTC") && rd.getName().equals("INTB")) intb = value;
            else if (m.equals("MVTC") && rd.getName().equals("EXTB")) extb = value;
        }
        return new long[] { intb, extb };
    }

    /** Count how many non-empty slots of a table read as code pointers (before creating anything). */
    private int[] tableVotes(long start, int entries) throws Exception {
        int nonEmpty = 0, code = 0;
        for (int i = 0; i < entries; i++) {
            long t = dword(toAddr(start + 4L * i));
            if (t == 0 || t == 0xFFFFFFFFL) continue;
            nonEmpty++;
            if (isCodePtr(t)) code++;
        }
        return new int[] { nonEmpty, code };
    }

    /** Pointer table at start; returns the number of slots that seeded code. */
    private int pointerTable(long start, int entries, String fmt) throws Exception {
        int code = 0;
        for (int i = 0; i < entries; i++) {
            Address slot = toAddr(start + 4L * i);
            long target = dword(slot);
            clearListing(slot, slot.add(3));
            createData(slot, PointerDataType.dataType);
            createLabel(slot, String.format(fmt, i), true);
            if (target != 0 && isCodePtr(target) && !isFill(target)) {
                seed(toAddr(target), null);
                code++;
            }
        }
        return code;
    }

    // Code-pointer tables inside const_BE: runs of >= 4 aligned dwords (one non-pointer gap allowed)
    // pointing into executable memory, with at least 2 distinct targets and no target in FF fill.
    // (Excludes e.g. the linker's section table, whose entries repeat the end-of-code address.)
    private void codePointerTables(long constStart, long constEnd) throws Exception {
        List<Address> run = new ArrayList<>();
        int tables = 0, ptrs = 0;
        for (long a = constStart; a <= constEnd; a += 4) {
            Address ad = toAddr(a);
            boolean hit = a < constEnd && isCodePtr(dword(ad)) && !isFill(dword(ad));
            if (hit) { run.add(ad); continue; }
            if (!run.isEmpty() && a - run.get(run.size() - 1).getOffset() <= 4 && a < constEnd) continue;
            Set<Long> targets = new HashSet<>();
            for (Address p : run) targets.add(dword(p));
            if (run.size() >= 4 && targets.size() >= 2) {
                tables++;
                createLabel(run.get(0), String.format("ptr_table_%08X", run.get(0).getOffset()), true);
                for (Address p : run) {
                    clearListing(p, p.add(3));
                    createData(p, PointerDataType.dataType);
                    seed(toAddr(dword(p)), null);
                    ptrs++;
                }
            }
            run.clear();
        }
        println("const_BE: " + tables + " code-pointer tables, " + ptrs + " pointers");
    }

    private void fail(String msg) {
        println("FTM150SeedEntries: ERROR: " + msg);
        if (!isRunningHeadless()) popup(msg);
    }

    @Override
    public void run() throws Exception {
        if (!currentProgram.getLanguage().isBigEndian()) {
            fail("MAIN runs in big-endian mode: re-import " +
                 "FTM-150_MAIN_EXP_V0103.SFL.FFF80000.ghidra.bin with language rx62t:BE:32:default.");
            return;
        }
        MemoryBlock image = currentProgram.getMemory().getBlock(currentProgram.getMinAddress());
        if (image == null || !image.isInitialized()) {
            fail("No initialized image block at " + currentProgram.getMinAddress() + "; import with base FFF80000.");
            return;
        }
        long resetOff = image.getStart().getOffset();
        Address reset = toAddr(resetOff);

        addUninitialized("RAM",    0x00000000L, 0x80000L, false, "On-chip RAM (stacks at 0x1410/0x4410, globals ~0x30000-0x3A000)");
        addUninitialized("PERIPH", 0x00080000L, 0x80000L, true,  "Peripheral I/O registers (volatile)");

        addEntryPoint(reset);
        createLabel(reset, "reset_entry", true);
        seed(reset, "reset_entry");
        long[] vb = vectorBases(reset);
        long intb = vb[0], extb = vb[1];
        if (intb == 0 || extb == 0) {
            fail(String.format("Could not find INTB/EXTB in the reset code (INTB=%X EXTB=%X).", intb, extb));
            return;
        }
        long constStart = resetOff + RESET_STUB_LEN;
        long codeStart = intb + 4L * INTB_ENTRIES;
        long tail = extb + 4L * EXTB_ENTRIES;
        println(String.format("reset %08X, const_BE %08X, INTB %08X, code %08X, EXTB %08X",
                              resetOff, constStart, intb, codeStart, extb));

        image.setName("reset");
        splitAt(constStart, "const_BE", false, "Constant data (big-endian; read natively by rx62t:BE)");
        splitAt(intb, "intvect", false, "Relocatable interrupt vector table (INTB), 256 entries");
        splitAt(codeStart, "code", true, "Program code");
        splitAt(extb, "extvect", false, "Exception vector table (EXTB) + reset pointer + checksum");
        clearListing(toAddr(constStart), toAddr(intb - 1));   // drop any false disassembly

        int[] votes = tableVotes(intb, INTB_ENTRIES);
        if (votes[0] == 0 || votes[1] * 2 < votes[0]) {
            fail(String.format("Only %d of %d non-empty INTB slots point into code: the vector tables look " +
                 "word-swapped. Use tools/sfl_decode.py's .ghidra.bin, not a hybrid/word-swapped image.",
                 votes[1], votes[0]));
            return;
        }
        println("int_vect: " + pointerTable(intb, INTB_ENTRIES, "int_vect_%03d") + " handlers");
        println("exc_vect: " + pointerTable(extb, EXTB_ENTRIES, "exc_vect_%02d") + " handlers");
        codePointerTables(constStart, intb);

        Address t = toAddr(tail);
        clearListing(t, t.add(7));
        createData(t, PointerDataType.dataType);
        createLabel(t, "image_reset_ptr", true);
        createDWord(t.add(4));
        createLabel(t.add(4), "image_checksum", true);

        println("Done. Run Analysis > Auto Analyze (tick Decompiler Parameter ID) if it doesn't start.");
    }
}
