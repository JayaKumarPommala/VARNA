#ifndef VARNA_BITENGINE_BRIDGE_H
#define VARNA_BITENGINE_BRIDGE_H
#include "../compiled/codec.h"
#include <stdlib.h>
#include <string.h>
/* Numeric-only C ABI adapter: original frame is caller-owned and authoritative.
 * Output is a counted byte-per-ID working view (not a new wire format).
 * No sorting, re-encoding, or mutation of source data.
 */
static inline Result varna_bitengine_view(const uint8_t *raw, uint64_t size,
                                         uint8_t *ids, uint64_t cap) {
    Options o={1000000,100000,16000000,8,128,128,4096,1,0,0,0,0};
    /* First query the required capacity without touching caller output.
     * Decode into a private bounded scratch view, then commit atomically
     * only after semantic barrier checks. */
    Result r=varna_decode_tokens(raw,size,&o,NULL,0);
    if (!r.status) return r; /* empty stream */
    if (r.status!=22 || r.level!=4 || !r.size || r.size>cap) return r;
    if (!ids || r.size>o.tokens) {Result e={22,4,0}; return e;}
    uint8_t *tmp=(uint8_t*)malloc((size_t)r.size);
    if (!tmp) {Result e={22,4,0}; return e;}
    r=varna_decode_tokens(raw,size,&o,tmp,r.size);
    if (!r.status) {
        for(uint64_t i=0;i<r.size;i++) if(tmp[i]==57) {
            free(tmp); Result error={19,12,0}; return error;
        }
        memcpy(ids,tmp,(size_t)r.size);
    }
    free(tmp);
    return r;
}
static inline int varna_mask_contains(uint64_t mask, uint8_t id) {
    return id<64 && ((mask>>id)&1u);
}
#endif
