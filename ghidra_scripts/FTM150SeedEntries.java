// Sets up the FTM-150 MAIN CPU image for analysis. Import FIRST with the big-endian RX language:
//   file     FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin  (yaesu-sfl output: the raw flash)
//   format   RX Raw Binary (the rx-proc-ghidra 0.5.0 release; it loads the image as stored), base FFF80000,
//            "Add RX RAM and peripheral I/O blocks" on (the default)
//   language RX:BE:32:RXv3 (fetches each instruction word byte-reversed, as the CPU does), do not auto-analyse yet.
// Run this script before the first Auto Analyze. It
//  * reads INTB/EXTB from the reset code and splits the image into reset / const_BE / intvect / code / extvect,
//    so data sits in non-executable blocks and code in executable ones;
//  * labels the reset entry (and makes it an entry point), image_reset_ptr and image_checksum after EXTB;
//  * comments the loader's RAM and PERIPH blocks.
// Auto Analyze then runs the extension's RX Platform Setup analyzer, which lays the vector tables (with their
// int_vect_NNN / exc_vect_NN labels), the pointer runs and the functions at code-pointer targets. If analysis
// already ran, run this script and then Analysis > One Shot > RX Platform Setup.
// It refuses to run on a little-endian language or on an image whose vector tables are word-swapped
// (e.g. the old make_hybrid.py output), because both would silently seed garbage.
// Labels are created with source ANALYSIS, as the analyzer's are, so tools/state.py harvest never takes them for
// GUI work.
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.PointerDataType;
import ghidra.program.model.lang.Register;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.scalar.Scalar;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.symbol.Symbol;

public class FTM150SeedEntries extends GhidraScript {

    // Fixed by the image layout: a 0x100-byte reset stub, then the big-endian constant section.
    // (tools/sfl_decode.py's blocks.json shows the same boundary.)
    private static final long IMAGE_BASE = 0xFFF80000L;   // the loader's RAM block at 0 is the minimum address
    private static final long RESET_STUB_LEN = 0x100;
    private static final int INTB_ENTRIES = 256;
    private static final int EXTB_ENTRIES = 31;      // followed by [reset pointer][image checksum]

    private void label(Address a, String name) throws Exception {
        Symbol s = currentProgram.getSymbolTable().createLabel(a, name, SourceType.ANALYSIS);
        s.setPrimary();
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

    private long dword(Address a) throws Exception {
        return getInt(a) & 0xFFFFFFFFL;               // big-endian under RX:BE
    }

    private boolean isCodePtr(long v) {
        MemoryBlock b = currentProgram.getMemory().getBlock(toAddr(v));
        return b != null && b.isExecute() && b.isInitialized();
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

    private void fail(String msg) {
        println("FTM150SeedEntries: ERROR: " + msg);
        if (!isRunningHeadless()) popup(msg);
    }

    @Override
    public void run() throws Exception {
        if (!currentProgram.getLanguage().isBigEndian()) {
            fail("MAIN runs in big-endian mode: re-import " +
                 "FTM-150_MAIN_EXP_V0103.SFL.FFF80000.flash.bin with language RX:BE:32:RXv3.");
            return;
        }
        Memory mem = currentProgram.getMemory();
        MemoryBlock image = mem.getBlock(toAddr(IMAGE_BASE));
        if (image == null || !image.isInitialized() || !image.getStart().equals(toAddr(IMAGE_BASE))) {
            fail("No initialized image block starting at FFF80000; import with base FFF80000.");
            return;
        }
        MemoryBlock ram = mem.getBlock("RAM"), periph = mem.getBlock("PERIPH");
        if (ram == null || periph == null) {
            fail("No RAM/PERIPH block: import with the RX Raw Binary loader with 'Add RX RAM and peripheral I/O " +
                 "blocks' on (the default).");
            return;
        }
        ram.setComment("On-chip RAM (stacks at 0x1410/0x4410, globals ~0x30000-0x3A000)");
        periph.setComment("Peripheral I/O registers (volatile)");

        long resetOff = image.getStart().getOffset();
        Address reset = toAddr(resetOff);
        addEntryPoint(reset);
        label(reset, "reset_entry");
        if (getInstructionAt(reset) == null) disassemble(reset);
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
        splitAt(constStart, "const_BE", false, "Constant data (big-endian; read natively by RX:BE)");
        splitAt(intb, "intvect", false, "Relocatable interrupt vector table (INTB), 256 entries");
        splitAt(codeStart, "code", true, "Program code");
        splitAt(extb, "extvect", false, "Exception vector table (EXTB) + reset pointer + checksum");
        clearListing(toAddr(constStart), toAddr(intb - 1));   // drop any false disassembly

        int[] votes = tableVotes(intb, INTB_ENTRIES);
        if (votes[0] == 0 || votes[1] * 2 < votes[0]) {
            fail(String.format("Only %d of %d non-empty INTB slots point into code: the vector tables look " +
                 "word-swapped. Import the decoder's flash.bin with the RX Raw Binary loader.",
                 votes[1], votes[0]));
            return;
        }

        Address t = toAddr(tail);
        clearListing(t, t.add(7));
        createData(t, PointerDataType.dataType);
        label(t, "image_reset_ptr");
        createDWord(t.add(4));
        label(t.add(4), "image_checksum");

        println("Done. Run Auto Analyze now; the RX Platform Setup analyzer lays the vector tables and pointer runs.");
    }
}
