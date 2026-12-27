// Disassembles and creates the functions listed in annotations/<prog>/seed_entries.txt: code that nothing calls or
// points to, which auto-analysis therefore never reaches. Runs before the first Auto Analyze, so that the analyzers
// see this code like any other. One hex address per line; '#' starts a comment.
// The disassembler stops inside a long run of identical bytes, and MAIN has NOP delays longer than that, so the
// script follows the fall-through of each entry and starts again wherever the disassembler stopped.
// usage (headless): -preScript FTM150SeedCode.java <seed_entries.txt>
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public class FTM150SeedCode extends GhidraScript {
    /** Disassembles from a along the fall-through, up to the first instruction that does not fall through. */
    private void follow(Address a) throws Exception {
        for (Address p = a; p != null; ) {
            monitor.checkCancelled();
            if (getInstructionAt(p) == null) disassemble(p);
            Instruction i = getInstructionAt(p);
            p = i == null ? null : i.getFallThrough();
        }
    }

    @Override
    public void run() throws Exception {
        List<Address> entries = new ArrayList<>();
        for (String line : Files.readAllLines(Path.of(getScriptArgs()[0]), StandardCharsets.UTF_8)) {
            String s = line.replaceFirst("#.*", "").trim();
            if (!s.isEmpty()) entries.add(toAddr(Long.parseUnsignedLong(s, 16)));
        }
        int made = 0, bad = 0;
        for (Address a : entries) {
            monitor.checkCancelled();
            follow(a);
            boolean ok = getInstructionAt(a) != null && (getFunctionAt(a) != null || createFunction(a, null) != null);
            if (ok) made++;
            else { bad++; println("PROBLEM " + a + ": no function"); }
        }
        println(String.format("FTM150SeedCode: %d listed, %d functions, %d failed", entries.size(), made, bad));
    }
}
