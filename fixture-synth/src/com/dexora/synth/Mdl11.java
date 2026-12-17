package com.dexora.synth;

final class Mdl11 {
    final int v;
    final String s;

    Mdl11(int v, String s) {
        this.v = v;
        this.s = s;
        Main.SINK.add(this);
    }

    int weight() {
        int w = v;
        for (int i = 0; i < 7 + (v & 3); i++) {
            w = w * 59 + s.length() + i;
        }
        return w;
    }
}
