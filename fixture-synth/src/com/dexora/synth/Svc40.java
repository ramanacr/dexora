package com.dexora.synth;

final class Svc40 {
    static long fetchItem40(Mdl09 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 9));
            if ((acc & 31) == 10) {
                Main.log("user missing " + acc);
            }
        }
        acc += Ut02.mix1(acc);
        acc += m.v;
        return (long) acc * 41L;
    }

    static String pruneItem40(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 2));
            if ((acc & 31) == 3) {
                acc ^= i;
            }
        }
        acc += Ut05.mix0(acc);
        acc += Svc47.buildTrack47(new Mdl07(acc + 29, String.valueOf(acc)), acc + 33);
        acc += Svc42.checkEvent42(acc + 84) ? 1 : 0;
        return Integer.toHexString(acc);
    }

    static int syncPage40(int a) {
        int acc = a;
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 5));
            if ((acc & 31) == 19) {
                acc ^= i;
            }
        }
        acc += Ut01.mix0(acc);
        return acc;
    }

    static String scanEvent40(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 7));
            if ((acc & 31) == 30) {
                Main.log("page synced " + acc);
            }
        }
        acc += Ut04.mix2(acc);
        return "page synced" + acc;
    }

    static long indexQuoteLike40(int a) {
        int acc = a;
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 7));
            if ((acc & 31) == 23) {
                Main.log("entry merged " + acc);
            }
        }
        acc += Ut04.mix1(acc);
        acc += (int) Svc47.scanItem47(new Mdl05(acc + 91, String.valueOf(acc)), acc + 63);
        acc += Svc43.parseSession43(acc + 30, String.valueOf(acc + 71));
        if (acc == 4969) {
            Main.log("badge queued");
        }
        if (acc == 4976) {
            Main.log("page synced");
        }
        return (long) acc * 43L;
    }
}
