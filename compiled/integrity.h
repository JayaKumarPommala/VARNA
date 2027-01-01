#ifndef VARNA_INTEGRITY_H
#define VARNA_INTEGRITY_H
#include "codec.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Detached receipt, not RC2 wire bytes. Never serialize native struct padding.
 * Immutable input throughout call; all counted buffers must be valid.
 * Return 0 success, 1 receipt/argument mismatch, 2 crypto failure,
 * 3 codec rejected frame (codec_result contains the original status/level).
 * No output receipt on failure. No key means trusted external SHA receipt.
 * Keyed calls require >=32 secret bytes, context <=4096 bytes.
 * Caller tracks expected record/version and freshness to prevent replay.
 */
typedef struct FrameReceiptV1 {
    uint64_t length;
    uint8_t sha256[32], hmac_sha256[32];
    uint8_t authenticated;
} FrameReceiptV1;
int varna_seal_frame_v1(const uint8_t*, uint64_t, const uint8_t*, uint64_t,
                       const uint8_t*, uint64_t, FrameReceiptV1*, Result*);
int varna_verify_frame_v1(const uint8_t*, uint64_t, const uint8_t*, uint64_t,
                         const uint8_t*, uint64_t, const FrameReceiptV1*, Result*);
#ifdef __cplusplus
}
#endif
#endif
