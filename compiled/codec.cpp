// Independent VARNA v0.2 RC1 implementation. C++17; OpenSSL SHA-256/BIGNUM.
// No Python calls. Header offsets, wire identifiers and limits follow RC1.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <limits>
#include <memory>
#include <numeric>
#include <tuple>
#include <set>
#include <map>
#include <vector>
#include "codec.h"
#include <openssl/sha.h>
#include <openssl/bn.h>
using U=uint64_t; using B=uint8_t; using Bytes=std::vector<B>;
using Map=std::array<U,4>;
constexpr U MAX=UINT64_MAX;
struct Fault { int code,level; U pos; U index; };
[[noreturn]] static void bad(int c,int l,U p=0,U i=MAX){throw Fault{c,l,p,i};}
static Options defaults(){return {1000000,100000,16000000,8,128,128,4096,-1,0,0,nullptr,0};}
struct Reader {
 const B* p; U n,i=0,off=0;
 U pos()const{return off+i;} 
 const B* take(U k){if(k>n-i)bad(16,8,pos());auto q=p+i;i+=k;return q;}
 U le(unsigned k){auto q=take(k);U v=0;for(unsigned j=0;j<k;j++)v|=U(q[j])<<(8*j);return v;}
 B byte(){return B(le(1));}
 U var(){U at=pos(),v=0;for(unsigned j=0;j<10;j++){B b=byte();if(j==9&&b>1)bad(17,8,at);v|=U(b&127)<<(7*j);if(b<128){if(j&&b==0)bad(20,8,at);return v;}}bad(17,8,at);}
 Reader sub(U k){U at=pos();return {take(k),k,0,at};}
 void end(){if(i!=n)bad(20,8,pos());}
 Bytes copy(){auto q=take(n-i);return Bytes(q,p+n);}
};
static void le(Bytes& o,U v,unsigned n){for(unsigned j=0;j<n;j++)o.push_back(B(v>>(8*j)));}
static void var(Bytes& o,U v){while(v>=128){o.push_back(B(v)|128);v>>=7;}o.push_back(B(v));}
static void append(Bytes& o,const Bytes& b){o.insert(o.end(),b.begin(),b.end());}
static U size6(U n){return 3*(n/4)+n%4;}
static uint32_t crc(const B* p,U n){
 static const auto table=[](){std::array<uint32_t,256> a{};for(unsigned i=0;i<256;i++){uint32_t c=i;for(int j=0;j<8;j++)c=(c>>1)^((c&1)?0x82f63b78u:0);a[i]=c;}return a;}();
 uint32_t c=~0u;for(U i=0;i<n;i++)c=(c>>8)^table[(c^p[i])&255];return ~c;
}
static Bytes pack6(const Bytes& in){Bytes out;out.reserve(size6(in.size()));U a=0;unsigned k=0;for(B t:in){if(t>63)bad(8,7);a=(a<<6)|t;k+=6;if(k>=8){k-=8;out.push_back(B(a>>k));a&=(1u<<k)-1;}}if(k)out.push_back(B(a<<(8-k)));return out;}
static Bytes unpack6(Reader r,U n){if(r.n!=size6(n))bad(5,5);if(n%4&&r.n&&(r.p[r.n-1]&((1u<<(2*(n%4)))-1)))bad(6,6);Bytes o;o.reserve(n);U a=0;unsigned k=0;while(r.i<r.n){a=(a<<8)|r.byte();k+=8;while(k>=6&&o.size()<n){k-=6;o.push_back(B(a>>k));a&=(1u<<k)-1;}}return o;}
static bool nasal(U s){return s<25&&s%5==4;}
static bool vowel(U s){return s>=25&&s<=38;}
static bool profile_ok(U p){return p==1||p==2||p==3||p==4||p==11||p==128;}
static bool archive_identity(U p){return (p>=5&&p<=10)||p==12;}
static void primary(const Bytes& a,int mode){if(std::find(a.begin(),a.end(),53)!=a.end())bad(7,6);for(B s:a)if((s>=58&&s<=62)||(s==57&&mode!=1))bad(8,7);}
struct Tlv {U type=0,pos=0,payload_pos=0; Bytes data;};
struct Record {U index=0,pos=0; unsigned mask=0; std::array<U,7> f{};std::vector<Tlv> tlvs;bool empty_block=false;};
struct Node {Bytes tokens;std::vector<Record> records;std::vector<Node> children;U profile=0;};
struct Doc {Node root;int mode=0;bool archive=false;Bytes source;std::vector<Map> maps;};
struct Budget {U tokens,records,tlvs;};
static void parse_records(Reader&,Node&,int,const Options&,U,bool,Budget&);
static void parse_payload(const Tlv& t,Node& a,int mode,const Options& lim,U depth,Budget& budget){
 Reader r{t.data.data(),t.data.size(),0,t.payload_pos};
 switch(t.type){
 case 11:r.take(3);r.var();r.var();r.var();r.byte();break;
 case 13:r.take(2);r.take(r.var());break;
 case 15:r.take(2);break;
 case 3:{r.take(3);r.var();r.var();r.byte();U c=r.var();if(c>lim.components)bad(22,8);while(c--){r.byte();r.var();r.var();}break;}
 case 7:{r.var();U k=r.var();if(k>lim.points)bad(22,8);while(k--)r.take(2);break;}
 case 5:{r.byte();r.var();r.byte();U m=r.var();if(m>lim.candidates||depth>=lim.depth)bad(22,8);while(m--){auto c=r.sub(r.var());Node child;child.profile=c.var();U n=c.var();if(n>budget.tokens)bad(22,8);budget.tokens-=n;child.tokens=unpack6(c.sub(size6(n)),n);primary(child.tokens,mode);parse_records(c,child,mode,lim,depth+1,true,budget);c.end();a.children.push_back(std::move(child));}break;}
 default:return;
 }
 r.end();
}
static void parse_records(Reader& r,Node& a,int mode,const Options& lim,U depth,bool nested,Budget& budget){
 if(depth>lim.depth)bad(22,8);U count=nested?r.var():r.le(4);if(count>budget.records)bad(22,8);budget.records-=count;if(count>a.tokens.size())bad(9,8);
 U prev=MAX;while(count--){Record f;f.pos=r.pos();U d=r.var();if(prev!=MAX&&d>MAX-prev-1)bad(17,8);f.index=prev==MAX?d:prev+1+d;if(f.index>=a.tokens.size())bad(9,8);prev=f.index;U mask=r.le(2);if(mask&0x7f80)bad(10,10);f.mask=unsigned(mask&127);
 for(unsigned j=0;j<7;j++)if(mask&(1u<<j))f.f[j]=j==2?1:r.le(j==6?2:1);
 if(mask&0x8000){auto block=r.sub(r.var());f.empty_block=!block.n;while(block.i<block.n){Tlv t;t.pos=block.pos();t.type=block.var();auto p=block.sub(block.var());t.payload_pos=p.off;t.data=p.copy();if(!budget.tlvs)bad(22,8);--budget.tlvs;parse_payload(t,a,mode,lim,depth,budget);f.tlvs.push_back(std::move(t));if(f.tlvs.size()>lim.records)bad(22,8);}}
 a.records.push_back(std::move(f));}
}
// Exact rational comparison with arbitrary precision. Reject invalid components before arithmetic.
struct Big { BIGNUM* p=BN_new();Big(){if(!p)bad(22,8);}~Big(){BN_free(p);}Big(const Big&)=delete;Big& operator=(const Big&)=delete; };
static bool sum_equal(const std::vector<std::array<U,3>>& parts,U p,U q){
 Big num,den,ap,aq,tmp,tmp2;std::unique_ptr<BN_CTX,decltype(&BN_CTX_free)> ctx(BN_CTX_new(),BN_CTX_free);if(!ctx)bad(22,8);
 auto ok=[](int b){if(!b)bad(22,8);};
 BN_zero(num.p);ok(BN_one(den.p));
 for(auto x:parts){ok(BN_set_word(ap.p,x[1]));ok(BN_set_word(aq.p,x[2]));ok(BN_mul(tmp.p,num.p,aq.p,ctx.get()));ok(BN_mul(tmp2.p,den.p,ap.p,ctx.get()));ok(BN_add(num.p,tmp.p,tmp2.p));ok(BN_mul(tmp.p,den.p,aq.p,ctx.get()));if(!BN_copy(den.p,tmp.p))bad(22,8);}
 ok(BN_set_word(ap.p,p));ok(BN_set_word(aq.p,q));ok(BN_mul(tmp.p,num.p,aq.p,ctx.get()));ok(BN_mul(tmp2.p,den.p,ap.p,ctx.get()));return BN_cmp(tmp.p,tmp2.p)==0;
}
struct Errors {Fault first{0,0,0,MAX};void add(int c,int l,U p=0,U i=MAX){
 // Python tie order: missing index = -1, missing offset = 0.
 auto key=[](Fault f){return std::tuple<int,U,bool,U>(f.level,f.pos,f.index!=MAX,f.index==MAX?0:f.index);};
 Fault e{c,l,p,i};if(!first.code||key(e)<key(first))first=e;
 }};
