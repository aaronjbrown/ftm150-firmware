// Applies names tables (annotations/<prog>/*.tsv, format in annotations/SPEC.md) to the current program:
//   func    -> rename function (+ optional C prototype), plate comment "[C|I] comment"
//   global  -> primary label (+ optional data type, e.g. byte[128]), plate comment
//   comment -> plate comment only; with type pre, eol or post that comment instead, verbatim (\n = line break),
//              set only where there is none or the same text (a different one is kept and reported)
//   local   -> label in the namespace of the function whose body contains the address (shown as func::name), plate
// Rows whose `program` column does not match the current program (MAIN/SUB, from the program name) are skipped.
// Names are written with SourceType.IMPORTED, so re-running updates earlier runs but never overwrites a
// USER_DEFINED name (one typed in the GUI). Comments written by this script end in "{names/<file>}" and are
// replaced on re-run; other comment text is kept.
// usage (headless): -postScript FTM150ApplyNames.java <tsv or directory> [...]
//@category FTM150
import ghidra.app.cmd.function.ApplyFunctionSignatureCmd;
import ghidra.app.script.GhidraScript;
import ghidra.app.util.cparser.C.CParser;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import ghidra.util.data.DataTypeParser;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public class FTM150ApplyNames extends GhidraScript {
    private int nFunc, nSig, nGlob, nType, nCmt, nSkip;
    private final List<String> problems = new ArrayList<>();

    private void problem(String src, String msg) {
        problems.add(src + ": " + msg);
        nSkip++;
    }

    @Override
    public void run() throws Exception {
        String pname = currentProgram.getName().toUpperCase();
        String prog = pname.contains("SUB") ? "sub" : "main";
        List<File> files = new ArrayList<>();
        for (String a : getScriptArgs()) {
            File f = new File(a);
            if (f.isDirectory()) {
                File[] l = f.listFiles((d, n) -> n.endsWith(".tsv"));
                Arrays.sort(l);
                files.addAll(Arrays.asList(l));
            } else files.add(f);
        }
        if (files.isEmpty()) throw new IllegalArgumentException("give one or more .tsv files or directories");
        println("Program " + currentProgram.getName() + " -> rows for '" + prog + "'");
        for (File f : files) applyFile(f, prog);
        println(String.format("functions renamed %d, signatures %d, globals %d, data types %d, comments %d, problems %d",
                nFunc, nSig, nGlob, nType, nCmt, nSkip));
        for (String p : problems) println("PROBLEM " + p);
    }

    private void applyFile(File file, String prog) throws Exception {
        String tag = "{names/" + file.getName() + "}";
        int lineNo = 0;
        for (String line : Files.readAllLines(file.toPath(), StandardCharsets.UTF_8)) {
            lineNo++;
            if (line.isBlank() || line.startsWith("#") || line.startsWith("program\t")) continue;
            String[] c = line.split("\t", -1);
            String src = file.getName() + ":" + lineNo;
            if (c.length < 7) { problem(src, "expected 7 columns, got " + c.length); continue; }
            if (!c[0].trim().equalsIgnoreCase(prog)) continue;
            monitor.checkCancelled();
            Address a;
            try { a = toAddr(Long.parseUnsignedLong(c[1].trim().replaceFirst("^0[xX]", ""), 16)); }
            catch (Exception e) { problem(src, "bad address " + c[1]); continue; }
            String kind = c[2].trim(), name = c[3].trim(), type = c[4].trim(), conf = c[5].trim(), cmt = c[6].trim();
            if (!name.isEmpty() && !name.matches("[A-Za-z_][A-Za-z0-9_]*")) { problem(src, "bad name " + name); continue; }
            String plate = (cmt.isEmpty() && conf.isEmpty()) ? null
                    : "[" + (conf.isEmpty() ? "?" : conf) + "] " + cmt + " " + tag;
            switch (kind) {
                case "func": doFunc(src, a, name, type, plate, tag); break;
                case "global": doGlobal(src, a, name, type, plate, tag); break;
                case "comment":
                    if (type.equals("pre") || type.equals("eol") || type.equals("post")) setComment(src, a, type, cmt);
                    else if (plate != null) setPlate(a, plate, tag);
                    break;
                case "local": doLocal(src, a, name, plate, tag); break;
                default: problem(src, "unknown kind " + kind);
            }
        }
    }

    private void setComment(String src, Address a, String type, String cmt) {
        CommentType ct = type.equals("pre") ? CommentType.PRE : type.equals("eol") ? CommentType.EOL : CommentType.POST;
        String text = cmt.replace("\\n", "\n");
        Listing L = currentProgram.getListing();
        String old = L.getComment(ct, a);
        if (old != null && !old.equals(text)) {
            problem(src, "comment " + type + " at " + a + " differs; left as is");
            return;
        }
        if (old == null) L.setComment(a, ct, text);
        nCmt++;
    }

    private void setPlate(Address a, String plate, String tag) {
        Listing L = currentProgram.getListing();
        String old = L.getComment(CommentType.PLATE, a);
        StringBuilder keep = new StringBuilder();
        if (old != null)
            for (String l : old.split("\n"))
                if (!l.endsWith(tag) && !l.isBlank()) keep.append(l).append('\n');
        keep.append(plate);
        L.setComment(a, CommentType.PLATE, keep.toString());
        nCmt++;
    }

    /** Rename the primary symbol at a, unless the user typed a different name there. */
    private boolean rename(String src, Symbol s, String name) throws Exception {
        if (s.getName().equals(name)) return true;
        if (s.getSource() == SourceType.USER_DEFINED) {
            problem(src, "kept user name " + s.getName() + " (wanted " + name + ")");
            return false;
        }
        SymbolTable st = currentProgram.getSymbolTable();
        for (Symbol other : st.getGlobalSymbols(name))
            if (!other.getAddress().equals(s.getAddress())) {
                problem(src, "name " + name + " already used at " + other.getAddress());
                return false;
            }
        s.setName(name, SourceType.IMPORTED);
        return true;
    }

    private void doFunc(String src, Address a, String name, String type, String plate, String tag) throws Exception {
        Function f = getFunctionAt(a);
        if (f == null) { problem(src, "no function at " + a + " (" + name + ")"); return; }
        if (!name.isEmpty() && rename(src, f.getSymbol(), name)) nFunc++;
        if (!type.isEmpty()) {
            if (f.getSignatureSource() == SourceType.USER_DEFINED) {
                problem(src, "kept user signature of " + f.getName());
            } else {
                try {
                    String proto = type.trim().replaceAll(";$", "");
                    DataTypeManager dtm = currentProgram.getDataTypeManager();
                    CParser cp = new CParser(dtm, false,
                            new DataTypeManager[] { dtm, BuiltInDataTypeManager.getDataTypeManager() });
                    DataType parsed = cp.parse(proto + ";");
                    if (!(parsed instanceof FunctionDefinitionDataType def))
                        throw new Exception("not a function prototype: " + parsed);
                    if (!def.getName().equals(f.getName()))
                        throw new Exception("prototype name " + def.getName() + " != " + f.getName());
                    def.setCallingConvention(f.getCallingConventionName());
                    ApplyFunctionSignatureCmd cmd = new ApplyFunctionSignatureCmd(a, def, SourceType.IMPORTED);
                    if (!cmd.applyTo(currentProgram, monitor)) throw new Exception(cmd.getStatusMsg());
                    nSig++;
                } catch (Exception e) {
                    problem(src, "signature '" + type + "': " + e.getMessage());
                }
            }
        }
        if (plate != null) setPlate(a, plate, tag);
    }

    private void doLocal(String src, Address a, String name, String plate, String tag) throws Exception {
        Function f = currentProgram.getFunctionManager().getFunctionContaining(a);
        if (f == null) { problem(src, "local " + name + ": " + a + " is not inside a function"); return; }
        if (name.isEmpty()) { problem(src, "local row without a name"); return; }
        SymbolTable st = currentProgram.getSymbolTable();
        Symbol same = st.getSymbol(name, a, f);
        if (same == null) {
            for (Symbol s : st.getSymbols(name, f))
                if (!s.getAddress().equals(a)) { problem(src, "local " + f.getName() + "::" + name + " already at " + s.getAddress()); return; }
            same = st.createLabel(a, name, f, SourceType.IMPORTED);
            nGlob++;
        }
        Symbol prim = st.getPrimarySymbol(a);
        if (prim == null || prim.getSource() == SourceType.DEFAULT) same.setPrimary();
        if (plate != null) setPlate(a, plate, tag);
    }

    private void doGlobal(String src, Address a, String name, String type, String plate, String tag) throws Exception {
        if (currentProgram.getMemory().getBlock(a) == null) { problem(src, "address " + a + " not in memory"); return; }
        if (!name.isEmpty()) {
            SymbolTable st = currentProgram.getSymbolTable();
            Symbol prim = st.getPrimarySymbol(a);
            boolean ok;
            Symbol same = st.getSymbol(name, a, null);
            if (same != null && prim != null && prim.getSymbolType() != SymbolType.FUNCTION) {
                // The name is already a label here (e.g. an analyzer slot label beside the analyzer's INTB/EXTB
                // label): make it primary rather than renaming the other label onto a duplicate name.
                if (!same.isPrimary()) same.setPrimary();
                ok = true;
            } else if (prim == null || prim.getSource() == SourceType.DEFAULT) {
                boolean clash = false;
                for (Symbol other : st.getGlobalSymbols(name))
                    if (!other.getAddress().equals(a)) { clash = true; problem(src, "name " + name + " already used at " + other.getAddress()); }
                ok = !clash && st.createLabel(a, name, SourceType.IMPORTED) != null;
                if (ok) st.getSymbol(name, a, null).setPrimary();
            } else if (prim.getSymbolType() == SymbolType.FUNCTION) {
                problem(src, a + " is function " + prim.getName() + "; use kind func");
                ok = false;
            } else ok = rename(src, prim, name);
            if (ok) nGlob++;
        }
        if (!type.isEmpty()) {
            try {
                DataTypeManager dtm = currentProgram.getDataTypeManager();
                DataTypeParser p = new DataTypeParser(dtm, BuiltInDataTypeManager.getDataTypeManager(), null,
                        DataTypeParser.AllowedDataTypes.FIXED_LENGTH);
                DataType dt = p.parse(type);
                Data existing = getDataAt(a);
                if (existing != null && existing.isDefined() && existing.getDataType().isEquivalent(dt)) { /* already */ }
                else {
                    DataUtilities.createData(currentProgram, a, dt, -1,
                            DataUtilities.ClearDataMode.CLEAR_ALL_UNDEFINED_CONFLICT_DATA);
                    nType++;
                }
            } catch (Exception e) {
                problem(src, "type '" + type + "' at " + a + ": " + e.getMessage());
            }
        }
        if (plate != null) setPlate(a, plate, tag);
    }
}
