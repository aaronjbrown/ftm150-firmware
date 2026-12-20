// Read-only: writes every memory reference as "<C|D> <from> <to>" (C = from an instruction, D = from data), sorted,
// to <out.txt>, and prints "CENSUS <count> BYTES <first 16 hex of SHA-256 over all initialized blocks in order>".
// Diff two outputs with `comm -3` to prove two rebuilds have the same references (docs/notes/equivalence.md).
// usage (headless, with -readOnly): -postScript FTM150RefCensus.java <out.txt>
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.*;
import ghidra.program.model.symbol.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;

public class FTM150RefCensus extends GhidraScript {
    @Override public void run() throws Exception {
        List<String> out = new ArrayList<>();
        ReferenceManager rm = currentProgram.getReferenceManager();
        Listing l = currentProgram.getListing();
        for (Address from : rm.getReferenceSourceIterator(currentProgram.getMemory(), true)) {
            boolean isData = l.getDataContaining(from) != null && l.getInstructionContaining(from) == null;
            for (Reference r : rm.getReferencesFrom(from))
                if (r.getToAddress().isMemoryAddress())
                    out.add((isData ? "D " : "C ") + from + " " + r.getToAddress());
        }
        Collections.sort(out);
        Files.write(Paths.get(getScriptArgs()[0]), out);
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        for (MemoryBlock b : currentProgram.getMemory().getBlocks()) if (b.isInitialized()) {
            byte[] buf = new byte[(int) b.getSize()]; b.getBytes(b.getStart(), buf); md.update(buf); }
        println("CENSUS " + out.size() + " BYTES " + HexFormat.of().formatHex(md.digest()).substring(0, 16));
    }
}
