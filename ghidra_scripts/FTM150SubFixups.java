// One-off SUB fix-ups from the open-items round (2026-11-15):
//  1. FUN_ffe3fd38 starts mid-instruction: remove it, clear its code, re-disassemble and create the function at ffe3fd3a.
//  2. Add an uninitialised volatile RW block LCD_CS6 at 0x02000000, length 2 (LCD controller on the CS6 bus).
// Safe to re-run. Use -readOnly for a dry run.
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.*;
public class FTM150SubFixups extends GhidraScript {
    @Override public void run() throws Exception {
        Address bad = toAddr(0xffe3fd38L), good = toAddr(0xffe3fd3aL);
        Function f = getFunctionAt(bad);
        if (f != null) {
            Address end = f.getBody().getMaxAddress();
            removeFunction(f);
            clearListing(bad, end);
            println("removed " + f.getName() + " " + bad + "-" + end);
        }
        if (getFunctionAt(good) == null) {
            disassemble(good);
            Function g = createFunction(good, null);
            println("created " + (g == null ? "NOTHING" : g.getName() + " " + g.getBody().getMinAddress() + "-" + g.getBody().getMaxAddress()));
        } else println("function already at " + good);
        Memory mem = currentProgram.getMemory();
        Address lcd = toAddr(0x02000000L);
        if (mem.getBlock(lcd) == null) {
            MemoryBlock b = mem.createUninitializedBlock("LCD_CS6", lcd, 2, false);
            b.setRead(true); b.setWrite(true); b.setExecute(false); b.setVolatile(true);
            b.setComment("LCD controller on the CS6 external bus (16-bit, BSC_CS6CR=1); byte writes at 0x02000000, A0 = P65");
            println("created block LCD_CS6 at " + lcd);
        } else println("block already at " + lcd);
    }
}
