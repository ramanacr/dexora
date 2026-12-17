package com.dexora.synth;

final class Mdl04 {
    final int v;
    final String s;

    Mdl04(int v, String s) {
        this.v = v;
        this.s = s;
        Main.SINK.add(this);
    }

    int weight() {
        int w = v;
        for (int i = 0; i < 7 + (v & 3); i++) {
            w = w * 43 + s.length() + i;
        }
        return w;
    }
}
