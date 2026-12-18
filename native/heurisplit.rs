#![no_std]
type Class = extern "C" fn(u32) -> i32;

unsafe fn contains(mut p: *const u16, group: u16, word: &[u16]) -> bool {
    p = p.add(1);
    while *p != 0 {
        let n = *p.add(1) as usize;
        if *p == group && n == word.len() && word.iter().enumerate().all(|(i,&c)| c == *p.add(2+i)) { return true; }
        p = p.add(2 + n);
    }
    false
}

unsafe fn citation_end(text: *const u16, n: usize, start: usize) -> usize {
    let t = |i: usize| *text.add(i);
    if start<2 || t(start)!=91 || t(start-1)!=32 || !matches!(t(start-2),46|33|63) { return 0; }
    let mut i=start+1;
    while i<n && i-start<=3 && (48..=57).contains(&t(i)) { i+=1; }
    if i>start+1 && i<n && t(i)==93 { i+1 } else { 0 }
}

/// # Safety
/// Supply a complete generated pack or null and n readable UTF-16 units.
#[no_mangle]
pub unsafe extern "C" fn hs_keep(p: *const u16, text: *const u16, n: u32, next: u32, cls: Class) -> i32 {
    if p.is_null() || next == 0 || next >= n { return 1; }
    let at = next as usize;
    let get = |i: usize| *text.add(i);
    let has = |i: usize, mask| cls(get(i) as u32) & mask != 0;
    if *p&1024!=0 && get(at-1)==63 && cls(get(at) as u32)&2!=0 &&
        (at==1 || cls(get(at-2) as u32)&1!=0) { return 0; }
    if get(at)==41 && matches!(get(at-1),33|63|46) { return 0; }
    if get(at-1)==63 {
        let mut i = at;
        while i<n as usize && i-at<32 && matches!(get(i),97..=122|65..=90|48..=57|95) { i+=1; }
        if i>at && i<n as usize && get(i)==61 { return 0; }
    }
    let mut end = at;
    while end > 0 && has(end-1, 1) {
        end -= 1;
        if matches!(get(end), 10|13|8232|8233) { return 1; }
    }
    if end == 0 || end == at { return 1; }
    if *p&512!=0 && citation_end(text,n as usize,at)>0 { return 0; }
    if *p&512!=0 && get(end-1)==93 && end>=4 && get(end-2)==46 && cls(get(end-3) as u32)&4!=0 &&
        (get(end-4)==91 || get(end-4)==32) && cls(get(at) as u32)&4!=0 { return 0; }
    if *p&2048!=0 && (get(end-1)==46 || get(end-1)==33 || get(end-1)==63) &&
        (get(at)==187 || get(at)==34) && (n as usize-at==1 || cls(get(at+1) as u32)&1!=0 || get(at+1)==46) { return 0; }
    let last = get(end-1);
    if last==46 && matches!(end,2|3) && matches!(get(0),48..=57) &&
        (end==2 || matches!(get(1),48..=57)) { return 0; }
    if last==41 && end>=3 && get(end-3)==40 && matches!(get(end-2),33|63) { return 0; }
    if end>=5 && ((last==41 && get(end-5)==40) || (last==93 && get(end-5)==91 && !has(at,4))) &&
        get(end-4)==46 && get(end-3)==46 && get(end-2)==46 { return 0; }
    if matches!(last,46|33|63|8230) {
        if *p&16!=0 && n-next>1 && get(at)==39 && get(at+1)==39 { return 0; }
        if ((*p&64!=0 && get(at)==8221) || (*p&128!=0 && get(at)==34))
            && (n-next==1 || has(at+1,1)) { return 0; }
    }
    let after = || {
        let mut len = 0;
        while len < 32 && at+len < n as usize && (has(at+len,18) ||
              (*p&2048!=0 && len==1 && get(at)==115 && matches!(get(at+len),39|8217))) { len += 1; }
        core::slice::from_raw_parts(text.add(at), len)
    };
    if matches!(last,33|63) { return (*p&512!=0 || !contains(p,6,after())) as i32; }
    if last != 46 {
        if matches!(last, 8221|8217|187|34|39|8220) && end >= 2 && matches!(get(end-2),33|63|1567) {
            let space = at+after().len();
            if *p&512!=0 && has(at,4) && space<n as usize && get(space)==32 {
                let mut stop = space+1;
                while stop<n as usize && stop-space<=32 && has(stop,18) { stop+=1; }
                if contains(p,6,core::slice::from_raw_parts(text.add(space+1),stop-space-1)) { return 0; }
            }
            return !contains(p,4,after()) as i32;
        }
        return 1;
    }
    if end >= 2 && has(end-2,8) { return !contains(p,5,after()) as i32; }
    let mut start = end-1;
    while start > 0 && (get(start-1)==46 || has(start-1,18)) {
        if end-start >= 16 { return 1; }
        start -= 1;
    }
    let word = core::slice::from_raw_parts(text.add(start), end-1-start);
    if word.is_empty() { return 1; }
    if contains(p,3,word) { return 0; }
    if contains(p,2,word) {
        let tail = after();
        if has(at,8) || (!tail.is_empty() && tail.iter().all(|&ch| matches!(ch,73|86|88|76|67|68|77))) { return 0; }
    }
    let mut cp = get(at) as u32;
    if cp >> 10 == 54 && next+1 < n && get(at+1) >> 10 == 55 {
        cp = 65536 + (cp-0xd800)*1024 + get(at+1) as u32 - 0xdc00;
    }
    if cls(cp) & (4 | (*p as i32 & 2)) == 0 { return 1; }
    if contains(p,1,word) { return 0; }
    if start > 0 && has(start-1,8) { return 1; }
    let initials = *p & 1 != 0 && word.len()%2 == 1 && word.iter().enumerate()
        .all(|(i,&c)| if i%2 == 0 { cls(c as u32) & 4 != 0 } else { c == 46 });
    !initials as i32
}

