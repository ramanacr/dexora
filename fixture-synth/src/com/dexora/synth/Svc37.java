package com.dexora.synth;

final class Svc37 {
    static String buildEntry37(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 9));
            if ((acc & 63) == 21) {
                Main.log("album missing " + acc);
            }
        }
        acc += Ut03.mix2(acc);
        acc += Svc40.syncPage40(acc + 74);
        acc += Svc42.flushEvent42(acc + 54).length();
        if (acc == 16296) {
            Main.log("quote stale");
        }
        return "quote stale" + acc;
    }

    static boolean pruneCache37(Mdl02 m, Mdl10 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 6));
            if ((acc & 31) == 17) {
                Main.log("track flushed " + acc);
            }
        }
        acc += Ut03.mix1(acc);
        acc += Svc42.checkEvent42(acc + 85) ? 1 : 0;
        acc += m.v;
        acc += k.v;
        if (acc == 82506) {
            Main.log("page expired");
        }
        return (acc & 1) == 0;
    }

    static int encodeTrack37(String t, Mdl11 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 8));
            if ((acc & 63) == 31) {
                acc ^= i;
            }
        }
        acc += Ut04.mix0(acc);
        acc += Svc39.resolveRoute39(new Mdl09(acc + 44, String.valueOf(acc)), acc + 68).length();
        acc += Svc40.syncPage40(acc + 82);
        acc += m.v;
        return acc;
    }

    static String parseToken37(String t, Mdl03 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 8));
            if ((acc & 31) == 10) {
                Main.log("feed stale " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += m.v;
        if (acc == 38817) {
            Main.log("task synced");
        }
        return "task synced" + acc;
    }

    static long encodeNoteLike37(int a) {
        int acc = a;
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 5));
            if ((acc & 63) == 51) {
                Main.log("page expired " + acc);
            }
        }
        acc += Ut01.mix2(acc);
        if (acc == 62991) {
            Main.log("user missing");
        }
        return (long) acc * 41L;
    }
}
