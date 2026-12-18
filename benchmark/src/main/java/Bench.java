import com.ibm.icu.text.BreakIterator;
import io.github.fpqc.heurisplit.Heurisplit;
import java.nio.file.*;
import java.util.*;
import java.io.*;

public final class Bench {
    static final class Score {
        long extra, missed;
        void record(Set<Integer> predicted, Set<Integer> expected) {
            for (int point : predicted) if (!expected.contains(point)) extra++;
            for (int point : expected) if (!predicted.contains(point)) missed++;
        }
        long tenths() { return 10 * extra + 3 * missed; }
        public String toString() { return extra + "/" + missed + "/" + (tenths()/10.0); }
    }

    static void run(Path path, String tag, String mode, PrintWriter vectors) throws Exception {
        var filter = new Heurisplit(tag);
        var icu = BreakIterator.getSentenceInstance(Boolean.getBoolean("plain") ? Locale.forLanguageTag(tag) : filter.getLocale());
        var baseline = new Score();
        var result = new Score();
        int rows = 0, gold = 0;
        for (String line : Files.readAllLines(path)) {
            if (line.isBlank()) continue;
            String[] sentences = mode.equals("challenge") ? line.split("\t",2)[1].split("\\|") : line.split("\t");
            var text = String.join(" ", sentences);
            var expected = new TreeSet<Integer>();
            int offset = 0;
            for (var sentence : sentences) {
                if (offset > 0) expected.add(offset);
                offset += sentence.length() + 1;
            }
            var proposed = new TreeSet<Integer>();
            var kept = new TreeSet<Integer>();
            icu.setText(text);
            for (int pos = icu.next(); pos > 0 && pos < text.length(); pos = icu.next()) {
                proposed.add(pos);
                if (filter.keep(text, pos)) kept.add(pos);
            }
            if (Boolean.getBoolean("audit")) {
                System.err.println(tag+"\t"+expected+"\t"+proposed+"\t"+kept+"\t"+text);
            }
            if (Boolean.getBoolean("missed")) {
                for (int pos : expected) if (!kept.contains(pos)) {
                    String before = text.substring(0,pos).stripTrailing();
                    String token = before.substring(before.lastIndexOf(" ")+1);
                    System.err.println(tag+"\t"+(kept.contains(pos) ? "+" : "-")+"\t"+token+"\t"+text.substring(pos).split(" ",2)[0]);
                }
            }
            if (vectors != null) {
                var points = new TreeSet<>(proposed);
                if (mode.equals("fixtures")) {
                    for (int i=1; i<text.length(); i++) if (text.charAt(i-1)==' ') points.add(i);
                }
                for (int pos: points) vectors.println(tag+"\t"+pos+"\t"+(filter.keep(text,pos)?1:0)+"\t"+text);
            }
            if (mode.equals("fixtures") && (!expected.equals(kept) || !Heurisplit.supports(tag)))
                throw new AssertionError(tag+" "+line+" expected "+expected+" found "+kept);
            if (Boolean.getBoolean("errors") && !expected.equals(kept))
                System.err.println(tag+" "+(rows+1)+" "+expected+" "+kept+" "+text);
            rows++;
            gold += expected.size();
            baseline.record(proposed, expected);
            result.record(kept, expected);
        }
        if (rows == 0) throw new AssertionError(path);
        System.out.println(tag+" "+rows+" "+gold+" "+baseline+" "+result);
        if (!Heurisplit.supports(tag) || result.tenths() > baseline.tenths()) failures.add(tag);
    }

    static final List<String> failures = new ArrayList<>();

    public static void main(String[] args) throws Exception {
        String file = System.getProperty("vectors");
        try (var out = file == null ? null : new PrintWriter(Files.newBufferedWriter(Path.of(file)))) {
            if ("challenge".equals(args[0])) {
                run(Path.of(args[1]), "en", args[0], out);
                if (!failures.isEmpty()) throw new AssertionError(failures);
                return;
            }
            if (!Set.of("fixtures","score").contains(args[0])) throw new IllegalArgumentException();
            int total = 0;
            try (var stream = Files.list(Path.of(args[1]))) {
                for (var path : stream.sorted().toList()) {
                    var name = path.getFileName().toString();
                    if (!name.endsWith(".txt")) continue;
                    String tag = name.substring(0, name.length()-4);
                    if (args.length == 2 || Arrays.asList(args).subList(2,args.length).contains(tag)) {
                        run(path, tag, args[0], out);
                        total++;
                    }
                }
            }
            if (!failures.isEmpty()) throw new AssertionError(failures);
            if (total == 0 || (args.length > 2 && total != args.length-2)) throw new AssertionError("Missing input");
        }
    }
}
