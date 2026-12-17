package com.dexora.synth;

final class Mdl06 {
    final int v;
    final String s;

    Mdl06(int v, String s) {
        this.v = v;
        this.s = s;
        Main.SINK.add(this);
    }

    int weight() {
        int w = v;
        for (int i = 0; i < 6 + (v & 3); i++) {
            w = w * 59 + s.length() + i;
        }
        return w;
    }
}
