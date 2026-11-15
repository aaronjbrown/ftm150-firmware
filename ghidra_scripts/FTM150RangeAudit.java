// Read-only: for each "<addr>\t<type>" line in the input file, parses the type to get its length and lists every
// defined data item and symbol inside [addr, addr+len). Flags anything that a retype would destroy and that matters:
// USER_DEFINED labels, IMPORTED labels other than at addr, functions, and data whose type is a program type.
// usage: -postScript FTM150RangeAudit.java <in.tsv> <out.txt>
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.data.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import ghidra.util.data.DataTypeParser;
import java.io.*;
import java.nio.file.*;

public class FTM150RangeAudit extends GhidraScript {
    @Override public void run() throws Exception {
        String[] a = getScriptArgs();
        DataTypeManager dtm = currentProgram.getDataTypeManager();
        DataTypeParser p = new DataTypeParser(dtm, BuiltInDataTypeManager.getDataTypeManager(), null,
                DataTypeParser.AllowedDataTypes.FIXED_LENGTH);
        SymbolTable st = currentProgram.getSymbolTable();
        Listing L = currentProgram.getListing();
        try (PrintWriter out = new PrintWriter(new FileWriter(a[1]))) {
            for (String line : Files.readAllLines(Path.of(a[0]))) {
                String[] c = line.split("\t");
                if (c.length < 2) continue;
                Address start = toAddr(c[0]);
                int len;
                try { len = p.parse(c[1].trim()).getLength(); } catch (Exception e) { out.println("BADTYPE\t" + line); continue; }
                Address end = start.add(len - 1);
                AddressSet set = new AddressSet(start, end);
                StringBuilder flags = new StringBuilder();
                Data first = L.getDataContaining(start);
                if (first != null && first.getAddress().compareTo(start) < 0)
                    flags.append(" STARTS_INSIDE:" + first.getAddress() + "/" + first.getDataType().getDisplayName());
                Data last = L.getDataContaining(end);
                if (last != null && last.getAddress().add(last.getLength() - 1).compareTo(end) > 0)
                    flags.append(" ENDS_INSIDE:" + last.getAddress() + "/" + last.getDataType().getDisplayName());
                for (Data d : L.getDefinedData(set, true)) {
                    DataType b = d.getDataType();
                    while (b instanceof Array ar) b = ar.getDataType();
                    if (!(b instanceof BuiltInDataType) && !(b instanceof Pointer) && b.getSourceArchive() != null
                            && b.getSourceArchive().getArchiveType() == ArchiveType.PROGRAM)
                        flags.append(" PROGTYPE:" + d.getAddress() + "/" + d.getDataType().getDisplayName());
                }
                for (Symbol s : st.getSymbols(set, SymbolType.LABEL, true)) {
                    if (s.getSource() == SourceType.USER_DEFINED) flags.append(" USER:" + s.getAddress() + "/" + s.getName());
                    else if (s.getSource() == SourceType.IMPORTED && !s.getAddress().equals(start))
                        flags.append(" NAMED:" + s.getAddress() + "/" + s.getName());
                }
                for (Function f : currentProgram.getFunctionManager().getFunctions(set, true))
                    flags.append(" FUNC:" + f.getEntryPoint() + "/" + f.getName());
                out.println(c[0] + "\t" + c[1] + "\t" + len + "\t" + (flags.length() == 0 ? "OK" : flags.toString().trim()));
            }
        }
        println("FTM150RangeAudit: wrote " + a[1]);
    }
}
