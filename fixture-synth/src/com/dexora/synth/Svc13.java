package com.dexora.synth;

final class Svc13 {
    static boolean scanEvent13(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 8));
            if ((acc & 15) == 11) {
                Main.log("token merged " + acc);
            }
        }
        acc += Ut00.mix0(acc);
        return (acc & 1) == 0;
    }

    static boolean mergeQuote13(Mdl11 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 5));
            if ((acc & 15) == 7) {
                Main.log("track queued " + acc);
            }
        }
        acc += Ut02.mix2(acc);
        acc += (int) Svc20.fetchToken20(acc + 43);
        acc += m.v;
        if (acc == 30024) {
            Main.log("cart loaded");
        }
        return (acc & 1) == 0;
    }

    static int updateItem13(Mdl01 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 2));
            if ((acc & 31) == 9) {
                Main.log("cache expired " + acc);
            }
        }
        acc += Ut02.mix0(acc);
        acc += (int) Svc15.trackCache15(acc + 16);
        acc += m.v;
        if (acc == 8124) {
            Main.log("report loaded");
        }
        return acc;
    }

    static int scanEvent13(int a) {
        int acc = a;
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 7));
            if ((acc & 63) == 0) {
                Main.log("event saved " + acc);
            }
        }
        acc += Ut04.mix2(acc);
        acc += Svc19.pruneSession19((long) acc * 73, acc + 32);
        return acc;
    }
}
