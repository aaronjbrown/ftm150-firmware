// Applies annotations/<prog>/*.spec to the current program: creates or replaces the listed enums, structs
// and unions (DataTypeConflictHandler.REPLACE_HANDLER, so existing uses keep pointing at them), then runs
// the `relabel` (forced, USER_DEFINED, only if the current name matches or the address has only a default name),
// `retype` (clear, then create), `setfield` (one field of an existing struct), `unfunc` (remove a function named as given, or still default-named) and
// `delabel` (remove a misplaced label) lines. Syntax is described at the top of the spec file. Types the spec does not list are left alone.
// usage (headless): -postScript FTM150ApplyTypes.java <spec>
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.*;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.*;
import ghidra.util.data.DataTypeParser;
import java.nio.file.*;
import java.util.*;

public class FTM150ApplyTypes extends GhidraScript {
    private final List<String> problems = new ArrayList<>();
    private int nEnum, nStruct, nRelabel, nRetype;

    private static long num(String s) {
        return s.startsWith("0x") || s.startsWith("0X") ? Long.parseLong(s.substring(2), 16) : Long.parseLong(s);
    }

    private static String rest(String[] t, int from) {
        return from >= t.length ? "" : String.join(" ", Arrays.copyOfRange(t, from, t.length));
    }

    private DataType resolve(String type) throws Exception {
        DataTypeManager dtm = currentProgram.getDataTypeManager();
        DataTypeParser p = new DataTypeParser(dtm, BuiltInDataTypeManager.getDataTypeManager(), null,
                DataTypeParser.AllowedDataTypes.FIXED_LENGTH);
        return p.parse(type);
    }

