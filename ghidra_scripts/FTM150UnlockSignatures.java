// Undoes the "locked (void)" signatures that FTM150FixSignatures leaves behind
// when it runs before "Decompiler Parameter ID" has committed parameters.
//
// For every function whose signature source is ANALYSIS and that has no stored
// parameters, the signature source is set back to DEFAULT. The decompiler then
// infers parameters/returns again. Functions with USER_DEFINED or IMPORTED
// signatures, or with parameters already stored, are left alone.
//
// Afterwards: Analysis > One Shot > Decompiler Parameter ID to store the
// inferred parameters (then FTM150FixSignatures can be re-run safely).
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;

public class FTM150UnlockSignatures extends GhidraScript {
    @Override
    public void run() throws Exception {
        int unlocked = 0, skipped = 0;
        for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
            monitor.checkCancelled();
            if (f.isThunk() || f.isExternal()) continue;
            if (f.getSignatureSource() == SourceType.ANALYSIS && f.getParameterCount() == 0) {
                f.setSignatureSource(SourceType.DEFAULT);
                unlocked++;
            } else {
                skipped++;
            }
        }
        println("Unlocked " + unlocked + " signatures (set source to DEFAULT); left " + skipped + " unchanged.");
    }
}
