/* Authored private compatibility fixture. Original code is emitted on D only. */
#include "unit_memory.h"
#include "bindings.h"
#include <stdio.h>
#include <stdlib.h>

typedef struct { unsigned char before[16]; _Alignas(16) unsigned char bytes[4096]; unsigned char after[16]; } Stack;
typedef struct { unsigned char before[16]; _Alignas(16) unsigned char bytes[1024]; unsigned char after[16]; } Context;
static Stack stack;
static Context context;
static uint64_t original_sp;
static const uint32_t *tape;
static size_t tape_length,tape_at;
static unsigned host_mode,enters,global_reads,flag_reads,entropy_calls,total_calls,total_entropy;
int plat_random(void *,size_t);
void LP_NATIVE_RNG_ENTRY(Cpu *);
static void fail(const char *why) { fputs(why,stderr);fputc('\n',stderr);exit(2); }
static uint64_t address(const void *p) { return (uint64_t)(uintptr_t)p; }
static int within(uint64_t a,size_t n,uint64_t start,size_t length) {
    return a>=start && a-start<=length && n<=length-(size_t)(a-start);
}
uint64_t lp_unit_load(uint64_t a,size_t n) {
    uint64_t v=0;
    if(a==LP_PRIVATE_GLOBAL_SLOT && n==8) { ++global_reads;return address(context.bytes); }
    if(a==address(context.bytes)+LP_PRIVATE_FLAG_OFFSET && n==4) {
        ++flag_reads;memcpy(&v,(const void *)(uintptr_t)a,n);return v;
    }
    if(!within(a,n,original_sp-48u,48))fail("native RNG load outside declared frame");
    memcpy(&v,(const void *)(uintptr_t)a,n);return v;
}
void lp_unit_store(uint64_t a,uint64_t v,size_t n) {
    if(!within(a,n,original_sp-48u,48))fail("native RNG write outside declared frame");
    memcpy((void *)(uintptr_t)a,&v,n);
}
void lp_unit_enter(uint64_t a) {
    if(a!=LP_PRIVATE_ENTRY_ADDRESS || ++enters!=1)fail("unexpected native RNG entry");
}
void lp_unit_check_atomic(uint64_t a,int writing) {
    (void)a;(void)writing;fail("unexpected exclusive access");
}
void LP_NATIVE_ENTROPY_IMPORT(Cpu *c) {
    uint64_t destination=c->x[0];
    if(c->x[1]!=4 || (destination&3u) || !within(destination,4,original_sp-48u,48))
        fail("entropy buffer or size refused");
    uint32_t value=0;
    if(++entropy_calls>64)fail("entropy draw budget exceeded");
    if(host_mode) {
        if(!plat_random(&value,sizeof value))fail("existing host entropy service failed");
    } else {
        if(tape_at>=tape_length)fail("authored entropy tape exhausted");
        value=tape[tape_at++];
    }
    memcpy((void *)(uintptr_t)destination,&value,4);
}
static Cpu start_cpu(uint32_t bound,uint32_t init_flag) {
    memset(&stack,0xa7,sizeof stack);memset(&context,0x5c,sizeof context);
    memcpy(context.bytes+LP_PRIVATE_FLAG_OFFSET,&init_flag,4);
    Cpu c;memset(&c,0x36,sizeof c);
    original_sp=address(stack.bytes+2048);c.sp=original_sp;c.x[0]=bound;
    enters=global_reads=flag_reads=entropy_calls=0;tape_at=0;
    return c;
}
static uint32_t call(uint32_t bound,uint32_t expected,unsigned draws,const uint32_t *words,size_t count,uint32_t flag) {
    Cpu c=start_cpu(bound,flag),before=c;
    Context context_before=context;
    unsigned char stack_before[sizeof stack];memcpy(stack_before,&stack,sizeof stack);
    tape=words;tape_length=count;
    LP_NATIVE_RNG_ENTRY(&c);
    if(c.x[0]>UINT32_MAX || (bound && c.x[0]>=bound))fail("native RNG result outside bound");
    uint32_t result=(uint32_t)c.x[0];
    if(!host_mode && (c.x[0]!=expected || entropy_calls!=draws || tape_at!=draws))fail("controlled native range result mismatch");
    if(enters!=1 || global_reads!=1 || flag_reads!=1)fail("native initialization facade access changed");
    for(unsigned i=0;i<19;++i)c.x[i]=before.x[i];
    if(memcmp(&c,&before,sizeof c))fail("native callee-saved CPU/SIMD state changed");
    if(memcmp(&context,&context_before,sizeof context))fail("native RNG wrote initialization facade");
    size_t frame=(size_t)((original_sp-48u)-address(&stack));
    if(memcmp(&stack,stack_before,frame) ||
       memcmp((unsigned char *)&stack+frame+48,stack_before+frame+48,sizeof stack-frame-48))
        fail("native RNG stack canary changed");
    total_calls++;total_entropy+=entropy_calls;
    return result;
}
int main(int argc,char **argv) {
    if(argc>1) {
        Cpu c=start_cpu(3,0);const uint32_t bad[]={UINT32_MAX};
        tape=bad;tape_length=1;
        if(!strcmp(argv[1],"exhausted")) { LP_NATIVE_RNG_ENTRY(&c);fail("exhausted entropy accepted"); }
        c.x[0]=original_sp-8;
        c.x[1]=!strcmp(argv[1],"short")?3u:4u;
        if(!strcmp(argv[1],"destination"))c.x[0]=address(context.bytes);
        LP_NATIVE_ENTROPY_IMPORT(&c);fail("invalid entropy contract accepted");
    }
    uint32_t one=0x12345678u;
    call(0,one,1,&one,1,0);call(1,0,0,NULL,0,1);
    const uint32_t reject3[]={UINT32_MAX,UINT32_MAX-1u};
    call(3,2,2,reject3,2,UINT32_MAX);
    const uint32_t reject16[]={UINT32_MAX,UINT32_C(0x1234fffe)};
    call(65535,65534,2,reject16,2,0x1234u);
    const uint32_t high[]={UINT32_MAX,UINT32_C(0x80000001),UINT32_C(0x80000000)};
    call(UINT32_C(0x80000001),UINT32_C(0x80000000),3,high,3,0);
    const uint32_t maximal[]={UINT32_MAX,UINT32_MAX-1u};
    call(UINT32_MAX,UINT32_MAX-1u,2,maximal,2,1);
    uint32_t histogram[256]={0};
    for(uint32_t i=0;i<256;++i) {
        uint32_t word=UINT32_C(0x5a5a0000)|i;
        histogram[call(256,i,1,&word,1,i)]++;
    }
    for(unsigned i=0;i<256;++i)if(histogram[i]!=1)fail("bounded byte domain was not covered");
    host_mode=1;
    uint32_t first=0;int changed=0;
    const uint32_t bounds[]={3,256,65535,65536,UINT32_C(0x80000001),UINT32_MAX};
    for(unsigned i=0;i<384;++i) {
        uint32_t value=call(bounds[i%6],0,0,NULL,0,i);
        if(i==0)first=value;else if(value!=first)changed=1;
    }
    if(!changed)fail("host entropy stayed constant");
    printf("{\"passed\":true,\"original_native_instructions\":52,\"checked_native_calls\":%u,\"checked_entropy_calls\":%u,\"controlled_cases\":262,\"host_backed_cases\":384,\"full_byte_domain_cases\":256,\"native_game_RNG_draw_observed\":false}\n",total_calls,total_entropy);
    return 0;
}
