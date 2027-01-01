// Deterministic bounded native stress harness. No third-party fuzz runtime.
#include "codec.h"
#include "integrity.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <fstream>
#include <iostream>
#include <random>
#include <thread>
#include <vector>
using B=uint8_t;
using Bytes=std::vector<B>;
static void check(bool b){if(!b)std::abort();}
static uint32_t crc(const B* p,size_t n){
    uint32_t c=~0u;
    for(size_t i=0;i<n;i++){c^=p[i];for(int j=0;j<8;j++)c=(c>>1)^((c&1)?0x82f63b78u:0);}
    return ~c;
}
static void exercise(const Bytes& b){
    auto r=varna_validate(b.data(),b.size(),nullptr);
    check(r.status>=0&&r.status<=22);
    Bytes out(b.size()+64,0xa7);
    auto re=varna_reencode(b.data(),b.size(),nullptr,out.data(),out.size());
    check(re.status==r.status&&re.level==r.level);
    if(!r.status){check(re.size==b.size()&&std::equal(b.begin(),b.end(),out.begin()));}
    else check(std::all_of(out.begin(),out.end(),[](B x){return x==0xa7;}));
}
int main(int argc,char**argv){
    if(argc<2)return 2;
    std::vector<Bytes> seeds;
    for(int i=1;i<argc;i++){
        std::ifstream f(argv[i],std::ios::binary);check(bool(f));
        seeds.emplace_back(std::istreambuf_iterator<char>(f),std::istreambuf_iterator<char>());
    }
    auto start=std::chrono::steady_clock::now();
    constexpr unsigned workers=8, iterations=20000, receipts=1000;
    std::vector<std::thread> threads;
    for(unsigned w=0;w<workers;w++)threads.emplace_back([&,w]{
        std::mt19937_64 rng(20261231+w);
        std::array<B,32> key{};key.fill(B(w+1));const B context[]={1,2,3};
        Bytes tokens(10000,25),frame(10000);
        VDoc doc{tokens.data(),tokens.size(),nullptr,0,0,0,0,nullptr,0,nullptr,0};
        auto r=varna_encode(&doc,nullptr,frame.data(),frame.size());check(!r.status);
        frame.resize(r.size);
        for(unsigned i=0;i<receipts;i++){
            FrameReceiptV1 receipt{};Result result{};
            check(varna_seal_frame_v1(frame.data(),frame.size(),key.data(),key.size(),context,sizeof(context),&receipt,&result)==0);
            check(varna_verify_frame_v1(frame.data(),frame.size(),key.data(),key.size(),context,sizeof(context),&receipt,&result)==0);
            auto pos=rng()%frame.size();frame[pos]^=1;
            check(varna_verify_frame_v1(frame.data(),frame.size(),key.data(),key.size(),context,sizeof(context),&receipt,&result)==1);
            frame[pos]^=1;
        }
        for(unsigned i=0;i<iterations;i++){
            Bytes b=seeds[rng()%seeds.size()];
            switch(rng()%5){
            case 0: if(!b.empty())b.resize(rng()%b.size());break;
            case 1: b.resize(rng()%512);for(auto& x:b)x=B(rng());break;
            case 2: if(!b.empty())b[rng()%b.size()]^=B(1u<<(rng()%8));break;
            case 3: for(int j=0;j<4&&!b.empty();j++)b[rng()%b.size()]=B(rng());break;
            case 4: if(b.size()>=52){for(int j=0;j<3;j++)b[6+rng()%42]=B(rng());auto c=crc(b.data(),48);for(int j=0;j<4;j++)b[48+j]=B(c>>(8*j));}break;
            }
            exercise(b);
        }
    });
    for(auto& t:threads)t.join();
    auto ms=std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-start).count();
    std::cout<<"{\"workers\":"<<workers<<",\"mutation_iterations\":"<<workers*iterations
             <<",\"receipt_cycles\":"<<workers*receipts<<",\"segments_per_receipt\":10000,\"elapsed_ms\":"<<ms<<"}\n";
}
