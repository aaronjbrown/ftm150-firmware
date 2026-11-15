// Read-only report: default-named (unlabelled) functions and data/variable symbols, ranked by reference count.
// Variables = non-function DEFAULT symbols that are not code labels (LAB_/SUB_), i.e. DAT_, PTR_, BYTE_, s_, ...
// Also counts referenced addresses that have no symbol at all.
// usage: -postScript FTM150Unlabelled.java <out.tsv>
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.util.*;

public class FTM150Unlabelled extends GhidraScript {
    record Row(String kind, Address a, String name, int refs, int funcs, String block, String type, String inside) {}

    @Override public void run() throws Exception {
        SymbolTable st = currentProgram.getSymbolTable();
        ReferenceManager rm = currentProgram.getReferenceManager();
        Listing L = currentProgram.getListing();
        FunctionManager fm = currentProgram.getFunctionManager();
        List<Row> rows = new ArrayList<>();
        for (Symbol s : st.getAllSymbols(true)) {
            if (s.getSource() != SourceType.DEFAULT || !s.isPrimary()) continue;
            Address a = s.getAddress();
            if (!a.isMemoryAddress()) continue;
            String kind;
            if (s.getSymbolType() == SymbolType.FUNCTION) kind = "func";
            else if (s.getSymbolType() == SymbolType.LABEL) {
                if (L.getInstructionAt(a) != null || L.getInstructionContaining(a) != null) continue; // LAB_/SUB_ code labels
                kind = "var";
            } else continue;
            int refs = 0;
            Set<Function> fs = new HashSet<>();
            for (Reference r : rm.getReferencesTo(a)) {
                if (r.getReferenceType().isFlow() && kind.equals("var")) continue;
                refs++;
                Function f = fm.getFunctionContaining(r.getFromAddress());
                if (f != null) fs.add(f);
            }
            MemoryBlock b = currentProgram.getMemory().getBlock(a);
            Data d = L.getDataAt(a);
            Data c = L.getDataContaining(a);
            String inside = "";
            if (c != null && !c.getAddress().equals(a)) {
                Symbol cs = st.getPrimarySymbol(c.getAddress());
                inside = (cs == null ? c.getAddress().toString() : cs.getName()) + "+0x" + Long.toHexString(a.subtract(c.getAddress()));
            }
            rows.add(new Row(kind, a, s.getName(), refs, fs.size(), b == null ? "?" : b.getName(),
                    d == null ? "" : d.getDataType().getDisplayName(), inside));
        }
        rows.sort(Comparator.comparingInt((Row r) -> -r.refs).thenComparing(r -> r.a));
        try (PrintWriter out = new PrintWriter(new FileWriter(getScriptArgs()[0]))) {
            out.println("kind\taddress\tname\trefs\tfunctions\tblock\ttype\tinside");
            for (Row r : rows)
                out.printf("%s\t%s\t%s\t%d\t%d\t%s\t%s\t%s%n", r.kind, r.a, r.name, r.refs, r.funcs, r.block, r.type, r.inside);
        }
        long nf = rows.stream().filter(r -> r.kind.equals("func")).count();
        long nv = rows.size() - nf;
        long nv0 = rows.stream().filter(r -> r.kind.equals("var") && r.refs == 0).count();
        println(String.format("FTM150Unlabelled: %d functions, %d variables (%d with 0 refs) -> %s", nf, nv, nv0, getScriptArgs()[0]));
    }
}
