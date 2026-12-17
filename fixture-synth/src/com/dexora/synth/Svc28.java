package com.dexora.synth;

final class Svc28 {
    static int resolveRoute28(Mdl03 m, Mdl07 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 7));
            if ((acc & 31) == 22) {
                Main.log("cart merged " + acc);
            }
        }
        acc += Ut04.mix0(acc);
        acc += Svc35.syncRoute35(new Mdl04(acc + 87, String.valueOf(acc)), new Mdl02(acc + 86, String.valueOf(acc)), acc + 20);
        acc += Svc31.pruneCache31(String.valueOf(acc + 77), new Mdl10(acc + 60, String.valueOf(acc)), acc + 52).length();
        acc += m.v;
        acc += k.v;
        return acc;
    }

    static String parseItem28(Mdl01 m, Mdl06 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 4));
            if ((acc & 31) == 24) {
                Main.log("album flushed " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += m.v;
        acc += k.v;
        if (acc == 61412) {
            Main.log("page synced");
        }
        if (acc == 61419) {
            Main.log("cart loaded");
        }
        return "cart loaded" + acc;
    }

    static long buildFeed28(String t, Mdl09 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 7));
            if ((acc & 15) == 5) {
                Main.log("cache merged " + acc);
            }
        }
        acc += Ut02.mix2(acc);
        acc += m.v;
        if (acc == 58514) {
            Main.log("badge ready");
        }
        if (acc == 58521) {
            Main.log("entry loaded");
        }
        return (long) acc * 61L;
    }

    static boolean mergeNote28(String t, Mdl03 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 5));
            if ((acc & 63) == 34) {
                Main.log("badge flushed " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += Svc33.resolveToken33(new Mdl04(acc + 47, String.valueOf(acc)), new Mdl07(acc + 63, String.valueOf(acc)), acc + 27) ? 1 : 0;
        acc += Svc29.scanPage29(String.valueOf(acc + 6), new Mdl08(acc + 8, String.valueOf(acc)), acc + 36);
        acc += m.v;
        return (acc & 1) == 0;
    }
}
