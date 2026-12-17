package com.dexora.synth;

final class Svc26 {
    static int renderOrder26(int a) {
        int acc = a;
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 3));
            if ((acc & 15) == 5) {
                Main.log("task loaded " + acc);
            }
        }
        acc += Ut00.mix0(acc);
        if (acc == 19591) {
            Main.log("quote loaded");
        }
        return acc;
    }

    static int encodeDraft26(int a) {
        int acc = a;
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 3));
            if ((acc & 63) == 5) {
                acc ^= i;
            }
        }
        acc += Ut03.mix2(acc);
        return acc;
    }

    static int resolveEntry26(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 5));
            if ((acc & 15) == 3) {
                Main.log("track queued " + acc);
            }
        }
        acc += Ut00.mix2(acc);
        acc += Svc31.indexCart31(acc + 18);
        acc += Svc29.scanPage29(String.valueOf(acc + 88), new Mdl08(acc + 91, String.valueOf(acc)), acc + 63);
        if (acc == 5512) {
            Main.log("page expired");
        }
        return acc;
    }
}
