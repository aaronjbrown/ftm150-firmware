// Read-only: for every names/*.tsv `global` row with a type, checks that the program has data of that type at the
// address. Prints mismatches (missing data, other type, or the address lies inside another data item).
// usage: -postScript FTM150CheckTypes.java <tsv or directory> [...]
//@category FTM150
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.*;
import ghidra.program.model.listing.*;
import ghidra.util.data.DataTypeParser;
import java.io.File;
import java.nio.file.*;
import java.util.*;

public class FTM150CheckTypes extends GhidraScript {
    @Override public void run() throws Exception {
        String prog = currentProgram.getName().toUpperCase().contains("SUB") ? "sub" : "main";
        List<File> files = new ArrayList<>();
        for (String a : getScriptArgs()) {
            File f = new File(a);
            if (f.isDirectory()) { File[] fs = f.listFiles((d, n) -> n.endsWith(".tsv")); if (fs != null) files.addAll(Arrays.asList(fs)); }
            else files.add(f);
        }
        files.sort(Comparator.comparing(File::getName));
        DataTypeManager dtm = currentProgram.getDataTypeManager();
        DataTypeParser p = new DataTypeParser(dtm, BuiltInDataTypeManager.getDataTypeManager(), null,
                DataTypeParser.AllowedDataTypes.FIXED_LENGTH);
        int ok = 0, bad = 0;
        for (File f : files) {
            int ln = 0;
            for (String line : Files.readAllLines(f.toPath())) {
                ln++;
                String[] c = line.split("\t", -1);
                if (c.length < 7 || !c[0].equals(prog) || !c[2].equals("global") || c[4].isBlank()) continue;
                Address a = toAddr(c[1]);
                String where = f.getName() + ":" + ln + " " + c[1] + " " + c[3] + " [" + c[4] + "]";
                DataType want;
                try { want = p.parse(c[4].trim()); } catch (Exception e) { println("BADTYPE " + where + " " + e.getMessage()); bad++; continue; }
                Data d = getDataAt(a);
                Data in = currentProgram.getListing().getDataContaining(a);
                if (d != null && d.isDefined() && d.getDataType().isEquivalent(want)) { ok++; continue; }
                bad++;
                if (in != null && !in.getAddress().equals(a))
                    println("INSIDE  " + where + " -> in " + in.getAddress() + " " + in.getDataType().getDisplayName());
                else
                    println("DIFF    " + where + " -> " + (d == null || !d.isDefined() ? "undefined" : d.getDataType().getDisplayName()));
            }
        }
        println("FTM150CheckTypes: " + ok + " match, " + bad + " mismatches");
    }
}
