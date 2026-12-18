use std::io::{self, BufRead};

// Segment original paragraphs. Only whitespace may be dropped between returned slices.
fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let (tag, text) = line.split_once('\t').unwrap();
        let mut starts = Vec::new();
        let mut prev = 0;
        let mut utf16 = 0;
        for part in sentencex::segment(tag, text) {
            let span = part.trim();
            if span.is_empty() {
                continue;
            }
            let at = span.as_ptr() as usize - text.as_ptr() as usize;
            assert!(text[prev..at].trim().is_empty(), "{tag}: missing text at {prev}");
            utf16 += text[prev..at].encode_utf16().count();
            if at > 0 {
                starts.push(utf16);
            }
            prev = at + span.len();
            utf16 += span.encode_utf16().count();
        }
        assert!(text[prev..].trim().is_empty(), "{tag}: trailing loss");
        println!("{starts:?}");
    }
}
