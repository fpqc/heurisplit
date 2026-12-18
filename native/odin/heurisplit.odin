package heurisplit

Class :: #type proc "c" (u32) -> i32

has :: proc "contextless" (p: [^]u16, group: u16, word: []u16) -> bool {
    for i := 1; p[i] != 0; i += 2 + int(p[i+1]) {
        if p[i] != group || len(word) != int(p[i+1]) { continue }
        match := true
        for c, j in word {
            if c != p[i+2+j] { match = false; break }
        }
        if match { return true }
    }
    return false
}

@(export)
hs_keep :: proc "c" (p, t: [^]u16, n, next: u32, cls: Class) -> i32 {
    if p == nil || next == 0 || next >= n { return 1 }
    end := next
    for end > 0 && cls(u32(t[end-1])) & 1 != 0 {
        end -= 1
        switch t[end] {
        case 10,13,8232,8233: return 1
        }
    }
    if end == 0 || end == next { return 1 }
    c0 := t[end-1]
    if c0==46 || c0==33 || c0==63 || c0==8230 {
        if p[0]&16!=0 && n-next>1 && t[next]==39 && t[next+1]==39 { return 0 }
        if ((p[0]&64!=0 && t[next]==8221) || (p[0]&128!=0 && t[next]==34)) && (n-next==1 || cls(u32(t[next+1]))&1!=0) { return 0 }
    }
    stop := next
    roman := true
    for stop < n && stop-next < 32 && cls(u32(t[stop])) & 18 != 0 {
        switch t[stop] {
        case 'I','V','X','L','C','D','M':
        case: roman = false
        }
        stop += 1
    }
    after := t[next:stop]
    switch t[end-1] {
    case '!', '?': return i32(!has(p,6,after))
    case 8221,8217,187,34,39,8220:
        if end >= 2 {
            switch t[end-2] {
            case '!', '?', 1567: return i32(!has(p,4,after))
            }
        }
        return 1
    case '.':
    case: return 1
    }
    if end >= 2 && cls(u32(t[end-2])) & 8 != 0 { return i32(!has(p,5,after)) }
    start := end-1
    for start > 0 && (t[start-1] == '.' || cls(u32(t[start-1])) & 18 != 0) {
        if end-start >= 16 { return 1 }
        start -= 1
    }
    word := t[start:end-1]
    if len(word) == 0 { return 1 }
    if has(p,3,word) { return 0 }
    if (cls(u32(t[next])) & 8 != 0 || (roman && stop>next)) && has(p,2,word) { return 0 }
    cp := u32(t[next])
    if cp>>10 == 54 && next+1<n && t[next+1]>>10 == 55 {
        cp = 65536 + (cp-0xd800)*1024 + u32(t[next+1])-0xdc00
    }
    if cls(cp) & (4 | i32(p[0]&2)) == 0 { return 1 }
    if has(p,1,word) { return 0 }
    if start>0 && cls(u32(t[start-1])) & 8 != 0 { return 1 }
    if p[0]&1 == 0 || len(word)%2 == 0 { return 1 }
    for c,i in word {
        if i%2 == 0 {
            if cls(u32(c))&4 == 0 { return 1 }
        } else if c != '.' { return 1 }
    }
    return 0
}

@(export)
hs_suggest :: proc "c" (p, t: [^]u16, n, x: u32, cls: Class) -> i32 {
    if p == nil || x<2 || x>=n || t[x-1]!=32 { return 0 }
    if p[0]&32!=0 && t[x]>=0xac00 && t[x]<=0xd7a3 && !(t[x]==0xd574 && n-x>1 && t[x+1]==0xb3c4) {
        for i: u32 = 1; i <= 3 && i<x; i += 1 {
            if has(p,7,t[x-1-i:x-1]) { return 1 }
        }
        return 0
    }
    c := t[x-2]
    if c==8230 && p[0]&8!=0 && cls(u32(t[x]))&4!=0 { return 1 }
    if c!=46 && c!=33 && c!=63 && c!=8230 { return 0 }
    if p[0]&16!=0 && n-x>=2 && t[x]==44 && t[x+1]==44 { return 1 }
    return i32(p[0]&4!=0 && n-x>=3 && (t[x]==45 || t[x]==8211 || t[x]==8212) && t[x+1]==32 && cls(u32(t[x+2]))&4!=0)
}
