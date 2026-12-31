#ifndef VARNA_RC1_CODEC_H
#define VARNA_RC1_CODEC_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Buffers and counted arrays are caller-owned. Valid for duration of call.
 * Output buffers must be valid for cap bytes; no output on nonzero status.
 * Null options selects RC1 defaults. unique: -1 mode default, 0 false, 1 true.
 * target: 0 unchecked, 1 target_bits / target_tlvs capability set.
 * Result.size = produced bytes (or tokens), or required capacity on short output.
 */
typedef struct Options {
    uint64_t tokens,records,bytes,depth,candidates,components,points;
    int unique,target;
    uint64_t target_bits;
    const uint64_t* target_tlvs;
    uint64_t target_count;
} Options;
typedef struct VTLV {uint64_t type;const uint8_t* data;uint64_t len;} VTLV;
typedef struct VRecord {uint64_t index,mask,fields[7];const VTLV* tlvs;uint64_t count;} VRecord;
typedef struct VDoc {
    const uint8_t* tokens;uint64_t n;
    const VRecord* records;uint64_t count;
    int mode;uint64_t profile;int archive;
    const uint8_t* source;uint64_t source_len;
    const uint64_t* maps;uint64_t map_count; /* four uint64_t per entry */
} VDoc;
typedef struct Result {int status,level;uint64_t size;} Result;
Result varna_validate(const uint8_t*,uint64_t,const Options*);
Result varna_reencode(const uint8_t*,uint64_t,const Options*,uint8_t*,uint64_t);
Result varna_decode_tokens(const uint8_t*,uint64_t,const Options*,uint8_t*,uint64_t);
Result varna_encode(const VDoc*,const Options*,uint8_t*,uint64_t);
Result varna_pack(const uint8_t*,uint64_t,uint8_t*,uint64_t);
Result varna_unpack(const uint8_t*,uint64_t,uint64_t,uint8_t*,uint64_t);
Result varna_encode_standalone(const uint8_t*,uint64_t,uint8_t*,uint64_t);
Result varna_decode_standalone(const uint8_t*,uint64_t,const Options*,uint8_t*,uint64_t);
#ifdef __cplusplus
}
#endif
#endif
