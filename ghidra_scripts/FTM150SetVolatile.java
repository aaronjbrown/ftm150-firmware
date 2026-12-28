// Marks variables that an interrupt changes as volatile, so the decompiler does not treat a wait on one as an
// endless loop and drop the code after it. Args: hex addresses (firmware.lock, `volatile`).
// Run after FTM150ApplyNames: retyping a data item clears the setting.
// @category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.MutabilitySettingsDefinition;
import ghidra.program.model.listing.Data;

public class FTM150SetVolatile extends GhidraScript {
    @Override
    public void run() throws Exception {
        int set = 0, problems = 0;
        for (String arg : getScriptArgs()) {
            Address a = toAddr(arg);
            Data d = getDataAt(a);
            if (d == null || !d.isDefined()) {
                println("PROBLEM: no data item starts at " + arg);
                problems++;
                continue;
            }
            MutabilitySettingsDefinition.DEF.setChoice(d, MutabilitySettingsDefinition.VOLATILE);
            if (!d.isVolatile()) {
                println("PROBLEM: setting did not take at " + arg);
                problems++;
                continue;
            }
            set++;
        }
        println("FTM150SetVolatile: " + set + " set, " + problems + " problems");
    }
}
