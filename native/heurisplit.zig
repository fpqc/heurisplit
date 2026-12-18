const Ptr = [*]const u16;
const Class = *const fn (u32) callconv(.c) c_int;

fn has(pack: Ptr, group: u16, word: []const u16) bool {
    var i: usize = 1;
    while (pack[i] != 0) : (i += 2 + pack[i + 1]) {
        if (pack[i] != group or pack[i + 1] != word.len) continue;
        for (word, 0..) |c, j| {
            if (pack[i + 2 + j] != c) break;
        } else return true;
    }
    return false;
}

export fn hs_keep(pack: ?Ptr, t: Ptr, n: u32, next: u32, cls: Class) c_int {
    const p = pack orelse return 1;
    if (next == 0 or next >= n) return 1;
    var end = next;
    while (end > 0 and cls(t[end - 1]) & 1 != 0) {
        end -= 1;
        switch (t[end]) {
            10, 13, 8232, 8233 => return 1,
            else => {},
        }
    }
    if (end == 0 or end == next) return 1;
    var stop = next;
    var roman = true;
    while (stop < n and stop - next < 32 and cls(t[stop]) & 18 != 0) : (stop += 1) {
        switch (t[stop]) {
            'I', 'V', 'X', 'L', 'C', 'D', 'M' => {},
            else => roman = false,
        }
    }
    const after = t[next..stop];
    switch (t[end - 1]) {
        '!', '?' => return @intFromBool(!has(p, 6, after)),
        8221, 8217, 187, 34, 39, 8220 => {
            if (end >= 2) switch (t[end - 2]) {
                '!', '?', 1567 => return @intFromBool(!has(p, 4, after)),
                else => {},
            };
            return 1;
        },
        '.' => {},
        else => return 1,
    }
    if (end >= 2 and cls(t[end - 2]) & 8 != 0) return @intFromBool(!has(p, 5, after));
    var start = end - 1;
    while (start > 0 and (t[start - 1] == '.' or cls(t[start - 1]) & 18 != 0)) {
        if (end - start >= 16) return 1;
        start -= 1;
    }
    const word = t[start .. end - 1];
    if (word.len == 0) return 1;
    if (has(p, 3, word)) return 0;
    if ((cls(t[next]) & 8 != 0 or (roman and stop > next)) and has(p, 2, word)) return 0;
    var cp: u32 = t[next];
    if (cp >> 10 == 54 and next + 1 < n and t[next + 1] >> 10 == 55)
        cp = 65536 + (cp - 0xd800) * 1024 + t[next + 1] - 0xdc00;
    if (cls(cp) & (4 | @as(c_int, p[0] & 2)) == 0) return 1;
    if (has(p, 1, word)) return 0;
    if (start > 0 and cls(t[start - 1]) & 8 != 0) return 1;
    if (p[0] & 1 == 0 or word.len % 2 == 0) return 1;
    for (word, 0..) |c, i| {
        if (if (i % 2 == 0) cls(c) & 4 == 0 else c != '.') return 1;
    }
    return 0;
}
