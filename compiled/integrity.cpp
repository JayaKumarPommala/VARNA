#include "integrity.h"
#include <openssl/crypto.h>
#include <openssl/hmac.h>
#include <openssl/sha.h>
#include <climits>
#include <cstring>
#include <array>
namespace {
constexpr uint64_t max_frame = 16000000;
constexpr char domain[] = "VARNA-RC2-frame-receipt-v1";
bool args(const uint8_t* raw,uint64_t n,const uint8_t* key,uint64_t kn,const uint8_t* ctx,uint64_t cn) {
    return raw && n<=max_frame && cn<=4096 && (!cn||ctx) &&
        ((kn==0&&!key&&!cn)||(key&&kn>=32&&kn<=INT_MAX));
}
bool tag(uint64_t n,const uint8_t* digest,const uint8_t* key,uint64_t kn,
         const uint8_t* ctx,uint64_t cn,uint8_t* out) {
    std::array<uint8_t,sizeof(domain)+12+4096+32> msg{};
    std::memcpy(msg.data(),domain,sizeof(domain));
    size_t p=sizeof(domain);
    for(int j=7;j>=0;--j)msg[p++]=uint8_t(n>>(8*j));
    for(int j=3;j>=0;--j)msg[p++]=uint8_t(cn>>(8*j));
    if(cn)std::memcpy(msg.data()+p,ctx,cn);
    p+=cn;
    std::memcpy(msg.data()+p,digest,32);
    unsigned len=0;
    return HMAC(EVP_sha256(),key,int(kn),msg.data(),p+32,out,&len)&&len==32;
}
int structural(const uint8_t* raw,uint64_t n,Result* result) {
    Options opt{1000000,100000,16000000,8,128,128,4096,0,0,0,nullptr,0};
    *result=varna_validate(raw,n,&opt);
    return result->status?3:0;
}
}
extern "C" int varna_seal_frame_v1(const uint8_t* raw,uint64_t n,const uint8_t* key,uint64_t kn,
        const uint8_t* ctx,uint64_t cn,FrameReceiptV1* receipt,Result* result) {
    if(!result)return 1;
    *result={0,0,0};
    if(!receipt||!args(raw,n,key,kn,ctx,cn))return 1;
    int status=structural(raw,n,result);
    if(status)return status;
    FrameReceiptV1 tmp{};
    tmp.length=n;tmp.authenticated=bool(kn);
    if(!SHA256(raw,n,tmp.sha256))return 2;
    if(kn&&!tag(n,tmp.sha256,key,kn,ctx,cn,tmp.hmac_sha256))return 2;
    *receipt=tmp;return 0;
}
extern "C" int varna_verify_frame_v1(const uint8_t* raw,uint64_t n,const uint8_t* key,uint64_t kn,
        const uint8_t* ctx,uint64_t cn,const FrameReceiptV1* receipt,Result* result) {
    if(!result)return 1;
    *result={0,0,0};
    if(!receipt||!args(raw,n,key,kn,ctx,cn)||receipt->length!=n||receipt->authenticated!=bool(kn))return 1;
    uint8_t digest[32],mac[32];
    if(kn){
        if(!tag(n,receipt->sha256,key,kn,ctx,cn,mac))return 2;
        if(CRYPTO_memcmp(mac,receipt->hmac_sha256,32))return 1;
    }else{
        const uint8_t zero[32]={};
        if(CRYPTO_memcmp(zero,receipt->hmac_sha256,32))return 1;
    }
    if(!SHA256(raw,n,digest))return 2;
    if(CRYPTO_memcmp(digest,receipt->sha256,32))return 1;
    return structural(raw,n,result);
}
