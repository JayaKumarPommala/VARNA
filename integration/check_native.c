/* Build against the unchanged RC2 C ABI. */
#include "bitengine.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    uint8_t raw[1024], ids[64], out[64];
    unsigned checks=0;
    for(unsigned i=0;i<64;i++) ids[i]=(uint8_t)i;
    for(unsigned i=0;i<64;i++) for(unsigned j=0;j<64;j++) {
        assert(varna_mask_contains(UINT64_C(1)<<i,ids[j])==(i==j)); checks++;
    }
    for(unsigned n=0;n<=56;n++) {
        uint8_t t[56];
        for(unsigned x=0;x<n;x++)t[x]=x<53?x:x+1;
        VDoc d={t,n,0,0,0,0,0,0,0,0,0};
        Result r=varna_encode(&d,0,raw,sizeof raw);
        assert(!r.status);
        Result v=varna_bitengine_view(raw,r.size,out,sizeof out);
        assert(!v.status&&v.size==n&&!memcmp(t,out,n)); checks++;
    }
    /* An Archive barrier must reject without publishing even a partial view. */
    uint8_t opaque[]={25,57,25}, source[]={0xff};
    uint64_t map[]={1,1,0,1};
    VDoc archived={opaque,3,0,0,1,128,1,source,1,map,1};
    Result a=varna_encode(&archived,0,raw,sizeof raw);assert(!a.status);
    memset(out,0xa7,sizeof out);
    Result v=varna_bitengine_view(raw,a.size,out,sizeof out);
    assert(v.status==19&&v.level==12);
    for(unsigned i=0;i<sizeof out;i++)assert(out[i]==0xa7);
    checks++;
    v=varna_bitengine_view(raw,a.size,out,2);
    assert(v.status==22&&v.size==3);
    for(unsigned i=0;i<sizeof out;i++)assert(out[i]==0xa7);
    checks++;
    printf("%u native numeric checks passed\n",checks);
}
