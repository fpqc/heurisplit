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

citation_end :: proc "contextless" (t: [^]u16, n, start: u32) -> u32 {
    if start<2 || t[start]!=91 || t[start-1]!=32 ||
        (t[start-2]!=46 && t[start-2]!=33 && t[start-2]!=63) { return 0 }
    i := start+1
    for i<n && i-start<=3 && t[i]>=48 && t[i]<=57 { i+=1 }
    if i>start+1 && i<n && t[i]==93 { return i+1 }
    return 0
}

@(export)
hs_keep :: proc "c" (p, t: [^]u16, n, next: u32, cls: Class) -> i32 {
    if p == nil || next == 0 || next >= n { return 1 }
    if p[0]&1024!=0 && t[next-1]==63 && cls(u32(t[next]))&2!=0 &&
        (next==1 || cls(u32(t[next-2]))&1!=0) { return 0 }
    if t[next]==41 && (t[next-1]==33 || t[next-1]==63 || t[next-1]==46) { return 0 }
    if t[next-1]==63 {
        i := next
        for i<n && i-next<32 && ((t[i]>=97 && t[i]<=122) || (t[i]>=65 && t[i]<=90) ||
            (t[i]>=48 && t[i]<=57) || t[i]==95) { i+=1 }
        if i>next && i<n && t[i]==61 { return 0 }
    }
    end := next
    for end > 0 && cls(u32(t[end-1])) & 1 != 0 {
        end -= 1
        switch t[end] {
        case 10,13,8232,8233: return 1
        }
    }
    if end == 0 || end == next { return 1 }
    if p[0]&512!=0 && citation_end(t,n,next)>0 { return 0 }
    if p[0]&512!=0 && t[end-1]==93 && end>=4 && t[end-2]==46 && cls(u32(t[end-3]))&4!=0 &&
        (t[end-4]==91 || t[end-4]==32) && cls(u32(t[next]))&4!=0 { return 0 }
    if p[0]&2048!=0 && (t[end-1]==46 || t[end-1]==33 || t[end-1]==63) &&
        (t[next]==187 || t[next]==34) && (n-next==1 || cls(u32(t[next+1]))&1!=0 || t[next+1]==46) { return 0 }
    c0 := t[end-1]
    if c0==46 && (end==2 || end==3) && t[0]>=48 && t[0]<=57 &&
        (end==2 || (t[1]>=48 && t[1]<=57)) { return 0 }
    if c0==41 && end>=3 && t[end-3]==40 && (t[end-2]==33 || t[end-2]==63) { return 0 }
    if end>=5 && ((c0==41 && t[end-5]==40) || (c0==93 && t[end-5]==91 && cls(u32(t[next]))&4==0)) &&
        t[end-4]==46 && t[end-3]==46 && t[end-2]==46 { return 0 }
    if c0==46 || c0==33 || c0==63 || c0==8230 {
        if p[0]&16!=0 && n-next>1 && t[next]==39 && t[next+1]==39 { return 0 }
        if ((p[0]&64!=0 && t[next]==8221) || (p[0]&128!=0 && t[next]==34)) && (n-next==1 || cls(u32(t[next+1]))&1!=0) { return 0 }
    }
    stop := next
    roman := true
    for stop < n && stop-next < 32 && (cls(u32(t[stop])) & 18 != 0 ||
        (p[0]&2048!=0 && stop-next==1 && t[next]==115 && (t[stop]==39 || t[stop]==8217))) {
        switch t[stop] {
        case 'I','V','X','L','C','D','M':
        case: roman = false
        }
        stop += 1
    }
    after := t[next:stop]
    switch t[end-1] {
    case '!', '?': return i32(p[0]&512!=0 || !has(p,6,after))
    case 8221,8217,187,34,39,8220:
        if end >= 2 {
            switch t[end-2] {
            case '!', '?', 1567:
                if p[0]&512!=0 && cls(u32(t[next]))&4!=0 && stop<n && t[stop]==32 {
                    tail := stop+1
                    for tail<n && tail-stop<=32 && cls(u32(t[tail]))&18!=0 { tail+=1 }
                    if has(p,6,t[stop+1:tail]) { return 0 }
                }
                return i32(!has(p,4,after))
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
    if p[0]&512!=0 && t[x-2]==93 && cls(u32(t[x]))&4!=0 &&
        ((x>=4 && citation_end(t,n,x-4)==x-1) || (x>=5 && citation_end(t,n,x-5)==x-1) ||
        (x>=6 && citation_end(t,n,x-6)==x-1)) { return 1 }
    start := x
    if p[0]&(2048|32)!=0 {
        for start<n && start-x<3 && t[start]>=48 && t[start]<=57 { start+=1 }
        if start>x && start<n-1 && t[start]==32 { start+=1 } else { start=x }
    }
    if p[0]&8192!=0 && n-x>=2 && (t[x-2]==46 || t[x-2]==33 || t[x-2]==63) &&
        (t[x]==8211 || t[x]==8212) && cls(u32(t[x+1]))&4!=0 { return 1 }
    if p[0]&2048!=0 && (t[x-2]==187 || t[x-2]==34) && x>=4 && cls(u32(t[x-3]))&1!=0 &&
        (t[x-4]==46 || t[x-4]==33 || t[x-4]==63) && cls(u32(t[start]))&4!=0 { return 1 }
    if p[0]&1024!=0 && (t[x-2]==46 || t[x-2]==33 || t[x-2]==63) && n-x>=2 &&
        (t[x]==45 || t[x]==8211 || t[x]==8212) && cls(u32(t[x+1]))&4!=0 { return 1 }
    if p[0]&4096!=0 && t[x-2]==46 && x>=8 && t[x]>=97 && t[x]<=122 &&
        cls(u32(t[x-3]))&2!=0 && cls(u32(t[x-4]))&2!=0 && cls(u32(t[x-5]))&2!=0 && cls(u32(t[x-6]))&2!=0 && cls(u32(t[x-7]))&2!=0 && cls(u32(t[x-8]))&2!=0 { return 1 }
    if p[0]&32!=0 && t[start]>=0xac00 && t[start]<=0xd7a3 {
        if start!=x { return i32(x>=4 && has(p,9,t[x-4:x-1])) }
        for i: u32 = 1; i <= 3 && i<x; i += 1 {
            if has(p,7,t[x-1-i:x-1]) { return i32(n-x<2 || !has(p,8,t[x:x+2])) }
        }
        return 0
    }
    c := t[x-2]
    if c==8230 && p[0]&8!=0 && cls(u32(t[x]))&4!=0 { return 1 }
    if c!=46 && c!=33 && c!=63 && c!=8230 { return 0 }
    if p[0]&16!=0 && n-x>=2 && t[x]==44 && t[x+1]==44 { return 1 }
    return i32(p[0]&4!=0 && n-x>=3 && (t[x]==45 || t[x]==8211 || t[x]==8212) && t[x+1]==32 && cls(u32(t[x+2]))&4!=0)
}

@(export)
hs_compact :: proc "c" (p, t: [^]u16, n: u32, starts: [^]u32, count: u32) -> u32 {
    if p==nil || count<2 || p[1]!=10 { return count }
    write: u32 = 0
    fresh, spoken := true, false
    for i: u32 = 0; i<count; i+=1 {
        a := starts[i]
        b := n
        if i+1<count { b=starts[i+1] }
        content := false
        for ch in t[a:b] {
            k := 0
            for k<int(p[2]) && ch!=p[3+k] { k+=1 }
            if k==int(p[2]) { content=true; break }
        }
        if fresh || (spoken && content) { starts[write]=a; write+=1 }
        for b>a && (t[b-1]==32 || t[b-1]==9 || t[b-1]==160 || t[b-1]==8239) { b-=1 }
        fresh=b>a && (t[b-1]==13 || t[b-1]==10 || t[b-1]==8232 || t[b-1]==8233)
        spoken=!fresh && (spoken || content)
    }
    return write
}
