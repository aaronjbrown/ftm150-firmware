// Removes the plate comment at each listed address, and nothing else. Prints each comment before it removes it.
// Use with -readOnly for a dry run (the removal is then not saved).
// usage (headless): -postScript FTM150DeletePlates.java <addr> [...]
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.*;

public class FTM150DeletePlates extends GhidraScript {
    @Override
    public void run() throws Exception {
        Listing L = currentProgram.getListing();
        int n = 0, none = 0;
        for (String s : getScriptArgs()) {
            Address a = toAddr(s);
            if (a == null) { println("BAD ADDRESS " + s); continue; }
            String c = L.getComment(CommentType.PLATE, a);
            if (c == null) { println("NO PLATE at " + a); none++; continue; }
            println("DELETE plate at " + a + ": " + c.replace("\n", "\\n"));
            L.setComment(a, CommentType.PLATE, null);
            n++;
        }
        println(String.format("FTM150DeletePlates: %d removed, %d without a plate", n, none));
    }
}
