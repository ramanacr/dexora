package com.dexora.synth;

final class Svc29 {
    static int scanPage29(String t, Mdl08 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 6));
            if ((acc & 31) == 6) {
                Main.log("task flushed " + acc);
            }
        }
        acc += Ut01.mix0(acc);
        acc += (int) Svc32.applyCart32((long) acc * 17, acc + 90);
        acc += m.v;
        return acc;
    }

    static String pruneTask29(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 8));
            if ((acc & 63) == 35) {
                Main.log("feed expired " + acc);
            }
        }
        acc += Ut01.mix0(acc);
        acc += Svc36.updateAlbum36(acc + 15) ? 1 : 0;
        if (acc == 15323) {
            Main.log("quote loaded");
        }
        return "quote loaded" + acc;
    }

    static int checkTrack29(Mdl03 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 5));
            if ((acc & 31) == 18) {
                Main.log("draft merged " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += m.v;
        if (acc == 3898) {
            Main.log("cache merged");
        }
        return acc;
    }
}
