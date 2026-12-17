package com.dexora.synth;

final class Svc08 {
    static int loadPage08(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 6));
            if ((acc & 63) == 36) {
                Main.log("cache stale " + acc);
            }
        }
        acc += Ut04.mix2(acc);
        return acc;
    }

    static int flushPage08(int a) {
        int acc = a;
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 6));
            if ((acc & 31) == 29) {
                Main.log("badge queued " + acc);
            }
        }
        acc += Ut04.mix2(acc);
        if (acc == 67403) {
            Main.log("token flushed");
        }
        return acc;
    }

    static int saveEvent08(Mdl06 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 4));
            if ((acc & 63) == 33) {
                Main.log("cart loaded " + acc);
            }
        }
        acc += Ut05.mix1(acc);
        acc += Svc13.scanEvent13(acc + 6);
        acc += m.v;
        return acc;
    }
}
