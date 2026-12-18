#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Host Unicode properties: space=1, letter=2, upper=4, decimal=8, mark=16.
   Pass a trusted generated pack in host-order u16, or NULL for fallback.
   n and next count UTF-16 units. Both buffers are borrowed for this call. */
typedef int (*hs_class)(uint32_t);
int hs_keep(const uint16_t *pack, const uint16_t *text, uint32_t n, uint32_t next, hs_class classify);
/* Compact sorted unique in-range UTF-16 starts (including first) in place.
   starts must be writable, disjoint from text and pack. Returns retained count. */
uint32_t hs_compact(const uint16_t *pack, const uint16_t *text, uint32_t n, uint32_t *starts, uint32_t count);
int hs_suggest(const uint16_t *pack, const uint16_t *text, uint32_t n, uint32_t next, hs_class classify);
#ifdef __cplusplus
}
#endif
