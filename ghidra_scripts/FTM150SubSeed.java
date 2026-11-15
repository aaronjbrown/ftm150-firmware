// Sets up the FTM-150 SUB CPU image (Renesas RX, little-endian, loaded at 0xFFE00000):
// RAM/PERIPH blocks, reset entry, INTB/EXTB vector tables read from the reset code.
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.PointerDataType;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;

public class FTM150SubSeed extends GhidraScript {

    private static final long RESET = 0xFFE00000L;

    private void seed(Address a, String name) throws Exception {
        if (getInstructionAt(a) == null) disassemble(a);
        if (getFunctionAt(a) == null) createFunction(a, name);
    }

    private void addUninitialized(String name, long start, long len, boolean vol) throws Exception {
        Memory mem = currentProgram.getMemory();
        Address s = toAddr(start), e = toAddr(start + len - 1);
        if (mem.intersects(s, e)) return;
        MemoryBlock b = mem.createUninitializedBlock(name, s, len, false);
        b.setRead(true); b.setWrite(true); b.setExecute(false); b.setVolatile(vol);
    }

    private boolean inImage(long v) {
        MemoryBlock b = currentProgram.getMemory().getBlock(toAddr(v));
        return b != null && b.isInitialized();
    }

    private void table(long start, int entries, String prefix) throws Exception {
        int seeded = 0;
        for (int i = 0; i < entries; i++) {
            Address slot = toAddr(start + 4L * i);
            if (!inImage(slot.getOffset())) break;
            long t = getInt(slot) & 0xFFFFFFFFL;
            clearListing(slot, slot.add(3));
            createData(slot, PointerDataType.dataType);
            createLabel(slot, String.format("%s_%03d", prefix, i), true);
            if (t != 0 && t != 0xFFFFFFFFL && inImage(t)) { seed(toAddr(t), null); seeded++; }
        }
        println(prefix + " @ " + Long.toHexString(start) + ": " + seeded + " handlers");
    }

    @Override
    public void run() throws Exception {
        MemoryBlock img = currentProgram.getMemory().getBlock(toAddr(RESET));
        if (img == null || !img.getStart().equals(toAddr(RESET))) {
            popup("Expected the image at FFE00000"); return;
        }
        img.setName("sub_rom");
        addUninitialized("RAM", 0x0L, 0x80000L, false);
        addUninitialized("PERIPH", 0x80000L, 0x80000L, true);

        // follow MOV.L #imm,Rn / MVTC Rn,INTB|EXTB / MVTC #imm,INTB|EXTB in the reset code
        long[] regs = new long[16]; long intb = 0, extb = 0;
        byte[] c = getBytes(toAddr(RESET), 0x60);
        for (int i = 0; i < c.length - 7; ) {
            int b0 = c[i] & 0xFF, b1 = c[i + 1] & 0xFF, b2 = c[i + 2] & 0xFF;
            if (b0 == 0xFB && (b1 & 0xF) == 2) {
                regs[b1 >> 4] = (c[i+2] & 0xFFL) | (c[i+3] & 0xFFL) << 8 | (c[i+4] & 0xFFL) << 16 | (c[i+5] & 0xFFL) << 24;
                i += 6;
            } else if (b0 == 0xFD && b1 == 0x68 && ((b2 & 0xF) == 0xC || (b2 & 0xF) == 0xD)) {
                if ((b2 & 0xF) == 0xC) intb = regs[b2 >> 4]; else extb = regs[b2 >> 4];
                i += 3;
            } else i++;
        }
        Address reset = toAddr(RESET);
        addEntryPoint(reset);
        createLabel(reset, "reset_entry", true);
        seed(reset, "reset_entry");
        if (intb != 0) table(intb, 256, "int_vect");
        if (extb != 0) table(extb, 32, "exc_vect");
    }
}
