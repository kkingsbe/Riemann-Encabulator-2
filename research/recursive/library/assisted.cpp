// The original optimizer and its objective stay fixed. A learned coordinate
// can spend 25 of the same 512 evaluations on deterministic proposals.
#include "../scaling/wide.cpp"

// Input rows have already passed the Python bounds check. No early stopping.
extern "C" void assisted(U expert,const U *prefixes,int count,const U *rows,int tasks,U *out,
                         unsigned offset) {
    for (int i=0;i<tasks;++i) {
        const U *row=rows+i*5;
        const auto &eq=six(row[1]);
        const unsigned s=row[2], n=row[4];
        Rng rng{row[3]};
        Population start;
        for (int j=0;j<4;++j) {
            U v=rng.draw() & (~U(0)>>1);
            start.add(v,eq.value(s,v));
        }
        std::vector<Move> tape;
        tape.reserve(n-4);
        for (unsigned t=4;t<n;++t) tape.emplace_back(rng);
        for (int p=0;p<count;++p) {
            Population pop=start;
            unsigned age=0, first=pop.loss[0]==0 ? 4 : 0;
            for (unsigned t=4;t<n;++t) {
                U v=(p && t>=offset && t<offset+25) ? prefixes[25*(p-1)+t-offset]
                                : execute(expert,pop.words,63,age,t-4,n-4,tape[t-4]);
                age=pop.add(v,eq.value(s,v)) ? 0 : age+1;
                if (!first && pop.loss[0]==0) first=t+1;
            }
            U *dst=out+3*(p*tasks+i);
            dst[0]=pop.loss[0]; dst[1]=pop.words[0]; dst[2]=first;
        }
    }
}
