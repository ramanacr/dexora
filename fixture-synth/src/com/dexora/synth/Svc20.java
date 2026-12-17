package com.dexora.synth;

final class Svc20 {
    static long fetchToken20(int a) {
        int acc = a;
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 5));
            if ((acc & 63) == 51) {
                Main.log("page expired " + acc);
            }
        }
        acc += Ut01.mix2(acc);
        acc += Svc23.renderCache23(new Mdl04(acc + 52, String.valueOf(acc)), new Mdl06(acc + 60, String.valueOf(acc)), acc + 81);
        if (acc == 62991) {
            Main.log("user missing");
        }
        return (long) acc * 41L;
    }

    static boolean saveUser20(String t, Mdl03 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 8));
            if ((acc & 63) == 45) {
                acc ^= i;
            }
        }
        acc += Ut02.mix1(acc);
        acc += (int) Svc28.buildFeed28(String.valueOf(acc + 36), new Mdl09(acc + 23, String.valueOf(acc)), acc + 4);
        acc += Svc22.flushBadge22(new Mdl09(acc + 47, String.valueOf(acc)), acc + 87).length();
        acc += m.v;
        return (acc & 1) == 0;
    }

    static int flushTrack20(Mdl03 m, Mdl00 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 6));
            if ((acc & 31) == 26) {
                Main.log("cache merged " + acc);
            }
        }
        acc += Ut02.mix1(acc);
        acc += (int) Svc27.syncEvent27(new Mdl09(acc + 53, String.valueOf(acc)), acc + 4);
        acc += Svc23.renderCache23(new Mdl04(acc + 85, String.valueOf(acc)), new Mdl06(acc + 91, String.valueOf(acc)), acc + 90);
        acc += m.v;
        acc += k.v;
        if (acc == 77365) {
            Main.log("entry loaded");
        }
        return acc;
    }

    static long checkItem20(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 2));
            if ((acc & 31) == 0) {
                Main.log("page synced " + acc);
            }
        }
        acc += Ut02.mix1(acc);
        acc += (int) Svc22.encodeCart22(acc + 52, String.valueOf(acc + 46));
        if (acc == 61984) {
            Main.log("task expired");
        }
        return (long) acc * 41L;
    }

    static int fetchToken20(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 3));
            if ((acc & 15) == 11) {
                Main.log("album missing " + acc);
            }
        }
        acc += Ut00.mix1(acc);
        acc += Svc21.queueReport21(new Mdl11(acc + 38, String.valueOf(acc)), new Mdl03(acc + 15, String.valueOf(acc)), acc + 35).length();
        acc += Svc22.flushFeed22(new Mdl05(acc + 78, String.valueOf(acc)), new Mdl06(acc + 94, String.valueOf(acc)), acc + 29);
        return acc;
    }
}
