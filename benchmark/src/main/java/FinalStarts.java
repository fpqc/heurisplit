import io.github.fpqc.heurisplit.Heurisplit;
import java.io.PrintWriter;
import java.util.Arrays;
import java.util.TreeSet;

/** Benchmark sets omit the implicit start at zero. */
final class FinalStarts {
    static int apply(Heurisplit rules, String text, TreeSet<Integer> starts, String tag, PrintWriter vectors) {
        if (starts.isEmpty()) return 0;
        int[] offsets = new int[starts.size()+1];
        int i = 1;
        for (int pos : starts) offsets[i++] = pos;
        String before = vectors == null ? null : Arrays.toString(offsets);
        int count = rules.compact(text, offsets);
        if (vectors != null) {
            vectors.println(tag+"\tC\t"+before+"\t"+Arrays.toString(Arrays.copyOf(offsets,count))+"\t"+text);
        }
        if (count < offsets.length) {
            starts.clear();
            for (int j=1; j<count; j++) starts.add(offsets[j]);
        }
        return offsets.length-count;
    }
}
