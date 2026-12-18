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

fn citation_end(t: Ptr, n: u32, start: u32) u32 {
    if (start < 2 or t[start] != 91 or t[start - 1] != 32 or
        (t[start - 2] != 46 and t[start - 2] != 33 and t[start - 2] != 63)) return 0;
    var i = start + 1;
    while (i < n and i - start <= 3 and t[i] >= 48 and t[i] <= 57) i += 1;
    return if (i > start + 1 and i < n and t[i] == 93) i + 1 else 0;
}

export fn hs_keep(pack: ?Ptr, t: Ptr, n: u32, next: u32, cls: Class) c_int {
    const p = pack orelse return 1;
    if (next == 0 or next >= n) return 1;
    if (p[0] & 1024 != 0 and t[next - 1] == 63 and cls(t[next]) & 2 != 0 and
        (next == 1 or cls(t[next - 2]) & 1 != 0)) return 0;
    if (t[next] == 41 and (t[next - 1] == 33 or t[next - 1] == 63 or t[next - 1] == 46)) return 0;
    if (t[next - 1] == 63) {
        var i = next;
        while (i < n and i - next < 32 and ((t[i] >= 97 and t[i] <= 122) or (t[i] >= 65 and t[i] <= 90) or
            (t[i] >= 48 and t[i] <= 57) or t[i] == 95)) : (i += 1)
        {}
        if (i > next and i < n and t[i] == 61) return 0;
    }
    var end = next;
    while (end > 0 and cls(t[end - 1]) & 1 != 0) {
        end -= 1;
        switch (t[end]) {
            10, 13, 8232, 8233 => return 1,
            else => {},
        }
    }
    if (end == 0 or end == next) return 1;
    if (t[end - 1] == 46 and (end == 2 or end == 3) and t[0] >= 48 and t[0] <= 57 and
        (end == 2 or (t[1] >= 48 and t[1] <= 57))) return 0;
    if (t[end - 1] == 41 and end >= 3 and t[end - 3] == 40 and (t[end - 2] == 33 or t[end - 2] == 63)) return 0;
    if (end >= 5 and ((t[end - 1] == 41 and t[end - 5] == 40) or (t[end - 1] == 93 and t[end - 5] == 91 and cls(t[next]) & 4 == 0)) and
        t[end - 4] == 46 and t[end - 3] == 46 and t[end - 2] == 46) return 0;
    if (p[0] & 512 != 0 and citation_end(t, n, next) > 0) return 0;
    if (p[0] & 512 != 0 and t[end - 1] == 93 and end >= 4 and t[end - 2] == 46 and cls(t[end - 3]) & 4 != 0 and
        (t[end - 4] == 91 or t[end - 4] == 32) and cls(t[next]) & 4 != 0) return 0;
    if (p[0] & 2048 != 0 and (t[end - 1] == 46 or t[end - 1] == 33 or t[end - 1] == 63) and
        (t[next] == 187 or t[next] == 34) and (n - next == 1 or cls(t[next + 1]) & 1 != 0 or t[next + 1] == 46)) return 0;
    const c0 = t[end - 1];
    if (c0 == 46 or c0 == 33 or c0 == 63 or c0 == 8230) {
        if (p[0] & 16 != 0 and n - next > 1 and t[next] == 39 and t[next + 1] == 39) return 0;
        if (((p[0] & 64 != 0 and t[next] == 8221) or (p[0] & 128 != 0 and t[next] == 34)) and (n - next == 1 or cls(t[next + 1]) & 1 != 0)) return 0;
    }
    var stop = next;
    var roman = true;
    while (stop < n and stop - next < 32 and (cls(t[stop]) & 18 != 0 or
        (p[0] & 2048 != 0 and stop - next == 1 and t[next] == 115 and (t[stop] == 39 or t[stop] == 8217)))) : (stop += 1)
    {
        switch (t[stop]) {
            'I', 'V', 'X', 'L', 'C', 'D', 'M' => {},
            else => roman = false,
        }
    }
    const after = t[next..stop];
    switch (t[end - 1]) {
        '!', '?' => return @intFromBool(p[0] & 512 != 0 or !has(p, 6, after)),
        8221, 8217, 187, 34, 39, 8220 => {
            if (end >= 2) switch (t[end - 2]) {
                '!', '?', 1567 => {
                    if (p[0] & 512 != 0 and cls(t[next]) & 4 != 0 and stop < n and t[stop] == 32) {
                        var tail = stop + 1;
                        while (tail < n and tail - stop <= 32 and cls(t[tail]) & 18 != 0) : (tail += 1) {}
                        if (has(p, 6, t[stop + 1 .. tail])) return 0;
                    }
                    return @intFromBool(!has(p, 4, after));
                },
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

export fn hs_suggest(pack: ?Ptr, t: Ptr, n: u32, x: u32, cls: Class) c_int {
    const p = pack orelse return 0;
    if (x < 2 or x >= n or t[x - 1] != 32) return 0;
    if (p[0] & 512 != 0 and t[x - 2] == 93 and cls(t[x]) & 4 != 0 and
        ((x >= 4 and citation_end(t, n, x - 4) == x - 1) or (x >= 5 and citation_end(t, n, x - 5) == x - 1) or
            (x >= 6 and citation_end(t, n, x - 6) == x - 1))) return 1;
    var start = x;
    if (p[0] & (2048 | 32) != 0) {
        while (start < n and start - x < 3 and t[start] >= 48 and t[start] <= 57) : (start += 1) {}
        start = if (start > x and start < n - 1 and t[start] == 32) start + 1 else x;
    }
    if (p[0] & 8192 != 0 and n - x >= 2 and (t[x - 2] == 46 or t[x - 2] == 33 or t[x - 2] == 63) and
        (t[x] == 8211 or t[x] == 8212) and cls(t[x + 1]) & 4 != 0) return 1;
    if (p[0] & 2048 != 0 and (t[x - 2] == 187 or t[x - 2] == 34) and x >= 4 and cls(t[x - 3]) & 1 != 0 and
        (t[x - 4] == 46 or t[x - 4] == 33 or t[x - 4] == 63) and cls(t[start]) & 4 != 0) return 1;
    if (p[0] & 1024 != 0 and (t[x - 2] == 46 or t[x - 2] == 33 or t[x - 2] == 63) and n - x >= 2 and
        (t[x] == 45 or t[x] == 8211 or t[x] == 8212) and cls(t[x + 1]) & 4 != 0) return 1;
    if (p[0] & 4096 != 0 and t[x - 2] == 46 and x >= 8 and t[x] >= 97 and t[x] <= 122 and
        cls(t[x - 3]) & 2 != 0 and cls(t[x - 4]) & 2 != 0 and cls(t[x - 5]) & 2 != 0 and cls(t[x - 6]) & 2 != 0 and cls(t[x - 7]) & 2 != 0 and cls(t[x - 8]) & 2 != 0) return 1;
    if (p[0] & 32 != 0 and t[start] >= 0xac00 and t[start] <= 0xd7a3) {
        if (start != x) return @intFromBool(x >= 4 and has(p, 9, t[x - 4 .. x - 1]));
        for (1..4) |i| {
            if (i < x and has(p, 7, t[x - 1 - i .. x - 1])) return @intFromBool(n - x < 2 or !has(p, 8, t[x .. x + 2]));
        }
        return 0;
    }
    const c = t[x - 2];
    if (c == 8230 and p[0] & 8 != 0 and cls(t[x]) & 4 != 0) return 1;
    if (c != 46 and c != 33 and c != 63 and c != 8230) return 0;
    if (p[0] & 16 != 0 and n - x >= 2 and t[x] == 44 and t[x + 1] == 44) return 1;
    return @intFromBool(p[0] & 4 != 0 and n - x >= 3 and (t[x] == 45 or t[x] == 8211 or t[x] == 8212) and t[x + 1] == 32 and cls(t[x + 2]) & 4 != 0);
}

export fn hs_compact(pack: ?Ptr, t: Ptr, n: u32, starts: [*]u32, count: u32) u32 {
    const p = pack orelse return count;
    if (count < 2 or p[1] != 10) return count;
    var write: u32 = 0;
    var fresh = true;
    var spoken = false;
    for (0..count) |i| {
        const a = starts[i];
        var b = if (i + 1 < count) starts[i + 1] else n;
        var content = false;
        for (t[a..b]) |ch| {
            var k: usize = 0;
            while (k < p[2] and ch != p[3 + k]) : (k += 1) {}
            if (k == p[2]) {
                content = true;
                break;
            }
        }
        if (fresh or (spoken and content)) {
            starts[write] = a;
            write += 1;
        }
        while (b > a and (t[b - 1] == 32 or t[b - 1] == 9 or t[b - 1] == 160 or t[b - 1] == 8239)) b -= 1;
        fresh = b > a and (t[b - 1] == 13 or t[b - 1] == 10 or t[b - 1] == 8232 or t[b - 1] == 8233);
        spoken = !fresh and (spoken or content);
    }
    return write;
}
