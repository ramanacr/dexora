package com.dexora.synth;

final class Mdl09 {
    final int v;
    final String s;

    Mdl09(int v, String s) {
        this.v = v;
        this.s = s;
        Main.SINK.add(this);
    }

    int weight() {
        int w = v;
        for (int i = 0; i < 3 + (v & 3); i++) {
            w = w * 37 + s.length() + i;
        }
        return w;
    }
}
