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

static I citation_end(const U *t, I n, I start) {
    if (start < 2 || t[start]!=91 || t[start-1]!=32 ||
        (t[start-2]!=46 && t[start-2]!=33 && t[start-2]!=63)) return 0;
    I i=start+1;
    while (i<n && i-start<=3 && t[i]>=48 && t[i]<=57) ++i;
    return i>start+1 && i<n && t[i]==93 ? i+1 : 0;
}

int hs_keep(const U *p, const U *t, I n, I next, hs_class cls) {
    if (!p || !next || next >= n) return 1;
    if ((p[0] & 1024) != 0 && t[next-1]==63 && (cls(t[next]) & 2) != 0 &&
        (next==1 || (cls(t[next-2]) & 1) != 0)) return 0;
    if (t[next]==')' && (t[next-1]=='!' || t[next-1]=='?' || t[next-1]=='.')) return 0;
    if (t[next-1]=='?') {
        I i = next;
        while (i<n && i-next<32 && ((t[i]>='a' && t[i]<='z') || (t[i]>='A' && t[i]<='Z') ||
               (t[i]>='0' && t[i]<='9') || t[i]=='_')) ++i;
        if (i>next && i<n && t[i]=='=') return 0;
    }
    I end = next;
    while (end && (cls(t[end-1]) & 1)) {
        switch (t[--end]) {
            case 10: case 13: case 8232: case 8233: return 1;
        }
    }
    if (!end || end == next) return 1;
    if ((p[0] & 512) != 0 && citation_end(t,n,next)>0) return 0;
    if ((p[0] & 512) != 0 && t[end-1]==93 && end>=4 && t[end-2]==46 && (cls(t[end-3]) & 4) != 0 &&
        (t[end-4]==91 || t[end-4]==32) && (cls(t[next]) & 4) != 0) return 0;
    if ((p[0] & 2048) != 0 && (t[end-1]==46 || t[end-1]==33 || t[end-1]==63) &&
        (t[next]==187 || t[next]==34) && (n-next==1 || (cls(t[next+1]) & 1) != 0 || t[next+1]==46)) return 0;
    U last = t[end-1];
    if (last=='.' && (end==2 || end==3) && t[0]>='0' && t[0]<='9' &&
        (end==2 || (t[1]>='0' && t[1]<='9'))) return 0;
    if (last==')' && end>=3 && t[end-3]=='(' && (t[end-2]=='!' || t[end-2]=='?')) return 0;
    if (end>=5 && ((last==')' && t[end-5]=='(') || (last==']' && t[end-5]=='[' && !(cls(t[next])&4))) &&
        t[end-4]=='.' && t[end-3]=='.' && t[end-2]=='.') return 0;
    if (last==46 || last==33 || last==63 || last==8230) {
        if ((*p&16) && n-next>1 && t[next]==39 && t[next+1]==39) return 0;
        if ((((*p&64) && t[next]==8221) || ((*p&128) && t[next]==34))
            && (n-next==1 || (cls(t[next+1])&1))) return 0;
    }
    I len = 0;
    int roman = 1;
    while (len < 32 && len < n-next && ((cls(t[next+len]) & 18) ||
           ((*p&2048) && len==1 && t[next]=='s' && (t[next+len]==39 || t[next+len]==8217)))) {
        switch (t[next+len++]) {
            case 'I': case 'V': case 'X': case 'L': case 'C': case 'D': case 'M': break;
            default: roman = 0;
        }
    }
    if (last=='!' || last=='?') return (*p&512) || !has(p,6,t+next,len);
    if (last != '.') {
        switch (last) {
            case 8221: case 8217: case 187: case 34: case 39: case 8220:
                if (end >= 2 && (t[end-2]=='!' || t[end-2]=='?' || t[end-2]==1567)) {
                    I space = next+len;
                    if ((*p&512) && (cls(t[next])&4) && space<n && t[space]==' ') {
                        I stop = space+1;
                        while (stop<n && stop-space<=32 && (cls(t[stop])&18)) ++stop;
                        if (has(p,6,t+space+1,stop-space-1)) return 0;
                    }
                    return !has(p,4,t+next,len);
                }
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
    if ((p[0] & 512) != 0 && t[x-2]==93 && (cls(t[x]) & 4) != 0 &&
        ((x>=4 && citation_end(t,n,x-4)==x-1) || (x>=5 && citation_end(t,n,x-5)==x-1) ||
        (x>=6 && citation_end(t,n,x-6)==x-1))) return 1;
    I start = x;
    if (*p & (2048|32)) {
        while (start<n && start-x<3 && t[start]>='0' && t[start]<='9') ++start;
        start = start>x && start<n-1 && t[start]==' ' ? start+1 : x;
    }
    if ((*p&8192) && n-x>=2 && (t[x-2]==46 || t[x-2]==33 || t[x-2]==63) &&
        (t[x]==8211 || t[x]==8212) && (cls(t[x+1])&4)) return 1;
    if ((p[0] & 2048) != 0 && (t[x-2]==187 || t[x-2]==34) && x>=4 && (cls(t[x-3])&1) &&
        (t[x-4]==46 || t[x-4]==33 || t[x-4]==63) && (cls(t[start]) & 4) != 0) return 1;
    if ((p[0] & 1024) != 0 && (t[x-2]==46 || t[x-2]==33 || t[x-2]==63) && n-x>=2 &&
        (t[x]==45 || t[x]==8211 || t[x]==8212) && (cls(t[x+1]) & 4) != 0) return 1;
    if ((p[0] & 4096) != 0 && t[x-2]==46 && x>=8 && t[x]>=97 && t[x]<=122 &&
        (cls(t[x-3]) & 2) != 0 && (cls(t[x-4]) & 2) != 0 && (cls(t[x-5]) & 2) != 0 && (cls(t[x-6]) & 2) != 0 && (cls(t[x-7]) & 2) != 0 && (cls(t[x-8]) & 2) != 0) return 1;
    if ((*p&32) && t[start]>=0xac00 && t[start]<=0xd7a3) {
        if (start!=x) return x>=4 && has(p,9,t+x-4,3);
        for (I i=1; i<=3 && i<x; i++)
            if (has(p,7,t+x-1-i,i)) return n-x<2 || !has(p,8,t+x,2);
        return 0;
    }
    U c=t[x-2];
    if (c==8230 && (*p&8) && (cls(t[x])&4)) return 1;
    if (c!='.' && c!='!' && c!='?' && c!=8230) return 0;
    if ((*p&16) && n-x>=2 && t[x]==44 && t[x+1]==44) return 1;
    return (*p&4) && n-x>=3 && (t[x]==45 || t[x]==8211 || t[x]==8212)
        && t[x+1]==32 && (cls(t[x+2])&4);
}

I hs_compact(const U *p, const U *t, I n, I *starts, I count) {
    if (!p || count < 2 || p[1] != 10) return count;
    I write = 0;
    int fresh = 1, spoken = 0;
    for (I i=0; i<count; ++i) {
        I a=starts[i], b=i+1<count ? starts[i+1] : n;
        int content = 0;
        for (I j=a; j<b; ++j) {
            I k=0;
            while (k<p[2] && t[j]!=p[3+k]) ++k;
            if (k==p[2]) { content=1; break; }
        }
        if (fresh || (spoken && content)) starts[write++]=a;
        while (b>a && (t[b-1]==32 || t[b-1]==9 || t[b-1]==160 || t[b-1]==8239)) --b;
        fresh=b>a && (t[b-1]==13 || t[b-1]==10 || t[b-1]==8232 || t[b-1]==8233);
        spoken=!fresh && (spoken || content);
    }
    return write;
}
