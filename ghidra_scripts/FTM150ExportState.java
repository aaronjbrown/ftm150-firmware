// Read-only dump of a program's annotation state, for tools/state.py (function lists, GUI harvest, equivalence).
// Writes one header line, then one row per item, sorted by kind, then address:
//   kind  address  name  source  type_or_signature  extra
//   func   entry    name  <name source>|<signature source>  prototype  body "start-end[,start-end...]"
//   label  address  name  source  ""  "primary" or ""          (every non-DEFAULT, non-function symbol)
//   data   address  primary name  ""  data type  length          (defined data with a non-default type)
//   plate  address  ""  ""  ""  comment text, with \ tab newline escaped as \\ \t \n
//   type   ""  category path/name  ""  "<class> <layout hash>"  size   (the program's own data types)
// usage (headless, with -readOnly): -postScript FTM150ExportState.java <out.tsv>
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.data.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;

public class FTM150ExportState extends GhidraScript {

    private static String esc(String s) {
        if (s == null) return "";
        return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r");
    }

    private static String clean(String s) {
        return s == null ? "" : s.replace("\t", " ").replace("\n", " ").replace("\r", " ");
    }

    private static String hex(Address a) {
        return Long.toHexString(a.getOffset());
    }

    private static boolean isProgramType(DataType dt) {
        if (dt == null) return false;
        String cat = dt.getCategoryPath().getPath();
        if (cat.startsWith("/DWARF") || cat.startsWith("/ELF")) return false;
        SourceArchive sa = dt.getSourceArchive();
        return sa == null || sa.getArchiveType() == ArchiveType.PROGRAM;
    }

    /** Canonical text of a type's layout; its hash goes into the dump so that layout changes are visible. */
    private static String layout(DataType dt) {
        StringBuilder b = new StringBuilder(dt.getClass().getSimpleName()).append(' ').append(dt.getLength());
        if (dt instanceof ghidra.program.model.data.Enum e) {
            for (String n : e.getNames()) b.append('|').append(n).append('=').append(e.getValue(n));
        } else if (dt instanceof Composite c) {
            b.append("|pack=").append(c.isPackingEnabled());
            for (DataTypeComponent m : c.getDefinedComponents()) {
                b.append('|').append(m.getOffset()).append(':').append(m.getLength()).append(':')
                 .append(m.getDataType().getPathName()).append(':').append(m.getFieldName());
                if (m.isBitFieldComponent()) {
                    BitFieldDataType bf = (BitFieldDataType) m.getDataType();
                    b.append(":bits").append(bf.getBitOffset()).append('/').append(bf.getBitSize());
                }
            }
        } else if (dt instanceof TypeDef t) {
            b.append("|typedef ").append(t.getDataType().getPathName());
        } else if (dt instanceof FunctionDefinition f) {
            b.append('|').append(f.getPrototypeString());
        }
        return b.toString();
    }

    private static String hash8(String s) throws Exception {
        byte[] d = MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.UTF_8));
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < 4; i++) b.append(String.format("%02x", d[i]));
        return b.toString();
    }

    private static void row(PrintWriter w, String... c) {
        w.println(String.join("\t", c));
    }

    @Override
    public void run() throws Exception {
        String outPath = getScriptArgs()[0];
        Listing L = currentProgram.getListing();
        SymbolTable st = currentProgram.getSymbolTable();
        FunctionManager fm = currentProgram.getFunctionManager();
        int nf = 0, nl = 0, nd = 0, np = 0, nt = 0;
        try (PrintWriter w = new PrintWriter(new OutputStreamWriter(new FileOutputStream(outPath), StandardCharsets.UTF_8))) {
            row(w, "kind", "address", "name", "source", "type_or_signature", "extra");

            for (Function f : fm.getFunctions(true)) {
                monitor.checkCancelled();
                StringBuilder body = new StringBuilder();
                for (AddressRange r : f.getBody().getAddressRanges()) {
                    if (body.length() > 0) body.append(',');
                    body.append(hex(r.getMinAddress())).append('-').append(hex(r.getMaxAddress()));
                }
                row(w, "func", hex(f.getEntryPoint()), f.getName(),
                    f.getSymbol().getSource() + "|" + f.getSignatureSource(),
                    clean(f.getSignature().getPrototypeString()), body.toString());
                nf++;
            }

            List<Symbol> labels = new ArrayList<>();
            for (Symbol s : st.getAllSymbols(false)) {
                if (s.getSource() == SourceType.DEFAULT || s.isExternal()) continue;
                SymbolType t = s.getSymbolType();
                if (t != SymbolType.LABEL) continue;
                labels.add(s);
            }
            labels.sort(Comparator.comparing(Symbol::getAddress).thenComparing(s -> s.getName(true)));
            for (Symbol s : labels) {
                row(w, "label", hex(s.getAddress()), clean(s.getName(true)), s.getSource().toString(), "",
                    s.isPrimary() ? "primary" : "");
                nl++;
            }

            for (Data d : L.getDefinedData(true)) {
                monitor.checkCancelled();
                DataType dt = d.getDataType();
                if (dt == null || dt instanceof DefaultDataType) continue;
                Symbol s = st.getPrimarySymbol(d.getAddress());
                String name = s == null || s.getSource() == SourceType.DEFAULT ? "" : s.getName(true);
                row(w, "data", hex(d.getAddress()), clean(name), "", clean(dt.getDisplayName()),
                    Integer.toString(d.getLength()));
                nd++;
            }

            AddressIterator it = L.getCommentAddressIterator(CommentType.PLATE, currentProgram.getMemory(), true);
            for (Address a : it) {
                String c = L.getComment(CommentType.PLATE, a);
                if (c == null) continue;
                row(w, "plate", hex(a), "", "", "", esc(c));
                np++;
            }

            List<DataType> types = new ArrayList<>();
            currentProgram.getDataTypeManager().getAllDataTypes().forEachRemaining(types::add);
            types.sort(Comparator.comparing(DataType::getPathName));
            for (DataType dt : types) {
                if (dt instanceof Pointer || dt instanceof Array || dt instanceof BuiltInDataType
                        || dt instanceof BitFieldDataType || !isProgramType(dt)) continue;
                row(w, "type", "", clean(dt.getPathName()), "",
                    dt.getClass().getSimpleName() + " " + hash8(layout(dt)), Integer.toString(dt.getLength()));
                nt++;
            }
        }
        println(String.format("FTM150ExportState: func %d, label %d, data %d, plate %d, type %d -> %s",
            nf, nl, nd, np, nt, outPath));
    }
}
