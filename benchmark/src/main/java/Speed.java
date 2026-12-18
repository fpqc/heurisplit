import com.ibm.icu.text.BreakIterator;
import io.github.fpqc.heurisplit.Heurisplit;
import java.nio.file.*;
import java.util.*;

/** Warm CPU workload. Exclude file access, printing and iterator construction. */
public final class Speed {
    record Sample(Heurisplit rules, BreakIterator icu, String text) {}
    static volatile long sink;

    static long run(List<Sample> samples, boolean filter, int repeats) {
        long sum = 0, start = System.nanoTime();
        for (int j=0; j<repeats; j++) for (Sample sample : samples) {
            var text = sample.text;
            var it = sample.icu;
            it.setText(text);
            for (int pos=it.next(); pos>0 && pos<text.length(); pos=it.next()) {
                if (!filter || sample.rules.keep(text,pos)) sum += pos;
            }
            if (filter && sample.rules.getNeedsSuggestions()) {
                for (int pos=text.indexOf(' '); pos>=0; pos=text.indexOf(' ',pos+1))
                    if (sample.rules.suggest(text,pos+1)) sum += pos+1;
            }
        }
        sink = sum;
        return System.nanoTime()-start;
    }

    public static void main(String[] args) throws Exception {
        for (var group : args) {
            var samples = new ArrayList<Sample>();
            long chars = 0;
            try (var files = Files.list(Path.of(System.getProperty("samples","build/test")))) {
                for (var path : files.sorted().toList()) {
                    String tag = path.getFileName().toString().split("[.]")[0];
                    if (!group.equals("all") && !group.equals(tag)) continue;
                    var rules = new Heurisplit(tag);
                    var icu = BreakIterator.getSentenceInstance(rules.getLocale());
                    for (var row : Files.readAllLines(path)) {
                        samples.add(new Sample(rules,icu,row.replace('\t',' ')));
                        chars += row.length();
                    }
                }
            }
            int repeats = Math.max(1,(int)(1_000_000/chars));
            long[][] times = new long[2][9];
            for (int i=-5;i<9;i++) for (int j=0;j<2;j++) {
                int side = (i+j)&1;
                long ns = run(samples,side==1,repeats);
                if (i>=0) times[side][i] = ns;
            }
            for (var series : times) Arrays.sort(series);
            double base = times[0][4]/(double)(chars*repeats);
            double both = times[1][4]/(double)(chars*repeats);
            System.out.printf(Locale.ROOT,"%s %d units, %.2f -> %.2f ms/M, %+.1f%%, %.1f M/s%n",
                    group,chars,base,both,100*(both/base-1),1000/both);
        }
    }
}
