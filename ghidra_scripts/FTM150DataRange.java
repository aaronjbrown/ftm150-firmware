// Read-only: lists defined data (address, label, label source, type, length) in [start, end].
// usage: -postScript FTM150DataRange.java <start> <end> [<start> <end> ...]
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
public class FTM150DataRange extends GhidraScript {
    @Override public void run() throws Exception {
        String[] a = getScriptArgs();
        for (int i = 0; i + 1 < a.length; i += 2) {
            println("RANGE " + a[i] + "-" + a[i + 1]);
            var set = new ghidra.program.model.address.AddressSet(toAddr(a[i]), toAddr(a[i + 1]));
            for (Data d : currentProgram.getListing().getDefinedData(set, true)) {
                Symbol s = currentProgram.getSymbolTable().getPrimarySymbol(d.getAddress());
                Object v = d.getValue();
                println("  " + d.getAddress() + "\t" + (s == null ? "-" : s.getName() + "/" + s.getSource()) + "\t"
                        + d.getDataType().getDisplayName() + "\t" + d.getLength() + "\t" + (v == null ? "" : v));
            }
        }
    }
}
