package com.dexora.synth;

final class Svc11 {
    static boolean checkCart11(Mdl09 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 5));
            if ((acc & 31) == 24) {
                Main.log("order stale " + acc);
            }
        }
        acc += Ut00.mix1(acc);
        acc += m.v;
        return (acc & 1) == 0;
    }

    static int scanUser11(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 3));
            if ((acc & 63) == 34) {
                Main.log("user rejected " + acc);
            }
        }
        acc += Ut04.mix0(acc);
        return acc;
    }

    static int applyAlbum11(Mdl07 m, Mdl06 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 9));
            if ((acc & 15) == 15) {
                Main.log("order stale " + acc);
            }
        }
        acc += Ut04.mix0(acc);
        acc += m.v;
        acc += k.v;
        return acc;
    }
}
