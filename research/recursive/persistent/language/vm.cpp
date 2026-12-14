// Extend discovery/machine.cpp to a 16-slot frame. The first eight slots
// retain the historical random tape, including inactive instructions.
#include "../../discovery/machine.cpp"

namespace {
U run_block(const unsigned char* code, const U *pop, unsigned n, unsigned age, unsigned step,
          unsigned horizon, const Move& m) {
    const U mask=n==64 ? ~U(0) : (U(1)<<n)-1;
    U v=pop[0], rnd=m.noise, operand=m.operand;
    for (unsigned j=0;j<16;++j) {
        const unsigned inst=code[j];
        const unsigned coin=((j<8 ? m.coin : mix(m.coin))>>(8*(j%8)))&255;
        bool active=false;
        switch(inst>>5) {
            case 0: active=true; break;
            case 1: active=coin<128; break;
            case 2: active=coin<64; break;
            case 3: active=coin<32; break;
            case 4: active=age>=8; break;
            case 5: active=age<4; break;
            case 6: active=2*step>=horizon; break;
            default: break;
        }
        // Every instruction has a predetermined random tape, even when skipped.
        rnd=mix(rnd+j); operand=mix(operand+j);
        if (!active) continue;
        U w;
        switch ((inst>>3)&3) {
            case 0: w=pop[0]; break;
            case 1: w=pop[1+((operand>>32)%3)]; break;
            case 2: w=pop[(operand>>32)&3]; break;
            default: w=operand&mask; break;
        }
        switch (inst&7) {
            case 0: v^=U(1)<<(rnd%n); break;
            case 1: v^=rnd & m.slice & mix(rnd); break;
            case 2: v=w; break;
            case 3: v=(v & rnd)|(w & ~rnd); break;
            case 4: v&=w; break;
            case 5: v|=w; break;
            case 6: v^=w; break;
            case 7: { U cut=(U(1)<<(rnd%n))-1; v=(v & cut)|(w & ~cut); break; }
        }
        v&=mask;
    }
    return v;
}

}
extern "C" void run_programs(const unsigned char *programs, int count, const U *rows,
                              int tasks, U *results) {
    for (int i=0;i<tasks;++i) {
        const U *row=rows+i*4;
        auto &problem=equation(4,row[0],row[1]);
        Rng rng{row[2]};
        Population start;
        for (int k=0;k<4;++k) {
            U value=rng.draw()&32767;
            start.add(value,problem.value(value));
        }
        const unsigned length=unsigned(row[3])-4;
        std::vector<Move> tape;
        for (unsigned t=0;t<length;++t) tape.emplace_back(rng);
        for (int j=0;j<count;++j) {
            Population state=start;
            unsigned age=0;
            for (unsigned t=0;t<length;++t) {
                U v=run_block(programs+16*j,state.words,15,age,t,length,tape[t]);
                age=state.add(v,problem.value(v)) ? 0 : age+1;
            }
            U *out=results+2*(j*tasks+i);
            out[0]=state.loss[0];
            out[1]=state.words[0];
        }
    }
}
