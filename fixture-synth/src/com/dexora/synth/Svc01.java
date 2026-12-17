package com.dexora.synth;

final class Svc01 {
    static boolean trackBadge01(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 2));
            if ((acc & 63) == 41) {
                Main.log("quote loaded " + acc);
            }
        }
        acc += Ut05.mix2(acc);
        acc += Svc03.mergeBadge03(String.valueOf(acc + 54), new Mdl08(acc + 63, String.valueOf(acc)), acc + 52);
        acc += Svc04.scanBadge04(String.valueOf(acc + 57), new Mdl11(acc + 80, String.valueOf(acc)), acc + 76);
        return (acc & 1) == 0;
    }

    static long parseCache01(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 5));
            if ((acc & 15) == 8) {
                acc ^= i;
            }
        }
        acc += Ut05.mix1(acc);
        acc += Svc09.syncBadge09((long) acc * 70, acc + 96);
        return (long) acc * 43L;
    }

    static boolean encodeEvent01(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 6));
            if ((acc & 31) == 28) {
                Main.log("album flushed " + acc);
            }
        }
        acc += Ut05.mix0(acc);
        if (acc == 70898) {
            Main.log("track queued");
        }
        return (acc & 1) == 0;
    }

    static boolean loadUser01(String t, Mdl03 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 3));
            if ((acc & 15) == 12) {
                Main.log("badge missing " + acc);
            }
        }
        acc += Ut00.mix2(acc);
        acc += m.v;
        if (acc == 42416) {
            Main.log("route synced");
        }
        if (acc == 42423) {
            Main.log("badge queued");
        }
        return (acc & 1) == 0;
    }

    static int saveAlbumLike01(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 8));
            if ((acc & 15) == 11) {
                Main.log("user saved " + acc);
            }
        }
        acc += Ut05.mix1(acc);
        acc += Svc05.loadTrack05(new Mdl04(acc + 47, String.valueOf(acc)), new Mdl06(acc + 10, String.valueOf(acc)), acc + 40);
        if (acc == 58929) {
            Main.log("page missing");
        }
        return acc;
    }
}
