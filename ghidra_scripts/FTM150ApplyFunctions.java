// Makes the program's functions match annotations/<prog>/functions.tsv (header: entry name size body; body is
// "start-end[,start-end...]" in hex, as tools/state.py writes it):
//   * creates each listed entry that has no function: disassembles there (and at each body range start that is
//     not code yet), then creates the function with the listed body, as FTM150MakeFunction does;
//   * re-bounds a function whose body differs from the listed ranges (Function.setBody);
//   * removes functions whose entries are not listed ONLY when the header line contains "#prune".
// It never renames anything: naming is FTM150ApplyNames' job. Prints created/rebounded/unchanged/missing-code counts.
// Safe to re-run; a second run reports 0 created and 0 rebounded. Use -readOnly for a dry run.
// usage (headless): -postScript FTM150ApplyFunctions.java <functions.tsv>
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.SourceType;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public class FTM150ApplyFunctions extends GhidraScript {
    private int nCreated, nRebounded, nUnchanged, nMissingCode, nRemoved, nFailed;
    private final List<String> problems = new ArrayList<>();

    private AddressSet parseBody(String body) {
        AddressSet s = new AddressSet();
        for (String part : body.split(",")) {
            if (part.isBlank()) continue;
            String[] ab = part.trim().split("-");
            s.add(toAddr(Long.parseUnsignedLong(ab[0], 16)), toAddr(Long.parseUnsignedLong(ab[1], 16)));
        }
        return s;
    }

    private boolean isCode(Address a) {
        return currentProgram.getListing().getInstructionAt(a) != null;
    }

    /** Disassemble at the entry and at every range start of the body that is not code yet. */
    private void ensureCode(Address entry, AddressSetView body) {
        if (!isCode(entry)) disassemble(entry);
        for (AddressRange r : body.getAddressRanges())
            if (!isCode(r.getMinAddress()) && currentProgram.getListing().getInstructionContaining(r.getMinAddress()) == null)
                disassemble(r.getMinAddress());
    }

    /** Returns null on success, else the reason. */
    private String rebound(Function f, AddressSetView body) {
        try {
            f.setBody(body);
            return null;
        } catch (Exception e) {
            return e.getClass().getSimpleName() + ": " + e.getMessage();
        }
    }

    private String create(Address entry, AddressSetView body) {
        ensureCode(entry, body);
        if (!isCode(entry)) return "MISSING-CODE";
        FunctionManager fm = currentProgram.getFunctionManager();
        try {
            fm.createFunction(null, entry, body, SourceType.DEFAULT);
            return null;
        } catch (Exception e) {
            // Fall back to Ghidra's own body computation, then re-bound.
            Function f = createFunction(entry, null);
            if (f == null) return "create failed: " + e.getMessage();
            String why = rebound(f, body);
            return why == null ? null : "created, but body: " + why;
        }
    }

    @Override
    public void run() throws Exception {
        Path tsv = Path.of(getScriptArgs()[0]);
        List<String> lines = Files.readAllLines(tsv, StandardCharsets.UTF_8);
        boolean prune = !lines.isEmpty() && lines.get(0).contains("#prune");
        Map<Address, AddressSet> want = new LinkedHashMap<>();
        for (int i = 0; i < lines.size(); i++) {
            String line = lines.get(i);
            if (line.isBlank() || line.startsWith("#") || line.startsWith("entry\t")) continue;
            String[] c = line.split("\t", -1);
            if (c.length < 4) { problems.add(tsv.getFileName() + ":" + (i + 1) + ": expected 4 columns"); continue; }
            want.put(toAddr(Long.parseUnsignedLong(c[0].trim(), 16)), parseBody(c[3].trim()));
        }
        FunctionManager fm = currentProgram.getFunctionManager();

        int extra = 0;
        List<Function> notListed = new ArrayList<>();
        for (Function f : fm.getFunctions(true)) if (!want.containsKey(f.getEntryPoint())) notListed.add(f);
        if (prune) {
            for (Function f : notListed) { removeFunction(f); nRemoved++; }
        } else extra = notListed.size();

        // Re-bound existing functions first, so that shrunk bodies make room for the ones still to be created.
        Map<Address, AddressSet> retry = new LinkedHashMap<>();
        for (Map.Entry<Address, AddressSet> e : want.entrySet()) {
            monitor.checkCancelled();
            Function f = fm.getFunctionAt(e.getKey());
            if (f == null) continue;
            if (f.getBody().equals(e.getValue())) { nUnchanged++; continue; }
            if (rebound(f, e.getValue()) == null) nRebounded++; else retry.put(e.getKey(), e.getValue());
        }
        for (Map.Entry<Address, AddressSet> e : want.entrySet()) {
            monitor.checkCancelled();
            if (fm.getFunctionAt(e.getKey()) != null) continue;
            String why = create(e.getKey(), e.getValue());
            if (why == null) nCreated++;
            else if (why.equals("MISSING-CODE")) { nMissingCode++; problems.add(e.getKey() + ": no code at entry"); }
            else if (why.startsWith("created")) { nCreated++; retry.put(e.getKey(), e.getValue()); }
            else retry.put(e.getKey(), e.getValue());
        }
        // One more round for the ones blocked by a neighbour that has since moved.
        for (Map.Entry<Address, AddressSet> e : retry.entrySet()) {
            Function f = fm.getFunctionAt(e.getKey());
            String why;
            if (f == null) {
                why = create(e.getKey(), e.getValue());
                if (why == null) { nCreated++; continue; }
            } else {
                if (f.getBody().equals(e.getValue())) { nRebounded++; continue; }
                why = rebound(f, e.getValue());
                if (why == null) { nRebounded++; continue; }
            }
            nFailed++;
            problems.add(e.getKey() + ": " + why);
        }
        println(String.format("FTM150ApplyFunctions: %d listed; created %d, rebounded %d, unchanged %d, missing-code %d,"
                + " failed %d, %s %d", want.size(), nCreated, nRebounded, nUnchanged, nMissingCode, nFailed,
                prune ? "removed" : "not listed (kept)", prune ? nRemoved : extra));
        int shown = 0;
        for (String p : problems) { if (shown++ < 100) println("PROBLEM " + p); }
        if (problems.size() > 100) println("... " + (problems.size() - 100) + " more problems");
    }
}
