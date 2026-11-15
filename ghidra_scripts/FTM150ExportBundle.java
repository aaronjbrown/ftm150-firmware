// Exports a text "analysis bundle" for grep-based reverse engineering:
//   functions.tsv   entry, name, size, signature, callers, callees
//   decomp.c        decompiled C of every function (header line: "//@@ FUNC <entry> <name>")
//   disasm.asm      disassembly of every function (header line: ";@@ FUNC <entry> <name>")
//   strings.tsv     ASCII strings (>=4 chars) in initialized memory + functions referencing them
//   globals.tsv     RAM/PERIPH addresses referenced by code: address, reads, writes, functions
// usage (headless): -postScript FTM150ExportBundle.java <output dir>
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.util.*;

public class FTM150ExportBundle extends GhidraScript {

    private String fnName(Address a) {
        Function f = getFunctionContaining(a);
        return f == null ? "?" + a : f.getName() + "@" + f.getEntryPoint();
    }

    @Override
    public void run() throws Exception {
        File out = new File(getScriptArgs()[0]);
        out.mkdirs();
        FunctionManager fm = currentProgram.getFunctionManager();
        Listing L = currentProgram.getListing();

        // functions.tsv
        try (PrintWriter w = new PrintWriter(new FileWriter(new File(out, "functions.tsv")))) {
            w.println("entry\tname\tsize\tsignature\tcallers\tcallees");
            for (Function f : fm.getFunctions(true)) {
                StringBuilder callers = new StringBuilder(), callees = new StringBuilder();
                for (Function g : f.getCallingFunctions(monitor)) callers.append(g.getEntryPoint()).append(' ');
                for (Function g : f.getCalledFunctions(monitor)) callees.append(g.getEntryPoint()).append(' ');
                w.println(f.getEntryPoint() + "\t" + f.getName() + "\t" + f.getBody().getNumAddresses() + "\t" +
                          f.getSignature().getPrototypeString() + "\t" + callers.toString().trim() + "\t" + callees.toString().trim());
            }
        }

        // disasm.asm
        try (PrintWriter w = new PrintWriter(new FileWriter(new File(out, "disasm.asm")))) {
            for (Function f : fm.getFunctions(true)) {
                w.println(";@@ FUNC " + f.getEntryPoint() + " " + f.getName());
                for (Instruction i : L.getInstructions(f.getBody(), true)) {
                    StringBuilder refs = new StringBuilder();
                    for (Reference r : i.getReferencesFrom())
                        if (!r.getReferenceType().isFlow()) refs.append(" ; ref ").append(r.getToAddress());
                    w.println("  " + i.getAddress() + "  " + i + refs);
                }
            }
        }

        // strings.tsv
        Memory mem = currentProgram.getMemory();
        try (PrintWriter w = new PrintWriter(new FileWriter(new File(out, "strings.tsv")))) {
            w.println("address\tstring\treferenced_by");
            for (MemoryBlock b : mem.getBlocks()) {
                if (!b.isInitialized()) continue;
                byte[] data = new byte[(int) b.getSize()];
                b.getBytes(b.getStart(), data);
                int run = 0;
                for (int i = 0; i <= data.length; i++) {
                    boolean pr = i < data.length && data[i] >= 0x20 && data[i] < 0x7F;
                    if (pr) { run++; continue; }
                    if (run >= 4) {
                        Address a = b.getStart().add(i - run);
                        String s = new String(data, i - run, run, "ISO-8859-1");
                        Set<String> by = new TreeSet<>();
                        // references to the start, or into the first 16 bytes (table entries)
                        for (int k = 0; k < Math.min(run, 16); k++)
                            for (Reference r : getReferencesTo(a.add(k))) by.add(fnName(r.getFromAddress()) + (k > 0 ? "+" + k : ""));
                        w.println(a + "\t" + s.replace("\t", " ") + "\t" + String.join(" ", by));
                    }
                    run = 0;
                }
            }
        }

        // globals.tsv
        TreeMap<Address, int[]> rw = new TreeMap<>();
        TreeMap<Address, Set<String>> users = new TreeMap<>();
        ReferenceManager rm = currentProgram.getReferenceManager();
        for (MemoryBlock b : mem.getBlocks()) {
            if (b.isInitialized()) continue;
            AddressIterator it = rm.getReferenceDestinationIterator(new AddressSet(b.getStart(), b.getEnd()), true);
            while (it.hasNext()) {
                Address a = it.next();
                int[] c = rw.computeIfAbsent(a, k -> new int[2]);
                Set<String> u = users.computeIfAbsent(a, k -> new TreeSet<>());
                for (Reference r : getReferencesTo(a)) {
                    if (r.getReferenceType().isWrite()) c[1]++; else c[0]++;
                    u.add(fnName(r.getFromAddress()));
                }
            }
        }
        try (PrintWriter w = new PrintWriter(new FileWriter(new File(out, "globals.tsv")))) {
            w.println("address\treads\twrites\tfunctions");
            for (var e : rw.entrySet())
                w.println(e.getKey() + "\t" + e.getValue()[0] + "\t" + e.getValue()[1] + "\t" + String.join(" ", users.get(e.getKey())));
        }

        // decomp.c
        DecompInterface di = new DecompInterface();
        di.openProgram(currentProgram);
        int n = 0, failed = 0;
        try (PrintWriter w = new PrintWriter(new FileWriter(new File(out, "decomp.c")))) {
            for (Function f : fm.getFunctions(true)) {
                monitor.checkCancelled();
                DecompileResults r = di.decompileFunction(f, 60, monitor);
                w.println("//@@ FUNC " + f.getEntryPoint() + " " + f.getName());
                if (r.decompileCompleted()) w.println(r.getDecompiledFunction().getC());
                else { w.println("// decompile failed: " + r.getErrorMessage()); failed++; }
                n++;
            }
        }
        println("bundle: " + n + " functions (" + failed + " decompile failures) -> " + out);
    }
}
