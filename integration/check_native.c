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
    printf("%u native numeric checks passed\n",checks);
}
