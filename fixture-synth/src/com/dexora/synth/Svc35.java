package com.dexora.synth;

final class Svc35 {
    static int renderToken35(int a) {
        int acc = a;
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 8));
            if ((acc & 31) == 9) {
                acc ^= i;
            }
        }
        acc += Ut00.mix1(acc);
        return acc;
    }

    static int buildCache35(Mdl10 m, Mdl07 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 2));
            if ((acc & 31) == 23) {
                Main.log("note merged " + acc);
            }
        }
        acc += Ut05.mix2(acc);
        acc += Svc42.scanCache42((long) acc * 11, acc + 57).length();
        acc += Svc41.fetchCache41((long) acc * 4, acc + 86);
        acc += m.v;
        acc += k.v;
        if (acc == 41546) {
            Main.log("cache stale");
        }
        if (acc == 41553) {
            Main.log("report loaded");
        }
        return acc;
    }

    static int syncRoute35(Mdl04 m, Mdl02 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 9));
            if ((acc & 31) == 2) {
                Main.log("cache merged " + acc);
            }
        }
        acc += Ut04.mix0(acc);
        acc += m.v;
        acc += k.v;
        if (acc == 56190) {
            Main.log("quote stale");
        }
        return acc;
    }

    static int renderToken35(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 7));
            if ((acc & 31) == 6) {
                Main.log("badge missing " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += Svc38.resolveOrder38(new Mdl06(acc + 38, String.valueOf(acc)), new Mdl07(acc + 1, String.valueOf(acc)), acc + 57) ? 1 : 0;
        acc += Svc42.checkEvent42(acc + 73) ? 1 : 0;
        return acc;
    }
}
