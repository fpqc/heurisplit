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

/// # Safety
/// Supply a complete generated pack or null and n readable UTF-16 units.
#[no_mangle]
pub unsafe extern "C" fn hs_keep(p: *const u16, text: *const u16, n: u32, next: u32, cls: Class) -> i32 {
    if p.is_null() || next == 0 || next >= n { return 1; }
    let at = next as usize;
    let get = |i: usize| *text.add(i);
    let has = |i: usize, mask| cls(get(i) as u32) & mask != 0;
    let mut end = at;
    while end > 0 && has(end-1, 1) {
        end -= 1;
        if matches!(get(end), 10|13|8232|8233) { return 1; }
    }
    if end == 0 || end == at { return 1; }
    let last = get(end-1);
    let after = || {
        let mut len = 0;
        while len < 32 && at+len < n as usize && has(at+len,18) { len += 1; }
        core::slice::from_raw_parts(text.add(at), len)
    };
    if matches!(last,33|63) { return !contains(p,6,after()) as i32; }
    if last != 46 {
        if matches!(last, 8221|8217|187|34|39|8220) && end >= 2 && matches!(get(end-2),33|63|1567) {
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