/// # Safety
/// Same buffer contract as hs_keep.
#[no_mangle]
pub unsafe extern "C" fn hs_suggest(p: *const u16, text: *const u16, n: u32, next: u32, cls: Class) -> i32 {
    let x = next as usize;
    let t = |i: usize| *text.add(i);
    if p.is_null() || x<2 || next>=n || t(x-1)!=32 { return 0; }
    if *p&512!=0 && t(x-2)==93 && cls(t(x) as u32)&4!=0 &&
        ((x>=4 && citation_end(text,n as usize,x-4)==x-1) || (x>=5 && citation_end(text,n as usize,x-5)==x-1) ||
        (x>=6 && citation_end(text,n as usize,x-6)==x-1)) { return 1; }
    let mut start = x;
    if *p&(2048|32)!=0 {
        while start<n as usize && start-x<3 && matches!(t(start),48..=57) { start+=1; }
        start = if start>x && start<(n-1) as usize && t(start)==32 { start+1 } else { x };
    }
    if *p&8192!=0 && n-next>=2 && matches!(t(x-2),46|33|63) &&
        matches!(t(x),8211|8212) && cls(t(x+1) as u32)&4!=0 { return 1; }
    if *p&2048!=0 && (t(x-2)==187 || t(x-2)==34) && x>=4 && cls(t(x-3) as u32)&1!=0 &&
        (t(x-4)==46 || t(x-4)==33 || t(x-4)==63) && cls(t(start) as u32)&4!=0 { return 1; }
    if *p&1024!=0 && (t(x-2)==46 || t(x-2)==33 || t(x-2)==63) && n as usize-x>=2 &&
        (t(x)==45 || t(x)==8211 || t(x)==8212) && cls(t(x+1) as u32)&4!=0 { return 1; }
    if *p&4096!=0 && t(x-2)==46 && x>=8 && t(x)>=97 && t(x)<=122 &&
        cls(t(x-3) as u32)&2!=0 && cls(t(x-4) as u32)&2!=0 && cls(t(x-5) as u32)&2!=0 && cls(t(x-6) as u32)&2!=0 && cls(t(x-7) as u32)&2!=0 && cls(t(x-8) as u32)&2!=0 { return 1; }
    if *p&32!=0 && (0xac00..=0xd7a3).contains(&t(start)) {
        if start!=x { return (x>=4 && contains(p,9,core::slice::from_raw_parts(text.add(x-4),3))) as i32; }
        for i in 1..=3 {
            if i<x && contains(p,7,core::slice::from_raw_parts(text.add(x-1-i),i)) {
                return (n-next<2 || !contains(p,8,core::slice::from_raw_parts(text.add(x),2))) as i32;
            }
        }
        return 0;
    }
    let c = t(x-2);
    if c==8230 && *p&8!=0 && cls(t(x) as u32)&4!=0 { return 1; }
    if !matches!(c,46|33|63|8230) { return 0; }
    if *p&16!=0 && n-next>=2 && t(x)==44 && t(x+1)==44 { return 1; }
    (*p&4!=0 && n-next>=3 && matches!(t(x),45|8211|8212) && t(x+1)==32 && cls(t(x+2) as u32)&4!=0) as i32
}

/// # Safety
/// Supply an intact pack, n UTF-16 units and count sorted, unique, in-range
/// starts. The writable starts buffer must not overlap either read-only input.
#[no_mangle]
pub unsafe extern "C" fn hs_compact(p: *const u16, t: *const u16, n: u32, starts: *mut u32, count: u32) -> u32 {
    if p.is_null() || count<2 || *p.add(1)!=10 { return count; }
    let marks = core::slice::from_raw_parts(p.add(3), *p.add(2) as usize);
    let text = core::slice::from_raw_parts(t, n as usize);
    let offsets = core::slice::from_raw_parts_mut(starts, count as usize);
    let (mut write,mut fresh,mut spoken) = (0,true,false);
    for i in 0..offsets.len() {
        let a=offsets[i] as usize;
        let b=offsets.get(i+1).copied().unwrap_or(n) as usize;
        let Some(span) = text.get(a..b) else { return 0; };
        let content=span.iter().any(|c| !marks.contains(c));
        if fresh || (spoken && content) { *offsets.get_unchecked_mut(write)=a as u32; write+=1; }
        let tail=span.iter().rev().copied().find(|c| !matches!(*c,32|9|160|8239));
        fresh=matches!(tail,Some(13|10|8232|8233));
        spoken=!fresh && (spoken || content);
    }
    write as u32
}
