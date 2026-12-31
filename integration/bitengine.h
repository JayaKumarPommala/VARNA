#ifndef VARNA_BITENGINE_BRIDGE_H
#define VARNA_BITENGINE_BRIDGE_H
#include "../compiled/codec.h"
/* Numeric-only C ABI adapter: original frame is caller-owned and authoritative.
 * Output is a counted byte-per-ID working view (not a new wire format).
 * No sorting, re-encoding, or mutation of source data.
 */
static inline Result varna_bitengine_view(const uint8_t *raw, uint64_t size,
                                         uint8_t *ids, uint64_t cap) {
    Options o={1000000,100000,16000000,8,128,128,4096,1,0,0,0,0};
    Result r=varna_decode_tokens(raw,size,&o,ids,cap);
    if (!r.status) for(uint64_t i=0;i<r.size;i++) if(ids[i]==57) {
        Result error={19,12,0}; return error;
    }
    return r;
}
static inline int varna_mask_contains(uint64_t mask, uint8_t id) {
    return id<64 && ((mask>>id)&1u);
}
#endif
