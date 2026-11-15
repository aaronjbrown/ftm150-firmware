// Read-only dump of the program's own data types (structs, unions, enums, typedefs, function defs),
// the data items that use them, USER_DEFINED symbols, and functions whose signatures mention them.
// usage (headless, with -readOnly): -postScript FTM150DumpTypes.java <out.txt>
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.data.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.util.*;

public class FTM150DumpTypes extends GhidraScript {
    private PrintWriter out;
    private final Set<String> userTypes = new TreeSet<>();

    private boolean isUser(DataType dt) {
        if (dt == null) return false;
        SourceArchive sa = dt.getSourceArchive();
        String cat = dt.getCategoryPath().getPath();
        if (cat.startsWith("/DWARF") || cat.startsWith("/ELF")) return false;
        return sa == null || sa.getArchiveType() == ArchiveType.PROGRAM;
    }

    private DataType base(DataType dt) {
        while (true) {
            if (dt instanceof Pointer p) dt = p.getDataType();
            else if (dt instanceof Array a) dt = a.getDataType();
            else return dt;
            if (dt == null) return null;
        }
    }

    private void dumpType(DataType dt) {
        out.printf("### %s  [%s] size=%d  %s%n", dt.getPathName(), dt.getClass().getSimpleName(),
            dt.getLength(), dt.getDescription() == null ? "" : "\"" + dt.getDescription() + "\"");
        if (dt instanceof ghidra.program.model.data.Enum e) {
            for (String n : e.getNames())
                out.printf("    %-32s = 0x%X%s%n", n, e.getValue(n),
                    e.getComment(n) == null || e.getComment(n).isEmpty() ? "" : "   // " + e.getComment(n));
        } else if (dt instanceof Composite c) {
            out.printf("    packing=%s align=%s%n", c.isPackingEnabled(), c.getAlignment());
            for (DataTypeComponent m : c.getDefinedComponents()) {
                String bits = "";
                if (m.isBitFieldComponent()) {
                    BitFieldDataType b = (BitFieldDataType) m.getDataType();
                    bits = String.format(" bits %d..%d (base %s)", b.getBitOffset(),
                        b.getBitOffset() + b.getBitSize() - 1, b.getBaseDataType().getName());
                }
                out.printf("    +0x%02X len %-3d %-24s %-28s%s%s%n", m.getOffset(), m.getLength(),
                    m.getDataType().getDisplayName(), m.getFieldName(), bits,
                    m.getComment() == null ? "" : "   // " + m.getComment());
            }
        } else if (dt instanceof TypeDef t) {
            out.printf("    typedef of %s%n", t.getDataType().getPathName());
        } else if (dt instanceof FunctionDefinition f) {
            out.printf("    %s%n", f.getPrototypeString());
        }
    }

    @Override
    public void run() throws Exception {
        out = new PrintWriter(new FileWriter(getScriptArgs()[0]));
        DataTypeManager dtm = currentProgram.getDataTypeManager();
        out.println("## TYPES");
        List<DataType> all = new ArrayList<>();
        dtm.getAllDataTypes().forEachRemaining(all::add);
        all.sort(Comparator.comparing(DataType::getPathName));
        for (DataType dt : all) {
            if (dt instanceof Pointer || dt instanceof Array || dt instanceof BuiltInDataType) continue;
            if (dt instanceof BitFieldDataType) continue;
            if (!isUser(dt)) continue;
            userTypes.add(dt.getName());
            dumpType(dt);
        }
        out.println("\n## DATA USING PROGRAM TYPES (or with USER_DEFINED labels)");
        Listing L = currentProgram.getListing();
        SymbolTable st = currentProgram.getSymbolTable();
        for (Data d : L.getDefinedData(true)) {
            DataType b = base(d.getDataType());
            Symbol s = st.getPrimarySymbol(d.getAddress());
            boolean user = b != null && !(b instanceof BuiltInDataType) && isUser(b);
            boolean ulab = s != null && s.getSource() == SourceType.USER_DEFINED;
            if (user || ulab)
                out.printf("%s\t%s\t%s\t%s%n", d.getAddress(), s == null ? "" : s.getName(),
                    d.getDataType().getDisplayName(), s == null ? "" : s.getSource());
        }
        out.println("\n## USER_DEFINED SYMBOLS");
        for (Symbol s : st.getAllSymbols(true)) {
            if (s.getSource() != SourceType.USER_DEFINED) continue;
            out.printf("%s\t%s\t%s%n", s.getAddress(), s.getSymbolType(), s.getName(true));
        }
        out.println("\n## FUNCTIONS WITH USER SIGNATURE OR PROGRAM TYPES");
        for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
            String sig = f.getPrototypeString(false, false);
            boolean uses = false;
            for (String t : userTypes) if (sig.matches(".*\\b" + java.util.regex.Pattern.quote(t) + "\\b.*")) uses = true;
            if (uses || f.getSignatureSource() == SourceType.USER_DEFINED || f.getSymbol().getSource() == SourceType.USER_DEFINED)
                out.printf("%s\t%s\t%s\t%s%n", f.getEntryPoint(), f.getSymbol().getSource(), f.getSignatureSource(), sig);
        }
        out.close();
        println("FTM150DumpTypes: wrote " + getScriptArgs()[0]);
    }
}
