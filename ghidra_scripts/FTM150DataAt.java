// Read-only: prints the data item containing each address argument.
// usage (headless, with -readOnly): -postScript FTM150DataAt.java <addr> [...]
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
public class FTM150DataAt extends GhidraScript {
    @Override public void run() throws Exception {
        for (String s : getScriptArgs()) {
            Data d = currentProgram.getListing().getDataContaining(toAddr(s));
            println(s + " -> " + (d == null ? "none" : d.getAddress() + " " + d.getDataType().getDisplayName() + " len " + d.getLength() + " " + d.getLabel()));
        }
    }
}
