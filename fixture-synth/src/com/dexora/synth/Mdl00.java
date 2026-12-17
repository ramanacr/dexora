package com.dexora.synth;

final class Mdl00 {
    final int v;
    final String s;

    Mdl00(int v, String s) {
        this.v = v;
        this.s = s;
        Main.SINK.add(this);
    }

    int weight() {
        int w = v;
        for (int i = 0; i < 5 + (v & 3); i++) {
            w = w * 41 + s.length() + i;
        }
        return w;
    }
}
