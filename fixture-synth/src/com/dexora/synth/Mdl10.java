package com.dexora.synth;

final class Mdl10 {
    final int v;
    final String s;

    Mdl10(int v, String s) {
        this.v = v;
        this.s = s;
        Main.SINK.add(this);
    }

    int weight() {
        int w = v;
        for (int i = 0; i < 4 + (v & 3); i++) {
            w = w * 31 + s.length() + i;
        }
        return w;
    }
}
