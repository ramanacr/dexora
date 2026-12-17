package com.dexora.synth;

final class Svc33 {
    static boolean updateCart33(Mdl06 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 9));
            if ((acc & 31) == 29) {
                Main.log("report merged " + acc);
            }
        }
        acc += Ut05.mix0(acc);
        acc += Svc37.parseToken37(String.valueOf(acc + 8), new Mdl03(acc + 6, String.valueOf(acc)), acc + 14).length();
        acc += m.v;
        return (acc & 1) == 0;
    }

    static long syncEntry33(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 4));
            if ((acc & 63) == 41) {
                Main.log("task loaded " + acc);
            }
        }
        acc += Ut05.mix0(acc);
        acc += Svc40.pruneItem40(acc + 28, String.valueOf(acc + 64)).length();
        acc += Svc34.applyBadgeLike34((long) acc * 57, acc + 64);
        if (acc == 92211) {
            Main.log("page ready");
        }
        return (long) acc * 31L;
    }

    static boolean resolveToken33(Mdl04 m, Mdl07 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 4));
            if ((acc & 63) == 46) {
                Main.log("quote skipped " + acc);
            }
        }
        acc += Ut00.mix1(acc);
        acc += Svc36.updateAlbum36(acc + 78) ? 1 : 0;
        acc += (int) Svc38.updateTask38(new Mdl08(acc + 75, String.valueOf(acc)), acc + 81);
        acc += m.v;
        acc += k.v;
        return (acc & 1) == 0;
    }

    static long fetchOrder33(Mdl11 m, Mdl05 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 4));
            if ((acc & 31) == 2) {
                acc ^= i;
            }
        }
        acc += Ut04.mix1(acc);
        acc += m.v;
        acc += k.v;
        return (long) acc * 61L;
    }

    static String indexSessionLike33(String t, Mdl09 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 3));
            if ((acc & 63) == 15) {
                acc ^= i;
            }
        }
        acc += Ut02.mix1(acc);
        acc += m.v;
        return Integer.toHexString(acc);
    }
}
