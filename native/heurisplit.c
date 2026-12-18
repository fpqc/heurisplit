#include "heurisplit.h"
typedef uint16_t U;
typedef uint32_t I;

static int has(const U *p, I group, const U *word, I length) {
    for (++p; *p; p += 2+p[1]) {
        if (*p != group || length != p[1]) continue;
        I i = 0;
        while (i < length && word[i] == p[i+2]) ++i;
        if (i == length) return 1;
    }
    return 0;
}

int hs_keep(const U *p, const U *t, I n, I next, hs_class cls) {
    if (!p || !next || next >= n) return 1;
    I end = next;
    while (end && (cls(t[end-1]) & 1)) {
        switch (t[--end]) {
            case 10: case 13: case 8232: case 8233: return 1;
        }
    }
    if (!end || end == next) return 1;
    U last = t[end-1];
    if (last==46 || last==33 || last==63 || last==8230) {
        if ((*p&16) && n-next>1 && t[next]==39 && t[next+1]==39) return 0;
        if ((((*p&64) && t[next]==8221) || ((*p&128) && t[next]==34))
            && (n-next==1 || (cls(t[next+1])&1))) return 0;
    }
    I len = 0;
    int roman = 1;
    while (len < 32 && len < n-next && (cls(t[next+len]) & 18)) {
        switch (t[next+len++]) {
            case 'I': case 'V': case 'X': case 'L': case 'C': case 'D': case 'M': break;
            default: roman = 0;
        }
    }
    if (last=='!' || last=='?') return !has(p,6,t+next,len);
    if (last != '.') {
        switch (last) {
            case 8221: case 8217: case 187: case 34: case 39: case 8220:
                if (end >= 2 && (t[end-2]=='!' || t[end-2]=='?' || t[end-2]==1567))
                    return !has(p,4,t+next,len);
        }
        return 1;
    }
    if (end>=2 && (cls(t[end-2]) & 8)) return !has(p,5,t+next,len);
    I start = end-1;
    while (start && (t[start-1]=='.' || (cls(t[start-1]) & 18))) {
        if (end-start >= 16) return 1;
        --start;
    }
    I size = end-1-start;
    if (!size) return 1;
    if (has(p,3,t+start,size)) return 0;
    if (((cls(t[next]) & 8) || (len && roman)) && has(p,2,t+start,size)) return 0;
    I cp = t[next];
    if (cp>=0xd800 && cp<=0xdbff && next+1<n && (t[next+1]>>10)==55)
        cp = 65536 + (cp-0xd800)*1024 + t[next+1]-0xdc00;
    if (!(cls(cp) & (4 | (*p & 2)))) return 1;
    if (has(p,1,t+start,size)) return 0;
    if (start && (cls(t[start-1]) & 8)) return 1;
    if (!(*p & 1) || !(size & 1)) return 1;
    for (I i=0; i<size; i++)
        if (i%2 ? t[start+i]!='.' : !(cls(t[start+i]) & 4)) return 1;
    return 0;
}

int hs_suggest(const U *p, const U *t, I n, I x, hs_class cls) {
    if (!p || x<2 || x>=n || t[x-1]!=32) return 0;
    if ((*p&32) && t[x]>=0xac00 && t[x]<=0xd7a3 && !(t[x]==0xd574 && n-x>1 && t[x+1]==0xb3c4)) {
        for (I i=1; i<=3 && i<x; i++)
            if (has(p,7,t+x-1-i,i)) return 1;
        return 0;
    }
    U c=t[x-2];
    if (c==8230 && (*p&8) && (cls(t[x])&4)) return 1;
    if (c!='.' && c!='!' && c!='?' && c!=8230) return 0;
    if ((*p&16) && n-x>=2 && t[x]==44 && t[x+1]==44) return 1;
    return (*p&4) && n-x>=3 && (t[x]==45 || t[x]==8211 || t[x]==8212)
        && t[x+1]==32 && (cls(t[x+2])&4);
}
