import com.ibm.icu.text.BreakIterator;
import io.github.fpqc.heurisplit.Heurisplit;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Read language and original paragraph, emit raw ICU and filtered UTF-16 starts. */
public final class Prose {
    public static void main(String[] args) throws IOException {
        var in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        var out = new BufferedWriter(new OutputStreamWriter(System.out, StandardCharsets.UTF_8));
        var filters = new HashMap<String, Heurisplit>();
        var iterators = new HashMap<String, BreakIterator>();
        for (String row; (row = in.readLine()) != null;) {
            int tab = row.indexOf('\t');
            var tag = row.substring(0, tab);
            var text = row.substring(tab+1);
            var hs = filters.computeIfAbsent(tag, Heurisplit::new);
            var it = iterators.computeIfAbsent(tag, k -> BreakIterator.getSentenceInstance(hs.getLocale()));
            var raw = new ArrayList<Integer>();
            var kept = new TreeSet<Integer>();
            it.setText(text);
            for (int i=it.next(); i>0 && i<text.length(); i=it.next()) {
                raw.add(i);
                if (hs.keep(text,i)) kept.add(i);
            }
            if (hs.getNeedsSuggestions()) {
                for (int i=text.indexOf(' '); i>=0; i=text.indexOf(' ',i+1))
                    if (hs.suggest(text,i+1)) kept.add(i+1);
            }
            FinalStarts.apply(hs,text,kept,tag,null);
            out.write(raw + "\t" + kept + "\n");
        }
        out.flush();
    }
}
