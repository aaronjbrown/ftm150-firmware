// Disassembles at each address argument and creates a function there; prints the instruction count, the body
// range and any references to the entry. Use with -readOnly for a dry run.
// usage: -postScript FTM150MakeFunction.java <addr> [...]
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
public class FTM150MakeFunction extends GhidraScript {
    @Override public void run() throws Exception {
        for (String s : getScriptArgs()) {
            Address a = toAddr(s);
            Data d = getDataContaining(a);
            if (d != null) println(s + ": data here first: " + d.getAddress() + " " + d.getDataType().getDisplayName());
            boolean ok = disassemble(a);
            Function f = getFunctionAt(a);
            if (f == null) f = createFunction(a, null);
            int n = 0;
            if (f != null) for (Instruction i : currentProgram.getListing().getInstructions(f.getBody(), true)) n++;
            StringBuilder refs = new StringBuilder();
            for (Reference r : getReferencesTo(a)) refs.append(" ").append(r.getFromAddress()).append("/").append(r.getReferenceType());
            println(s + ": disassembled=" + ok + " function=" + (f == null ? "none" : f.getName() + " " + f.getBody().getMinAddress() + "-" + f.getBody().getMaxAddress()) + " instructions=" + n + " refs:" + refs);
        }
    }
}