static bool has(const Record& f,int b){return f.mask&(1u<<b);}
static bool valid_utf8(const B* a,U n){
 for(U i=0;i<n;){unsigned c=a[i++];if(c<128)continue;unsigned k=0;uint32_t cp=0,min=0;
 if(c>=0xc2&&c<=0xdf){k=1;cp=c&31;min=0x80;}else if(c>=0xe0&&c<=0xef){k=2;cp=c&15;min=0x800;}else if(c>=0xf0&&c<=0xf4){k=3;cp=c&7;min=0x10000;}else return false;
 if(k>n-i)return false;while(k--){unsigned d=a[i++];if((d&0xc0)!=0x80)return false;cp=(cp<<6)|(d&63);}
 if(cp<min||cp>0x10ffff||(cp>=0xd800&&cp<=0xdfff))return false;
 }return true;
}
static bool target_has(const Options& o,U t){for(U i=0;i<o.target_count;i++)if(o.target_tlvs[i]==t)return true;return false;}
static void semantics(const Node& a,int mode,const Options& lim,const std::vector<Map>& maps,bool unique,bool nested,Errors& e){
 U prof=a.profile,n=a.tokens.size();if(prof&&((!profile_ok(prof)&&!(mode==1&&!nested&&archive_identity(prof)))||(prof==128&&(mode!=1||nested))))e.add(14,11);
 std::vector<std::pair<U,U>> intervals;
 if(!nested){for(auto& m:maps)if(m[1])intervals.emplace_back(m[0],m[1]>MAX-m[0]?MAX:m[0]+m[1]);std::sort(intervals.begin(),intervals.end());}
 size_t cursor=0;U covered_until=0;
 size_t fi=0;for(U i=0;i<n;i++){const Record* f=nullptr;if(fi<a.records.size()&&a.records[fi].index==i)f=&a.records[fi++];B t=a.tokens[i];bool ext=f&&has(*f,6);if(t==63){if(!ext)e.add(18,9,0,i);else if(f->f[6]!=1&&f->f[6]!=2)e.add(21,9,0,i);else e.add(18,9,0,i);}else if(ext)e.add(11,9,0,i);
 if(!nested)while(cursor<intervals.size()&&intervals[cursor].first<=i){covered_until=std::max(covered_until,intervals[cursor].second);++cursor;}
 if(t==57&&(nested||i>=covered_until))e.add(18,9,0,i);}
 for(const auto& f:a.records){U i=f.index,p=f.pos,t=a.tokens[i];auto err=[&](int c,int l){e.add(c,l,p,i);};auto d=f.f;
 if(!f.mask&&f.tlvs.empty())err(20,10);
 if((f.mask&63)&&t>=53)err(11,9);
 if((f.mask&43)&&!vowel(t))err(11,9);
 if(has(f,2)&&!(vowel(t)||t==39||t==41||t==42))err(11,9);
 if(has(f,0)&&(d[0]>11||((d[0]>>2)&&(d[0]&3)!=3)))err(10,10);
 if(has(f,1)&&((t>=26&&t<=34&&!(t%2))||d[1]<3))err(12,10);
 if((has(f,3)&&d[3]!=1&&d[3]!=2)||(has(f,4)&&d[4]!=1)||(has(f,5)&&d[5]>3))err(10,10);
 for(size_t j=1;j<f.tlvs.size();j++){auto& x=f.tlvs[j-1];auto& y=f.tlvs[j];if(std::tie(x.type,x.data)>=std::tie(y.type,y.data))err(20,10);}
 if(lim.target){if(f.mask&~lim.target_bits)err(15,12);for(auto& x:f.tlvs)if(!target_has(lim,x.type))err(15,12);}
 }
 for(const auto& f:a.records){U i=f.index,t=a.tokens[i];if(f.empty_block)e.add(20,10,f.pos,i);const Tlv* origin_record=nullptr;U origin_count=0,accent_count=0;for(auto& z:f.tlvs){if(z.type==13){origin_record=&z;origin_count++;}else if(z.type==15)accent_count++;}std::set<std::tuple<U,U,U,U>> nasal_events;std::set<std::pair<U,U>> timing_events;std::pair<U,U> inherent{};for(auto& x:f.tlvs){auto err=[&](int c,int l){e.add(c,l,x.pos,i);};Reader r{x.data.data(),x.data.size()};
 switch(x.type){
 case 0:err(10,10);break;
 case 11:{U k=r.byte(),rel=r.byte(),s=r.byte(),delta=r.var(),auth=r.var(),rule=r.var(),prov=r.byte();if((k!=1&&k!=2)||rel>3||prov>2){err(10,10);break;}
 if(!nasal_events.emplace(k,rel,auth,rule).second)err(20,10);
 if((k==1&&(s>24||s%5==4))||(k==2&&s!=46)||s!=t)err(11,9);
 bool in=delta>0&&delta<n-i;if(!in||!nasal(a.tokens[i+delta]))err(11,9);if(delta!=1)err(11,9);
 if(k==1&&prov==1){
 if(origin_count==1){U origin=origin_record->data[0],flags=origin_record->data[1];
 if(origin==2&&auth==1)err(11,9);
 if(rel==3&&(auth==2||auth==3)&&(origin==2||(flags&2)||!(flags&1)||!i||!vowel(a.tokens[i-1])))err(11,9);
 }}
 if(auth==2&&k==2)err(11,9);
 else if(!auth||!profile_ok(auth)||(prof&&prof!=auth))err(14,11);
 else if(!((rule==1&&auth==4&&k==1)||(rule==2&&auth==4&&k==2)||(rule==4&&auth==11&&k==1)||(rule==5&&auth==11&&k==2)))err(14,11);
 else if(rel!=1||(in&&(!nasal(a.tokens[i+delta])||(k==2&&a.tokens[i+delta]<14))))err(11,9);
 break;}
 case 13:{U origin=r.byte(),flags=r.byte(),size=r.var();auto cite=r.take(size);
 if(origin>2||(flags&~3ULL))err(10,10);
 if(t>24||t%5==4)err(11,9);
 if(origin_count!=1)err(20,10);
 if(origin!=1&&(flags&1))err(20,10);
 if(!valid_utf8(cite,size))err(20,10);
 if(flags&&(!profile_ok(prof)||prof==128))err(14,11);break;}
 case 15:{U mark=r.byte(),rec=r.byte();
 if(mark>4||rec>2)err(10,10);if(!vowel(t))err(11,9);
 if(accent_count!=1)err(20,10);
 U svara=has(f,0)?f.f[0]:0;if((mark==4&&!svara)||(mark>=1&&mark<=3&&svara))err(20,10);break;}
 case 3:{U k=r.byte(),rel=r.byte(),flags=r.byte(),p=r.var(),q=r.var(),scope=r.byte(),cnt=r.var();std::vector<std::array<U,3>> parts;bool reg=false,over=p>UINT32_MAX||q>UINT32_MAX,invalid=!p||!q||std::gcd(p,q)!=1;
 while(cnt--){U z=r.byte(),u=r.var(),v=r.var();parts.push_back({z,u,v});reg|=z<1||z>4;over|=u>UINT32_MAX||v>UINT32_MAX;invalid|=!u||!v||std::gcd(u,v)!=1;}
 if((k!=1&&k!=2)||rel>2||(flags&0xc0)||((flags>>2)&7)>5||scope>1||reg)err(10,10);
 if(!timing_events.emplace(k,rel).second)err(20,10);
 if(rel==0&&q&&!over){if(inherent.second&&inherent.first*q!=p*inherent.second)err(20,10);inherent={p,q};}
 if(over)err(17,8);else if(invalid)err(20,10);else if(!parts.empty()&&!sum_equal(parts,p,q))err(20,10);
 if(k==2&&!(flags&32)&&std::none_of(f.tlvs.begin(),f.tlvs.end(),[](auto& z){return z.type==5;}))err(18,9);
 if(t>=53||(rel==1&&i+1>=n))err(11,9);
 if(has(f,1)&&rel==0&&q&&(p%q!=0||p/q!=f.f[1]))err(20,10);break;}
 case 5:{U cause=r.byte(),span=r.var(),policy=r.byte(),m=r.var();if(cause<1||cause>5||policy>1)err(10,10);
 bool ordered=true;Bytes prev;for(U j=0;j<m;j++){auto c=r.sub(r.var());Bytes bytes=c.copy();if(j&&prev>=bytes)ordered=false;prev=std::move(bytes);}
 if(!span||span>n-i||m==1||!ordered)err(20,10);if(policy==1&&unique)err(19,12);break;}
 case 7:{U pp=r.var(),k=r.var();bool moves=false,steps=false,rank=false;if(!k)err(20,10);while(k--){int s=r.byte();if(s>=128)s-=256;steps|=s< -2||s>2;U m=r.byte();moves|=m>3;rank|=s<0||s>6||m!=0;}
 if(moves)err(10,10);if((pp<1||pp>8)&&pp!=127&&pp!=129)err(21,9);else if(pp==129){if(rank)err(11,9);}else if(pp!=127)err(14,11);else if(steps)err(11,9);if(!vowel(t))err(11,9);if(has(f,5))err(20,10);break;}
 default:if(x.type&1)err(21,9);break;
 }}}
 for(auto& child:a.children)semantics(child,mode,lim,maps,unique,true,e);
}
static Doc decode(const B* raw,U len,const Options& lim){
 if(len<52)bad(16,1);Reader h{raw,52};auto magic=h.take(4);const B expected[]={0xd6,0x56,0x4e,1};if(std::memcmp(magic,expected,4))bad(1,1);if(h.byte()!=0||h.byte()!=2)bad(2,1);
 U flags=h.le(2),n=h.le(8),bo=h.le(8),fo=h.le(8),po=h.le(8),so=h.le(8),c=h.le(4);if(crc(raw,48)!=c)bad(3,2);
 int mode=int(flags&3);if(mode==3||(flags&~31ULL)||bool(flags&4)!=bool(fo)||bool(flags&8)!=bool(po)||bool(flags&16)!=bool(so)||(mode==1)!=bool(so))bad(4,3);
 U need=size6(n);if(need>MAX-52)bad(17,4);if(n>lim.tokens||len>lim.bytes)bad(22,4);
 std::vector<U> os{bo};for(U a:{fo,po,so})if(a)os.push_back(a);os.push_back(len);
 if(bo!=52||!std::is_sorted(os.begin(),os.end())||os[1]!=52+need||std::any_of(os.begin(),os.end(),[len](U a){return a<52||a>len;}))bad(5,5);
 for(size_t i=1;i+1<os.size();i++)if(os[i]>=os[i+1])bad(5,5);
 Doc d;d.mode=mode;d.root.tokens=unpack6({raw+52,need},n);primary(d.root.tokens,mode);
 auto sec=[&](U off){U end=len;for(U a:{fo,po,so})if(a>off&&a<end)end=a;return Reader{raw+off,end-off,0,off};};
 if(fo){auto r=sec(fo);Budget budget{lim.tokens-n,lim.records,lim.records};parse_records(r,d.root,mode,lim,0,false,budget);r.end();if(d.root.records.empty())bad(20,8);}
 if(po){auto r=sec(po);d.root.profile=r.var();r.end();if(!d.root.profile)bad(20,8);}
 Errors integrity;
 if(so){d.archive=true;auto r=sec(so);U sz=r.var();if(sz>lim.bytes)bad(22,8);auto b=r.take(sz);d.source.assign(b,b+sz);auto digest=r.take(32);U count=r.var();if(count>lim.records)bad(22,8);while(count--){Map m;for(auto& v:m)v=r.var();d.maps.push_back(m);}r.end();B sum[32];SHA256(d.source.data(),d.source.size(),sum);if(std::memcmp(digest,sum,32))integrity.add(13,11,so);
 bool valid=true;for(size_t j=0;j<d.maps.size();j++){auto m=d.maps[j];if(j&&d.maps[j-1]>=m)valid=false;if(j&&(d.maps[j-1][1]>m[0]-std::min(m[0],d.maps[j-1][0])||d.maps[j-1][2]>m[2]))valid=false;if(m[0]>n||!m[1]||m[1]>n-m[0]||m[2]>sz||!m[3]||m[3]>sz-m[2])valid=false;}if(!valid)integrity.add(13,11,so);}
 if((mode==1||mode==2)&&!d.root.profile)integrity.add(14,11,po?po:48);
 Errors e;semantics(d.root,mode,lim,d.maps,lim.unique<0?mode==0:bool(lim.unique),false,e);if(integrity.first.code)e.add(integrity.first.code,integrity.first.level,integrity.first.pos,integrity.first.index);if(e.first.code)throw e.first;return d;
}
static Bytes encode_raw(const Doc& d){
 auto base=pack6(d.root.tokens);Bytes feat,prof,src;auto& ff=d.root.records;
 if(!ff.empty()){le(feat,ff.size(),4);U prev=MAX;for(auto& f:ff){if(prev!=MAX&&f.index<=prev)bad(9,8);var(feat,prev==MAX?f.index:f.index-prev-1);prev=f.index;le(feat,f.mask|(f.tlvs.empty()?0:0x8000),2);for(unsigned k=0;k<7;k++)if(has(f,k)){U v=f.f[k];if(k==2){if(v!=1)bad(20,10);}else{if(v>(k==6?65535:255))bad(17,8);le(feat,v,k==6?2:1);}}
 if(!f.tlvs.empty()){Bytes block;for(auto& t:f.tlvs){var(block,t.type);var(block,t.data.size());append(block,t.data);}var(feat,block.size());append(feat,block);}}}
 if(d.root.profile)var(prof,d.root.profile);
 if(d.archive){var(src,d.source.size());append(src,d.source);B sum[32];SHA256(d.source.data(),d.source.size(),sum);src.insert(src.end(),sum,sum+32);var(src,d.maps.size());for(auto m:d.maps)for(U v:m)var(src,v);}
 Bytes out={0xd6,0x56,0x4e,1,0,2};le(out,d.mode|(!feat.empty()?4:0)|(!prof.empty()?8:0)|(!src.empty()?16:0),2);le(out,d.root.tokens.size(),8);le(out,52,8);U at=52+base.size();for(auto* b:{&feat,&prof,&src}){le(out,b->empty()?0:at,8);at+=b->size();}le(out,crc(out.data(),out.size()),4);out.reserve(at);append(out,base);append(out,feat);append(out,prof);append(out,src);return out;
}
extern "C" {
static Result fail_result(Fault e){return {e.code,e.level,0};}
static Result output(const Bytes& a,B* out,U cap){if(a.size()>cap)return {22,4,a.size()};if(!a.empty())std::memcpy(out,a.data(),a.size());return {0,0,a.size()};}
Result varna_validate(const B* raw,U n,const Options* options){try{decode(raw,n,options?*options:defaults());return {0,0,0};}catch(Fault e){return fail_result(e);}catch(...){return {22,4,0};}}
Result varna_reencode(const B* raw,U n,const Options* options,B* out,U cap){try{return output(encode_raw(decode(raw,n,options?*options:defaults())),out,cap);}catch(Fault e){return fail_result(e);}catch(...){return {22,4,0};}}
Result varna_decode_tokens(const B* raw,U n,const Options* options,B* out,U cap){try{return output(decode(raw,n,options?*options:defaults()).root.tokens,out,cap);}catch(Fault e){return fail_result(e);}catch(...){return {22,4,0};}}
Result varna_encode(const VDoc* v,const Options* options,B* out,U cap){try{auto lim=options?*options:defaults();if(v->mode<0||v->mode>2||(v->archive!=0&&v->archive!=1)||(!v->archive&&v->source_len))bad(4,3);if(v->n>lim.tokens||v->count>lim.records||v->source_len>lim.bytes||v->map_count>lim.records)bad(22,4);if(!v->archive&&v->map_count)bad(4,3);Doc d;d.mode=v->mode;d.root.profile=v->profile;d.archive=v->archive;if(v->n)d.root.tokens.assign(v->tokens,v->tokens+v->n);if(v->source_len)d.source.assign(v->source,v->source+v->source_len);
 for(U i=0;i<v->map_count;i++){Map m;std::copy(v->maps+4*i,v->maps+4*i+4,m.begin());d.maps.push_back(m);}
 U payload_budget=lim.bytes,tlv_budget=lim.records;for(U i=0;i<v->count;i++){auto& z=v->records[i];if(z.mask&~127ULL)bad(10,10);if(z.count>tlv_budget)bad(22,8);tlv_budget-=z.count;Record f;f.index=z.index;f.mask=unsigned(z.mask);std::copy(z.fields,z.fields+7,f.f.begin());for(U j=0;j<z.count;j++){auto& x=z.tlvs[j];if(x.len>payload_budget)bad(22,4);payload_budget-=x.len;Tlv t;t.type=x.type;if(x.len)t.data.assign(x.data,x.data+x.len);f.tlvs.push_back(std::move(t));}d.root.records.push_back(std::move(f));}
 auto frame=encode_raw(d);lim.unique=0;decode(frame.data(),frame.size(),lim);return output(frame,out,cap);}catch(Fault e){return fail_result(e);}catch(...){return {22,4,0};}}
Result varna_pack(const B* b,U n,B* out,U cap){try{Bytes v;if(n)v.assign(b,b+n);return output(pack6(v),out,cap);}catch(Fault e){return fail_result(e);}catch(...){return {22,4,0};}}
Result varna_unpack(const B* b,U size,U n,B* out,U cap){try{return output(unpack6({b,size},n),out,cap);}catch(Fault e){return fail_result(e);}catch(...){return {22,4,0};}}

Result varna_encode_standalone(const B* b,U n,B* out,U cap){try{Bytes v;if(n)v.assign(b,b+n);primary(v,0);if(std::find(v.begin(),v.end(),63)!=v.end())bad(18,9);v.push_back(53);return output(pack6(v),out,cap);}catch(Fault e){return fail_result(e);}catch(...){return {22,4,0};}}
Result varna_decode_standalone(const B* b,U n,const Options* o,B* out,U cap){try{auto lim=o?*o:defaults();if(n>lim.bytes)bad(22,4);Bytes v;U a=0;unsigned k=0;for(U j=0;j<n;j++){a=(a<<8)|b[j];k+=8;while(k>=6){k-=6;B t=B(a>>k);a&=(1u<<k)-1;if(t==53){if(j!=n-1||a)bad(7,6);primary(v,0);if(std::find(v.begin(),v.end(),63)!=v.end())bad(18,9);return output(v,out,cap);}if(v.size()>=lim.tokens)bad(22,4);v.push_back(t);}}bad(7,6);}catch(Fault e){return fail_result(e);}catch(...){return {22,4,0};}}
}
