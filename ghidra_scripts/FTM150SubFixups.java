// One-off SUB fix-ups from the open-items round (2026-11-15):
//  1. FUN_ffe3fd38 starts mid-instruction: remove it, clear its code, re-disassemble and create the function at ffe3fd3a.
//  2. Add an uninitialised volatile RW block LCD_CS6 at 0x02000000, length 2 (LCD controller on the CS6 bus).
//  3. bt_send_at (ffe6fd5e) takes every argument on the stack: convention cdecl (its prototype is in the names table,
//     and FTM150ApplyNames keeps the convention). sprintf (ffe8d23d) takes buf in R1 and fmt on the stack, which no
//     convention describes: custom storage. Evidence: docs/notes/open_OD.md section 2.
//  4. The constant area ffe00040-ffe3f9d3: remove the code and functions that analysis made of tables there.
// Safe to re-run. Use -readOnly for a dry run.
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.data.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.*;
import ghidra.program.model.symbol.SourceType;
import java.util.*;
public class FTM150SubFixups extends GhidraScript {
    @Override public void run() throws Exception {
        clearConstArea();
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
        function(0xffe6fd5eL).setCallingConvention("cdecl");
        Function sp = function(0xffe8d23dL);
        DataType charPtr = new PointerDataType(CharDataType.dataType);
        Parameter buf = new ParameterImpl("buf", charPtr, currentProgram.getRegister("R1"), currentProgram);
        Parameter fmt = new ParameterImpl("fmt", charPtr, 4, currentProgram);
        Parameter ret = new ReturnParameterImpl(IntegerDataType.dataType, currentProgram.getRegister("R1"), currentProgram);
        sp.updateFunction(null, ret, Function.FunctionUpdateType.CUSTOM_STORAGE, true, SourceType.IMPORTED, buf, fmt);
        sp.setVarArgs(true);
        println("stack arguments set: ffe6fd5e cdecl, " + sp.getPrototypeString(true, true));
    }

    /**
     * ffe00040-ffe3f9d3 holds only constants, but the image is one executable block, so analysis makes code of the
     * tables that functions pass by address (a boot sector template, format parameters). Clear every instruction and
     * function there, and the pointers analysis lays over three tables of numbers that look like addresses.
     */
    private void clearConstArea() throws Exception {
        AddressSet area = new AddressSet(toAddr(0xFFE00040L), toAddr(0xFFE3F9D3L));
        List<Function> wrong = new ArrayList<>();
        for (Function f : currentProgram.getFunctionManager().getFunctions(area, true)) wrong.add(f);
        for (Function f : wrong) removeFunction(f);
        AddressSet code = new AddressSet();
        for (Instruction i : currentProgram.getListing().getInstructions(area, true))
            code.add(i.getMinAddress(), i.getMaxAddress());
        for (AddressRange r : code.getAddressRanges()) clearListing(r.getMinAddress(), r.getMaxAddress());
        // {address, length}: digit weights, SD format parameters, bit masks
        long[][] numbers = {{0xFFE2F2FAL, 20}, {0xFFE37110L, 484}, {0xFFE3915CL, 128}};
        for (long[] n : numbers) clearListing(toAddr(n[0]), toAddr(n[0] + n[1] - 1));
        println("constant area: removed " + wrong.size() + " functions and " + code.getNumAddresses() + " bytes of code");
    }

    private Function function(long entry) throws Exception {
        Function f = getFunctionAt(toAddr(entry));
        return f != null ? f : createFunction(toAddr(entry), null);
    }
}