    @Override
    public void run() throws Exception {
        List<String> lines = Files.readAllLines(Path.of(getScriptArgs()[0]));
        DataTypeManager dtm = currentProgram.getDataTypeManager();
        EnumDataType curEnum = null;
        StructureDataType curStruct = null;
        UnionDataType curUnion = null;
        List<String[]> fields = new ArrayList<>();
        List<String> fixups = new ArrayList<>();
        lines.add("end");
        for (String raw : lines) {
            String ln = raw.replaceAll("\\s+$", "");
            if (ln.isEmpty() || ln.trim().startsWith("#")) continue;
            String[] t = ln.trim().split("\\s+");
            boolean member = Character.isWhitespace(ln.charAt(0));
            if (member) {
                if (curEnum != null) {
                    curEnum.add(t[0], num(t[1]), t.length > 2 ? ("[" + t[2] + "] " + rest(t, 3)).trim() : null);
                } else if (curStruct != null || curUnion != null) {
                    fields.add(t);
                } else problems.add("member outside a type: " + ln);
                continue;
            }
            // a new top-level line: close the open type first
            if (curEnum != null) { dtm.addDataType(curEnum, DataTypeConflictHandler.REPLACE_HANDLER); nEnum++; curEnum = null; }
            if (curStruct != null) {
                for (String[] f : fields) {
                    try {
                        DataType dt = resolve(f[1]);
                        String cmt = f.length > 3 ? ("[" + f[3] + "] " + rest(f, 4)).trim() : null;
                        curStruct.replaceAtOffset((int) num(f[0]), dt, dt.getLength(), f[2], cmt);
                    } catch (Exception e) {
                        problems.add(curStruct.getName() + "." + f[2] + ": " + e.getMessage());
                    }
                }
                dtm.addDataType(curStruct, DataTypeConflictHandler.REPLACE_HANDLER);
                nStruct++;
                curStruct = null;
                fields.clear();
            }
            if (curUnion != null) {
                for (String[] f : fields) {
                    try {
                        DataType dt = resolve(f[1]);
                        String cmt = f.length > 3 ? ("[" + f[3] + "] " + rest(f, 4)).trim() : null;
                        curUnion.add(dt, dt.getLength(), f[2], cmt);
                    } catch (Exception e) {
                        problems.add(curUnion.getName() + "." + f[2] + ": " + e.getMessage());
                    }
                }
                dtm.addDataType(curUnion, DataTypeConflictHandler.REPLACE_HANDLER);
                nStruct++;
                curUnion = null;
                fields.clear();
            }
            switch (t[0]) {
                case "enum" -> {
                    curEnum = new EnumDataType(CategoryPath.ROOT, t[1], (int) num(t[2]), dtm);
                    curEnum.setDescription(rest(t, 3));
                }
                case "struct" -> {
                    curStruct = new StructureDataType(CategoryPath.ROOT, t[1], (int) num(t[2]), dtm);
                    curStruct.setDescription(rest(t, 3));
                }
                case "union" -> {
                    curUnion = new UnionDataType(CategoryPath.ROOT, t[1], dtm);
                    curUnion.setDescription(rest(t, 3));
                }
                case "relabel", "retype", "delabel", "unfunc", "setfield" -> fixups.add(ln.trim());
                case "end" -> { }
                default -> problems.add("unknown line: " + ln);
            }
        }
        SymbolTable st = currentProgram.getSymbolTable();
        for (String f : fixups) {
            String[] t = f.split("\\s+");
            Address a = t[0].equals("setfield") ? null : toAddr(t[1]);
            try {
                if (t[0].equals("unfunc")) {
                    Function fn = getFunctionAt(a);
                    // A clean rebuild has the analysis' default name (FUN_/thunk_FUN_) where the project had t[2].
                    if (fn != null && (fn.getName().equals(t[2]) || fn.getSymbol().getSource() == SourceType.DEFAULT
                            || fn.getSymbol().getSource() == SourceType.ANALYSIS)) { removeFunction(fn); nRelabel++; }
                    else if (fn != null) problems.add("unfunc " + a + ": function is " + fn.getName() + ", expected " + t[2]);
                    continue;
                }
                if (t[0].equals("setfield")) {
                    // setfield <struct> <offset> <type> <field> [<C|I|?> <comment...>]: (re)defines one field of an
                    // existing struct, e.g. one whose field type only exists once a later spec has been applied.
                    DataType sdt = dtm.getDataType(new CategoryPath("/"), t[1]);
                    if (!(sdt instanceof Structure st0)) { problems.add(f + ": no struct " + t[1]); continue; }
                    DataType dt = resolve(t[3]);
                    String cmt = t.length > 5 ? ("[" + t[5] + "] " + rest(t, 6)).trim() : null;
                    st0.replaceAtOffset((int) num(t[2]), dt, dt.getLength(), t[4], cmt);
                    nRetype++;
                    continue;
                }
                if (t[0].equals("delabel")) {
                    boolean done = false;
                    for (Symbol s : st.getSymbols(a))
                        if (s.getName().equals(t[2]) && s.getSource() != SourceType.DEFAULT) { done = s.delete(); nRelabel++; }
                    continue;
                }
                if (t[0].equals("relabel")) {
                    Symbol s = st.getPrimarySymbol(a);
                    if (s != null && s.getName().equals(t[3])) continue;
                    if (s == null || s.getSource() == SourceType.DEFAULT) {
                        // Clean rebuild: the old name never existed here, so give the item its final name.
                        Symbol n = st.createLabel(a, t[3], SourceType.USER_DEFINED);
                        n.setPrimary();
                        nRelabel++;
                        continue;
                    }
                    if (!s.getName().equals(t[2])) {
                        problems.add("relabel " + a + ": expected " + t[2] + ", found " + (s == null ? "nothing" : s.getName()));
                        continue;
                    }
                    s.setName(t[3], SourceType.USER_DEFINED);
                    nRelabel++;
                } else {
                    DataType dt = resolve(t[2]);
                    int clear = Integer.parseInt(t[3]);
                    clearListing(a, a.add(clear - 1));
                    createData(a, dt);
                    nRetype++;
                }
            } catch (Exception e) {
                problems.add(f + ": " + e.getMessage());
            }
        }
        println(String.format("FTM150ApplyTypes: %d enums, %d structs, %d relabels, %d retypes, %d problems",
                nEnum, nStruct, nRelabel, nRetype, problems.size()));
        for (String p : problems) println("  problem: " + p);
    }
}
