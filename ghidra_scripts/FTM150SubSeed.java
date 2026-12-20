// Sets up the FTM-150 SUB CPU image (Renesas RX, little-endian, loaded at 0xFFE00000) before the first Auto Analyze:
// names the image block sub_rom, labels the reset entry (and makes it an entry point), and types ExtBase+7Ch, the
// word after the exception table, as a pointer labelled image_reset_ptr (it holds the reset entry, as on MAIN).
// Import with the RX Raw Binary loader (the rx-proc-ghidra 0.5.0 release, language RX:LE:32:RXv2), which adds RAM and
// PERIPH; Auto Analyze then runs RX Platform Setup, which lays the INTB/EXTB vector tables with their int_vect_NNN /
// exc_vect_NN labels and handler functions. Labels are created with source ANALYSIS, as the analyzer's are.
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.PointerDataType;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.symbol.Symbol;

public class FTM150SubSeed extends GhidraScript {

    private static final long RESET = 0xFFE00000L;
    private static final long EXTB_RESET_SLOT = 0x7C;

    private void label(Address a, String name) throws Exception {
        Symbol s = currentProgram.getSymbolTable().createLabel(a, name, SourceType.ANALYSIS);
        s.setPrimary();
    }

    private boolean inImage(Address a) {
        MemoryBlock b = currentProgram.getMemory().getBlock(a);
        return b != null && b.isInitialized();
    }

    @Override
    public void run() throws Exception {
        MemoryBlock img = currentProgram.getMemory().getBlock(toAddr(RESET));
        if (img == null || !img.getStart().equals(toAddr(RESET))) {
            popup("Expected the image at FFE00000"); return;
        }
        img.setName("sub_rom");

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
        if (getInstructionAt(reset) == null) disassemble(reset);
        addEntryPoint(reset);
        label(reset, "reset_entry");
        println(String.format("INTB %08X, EXTB %08X", intb, extb));
        if (extb != 0) {
            Address a = toAddr(extb + EXTB_RESET_SLOT);
            if (inImage(a) && inImage(a.add(3))) {
                clearListing(a, a.add(3));
                createData(a, PointerDataType.dataType);
                label(a, "image_reset_ptr");
            }
        }
    }
}
