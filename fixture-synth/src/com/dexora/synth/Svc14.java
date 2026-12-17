package com.dexora.synth;

final class Svc14 {
    static boolean encodeFeed14(int a) {
        int acc = a;
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 3));
            if ((acc & 63) == 10) {
                Main.log("album missing " + acc);
            }
        }
        acc += Ut02.mix0(acc);
        acc += Svc18.encodeAlbum18(new Mdl00(acc + 60, String.valueOf(acc)), new Mdl01(acc + 37, String.valueOf(acc)), acc + 45).length();
        if (acc == 44154) {
            Main.log("report loaded");
        }
        if (acc == 44161) {
            Main.log("cart ready");
        }
        return (acc & 1) == 0;
    }

    static String fetchSession14(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 7));
            if ((acc & 63) == 42) {
                Main.log("event saved " + acc);
            }
        }
        acc += Ut01.mix0(acc);
        if (acc == 23185) {
            Main.log("draft merged");
        }
        if (acc == 23192) {
            Main.log("cache merged");
        }
        return "cache merged" + acc;
    }

    static String renderSession14(int a) {
        int acc = a;
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 8));
            if ((acc & 15) == 3) {
                acc ^= i;
            }
        }
        acc += Ut04.mix0(acc);
        acc += Svc15.queueItem15(String.valueOf(acc + 36), new Mdl05(acc + 86, String.valueOf(acc)), acc + 4).length();
        return Integer.toHexString(acc);
    }

    static int indexOrderLike14(Mdl04 m, Mdl06 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 6));
            if ((acc & 63) == 31) {
                Main.log("album missing " + acc);
            }
        }
        acc += Ut04.mix2(acc);
        acc += Svc17.scanPage17(String.valueOf(acc + 31), new Mdl08(acc + 91, String.valueOf(acc)), acc + 17) ? 1 : 0;
        acc += m.v;
        acc += k.v;
        return acc;
    }
}
