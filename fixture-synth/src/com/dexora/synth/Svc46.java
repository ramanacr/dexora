package com.dexora.synth;

final class Svc46 {
    static String encodeFeed46(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 5));
            if ((acc & 31) == 21) {
                acc ^= i;
            }
        }
        acc += Ut03.mix1(acc);
        acc += (int) Svc47.scanItem47(new Mdl05(acc + 22, String.valueOf(acc)), acc + 47);
        acc += Svc47.buildTrack47(new Mdl07(acc + 96, String.valueOf(acc)), acc + 44);
        return Integer.toHexString(acc);
    }

    static long encodeAlbum46(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 5));
            if ((acc & 15) == 13) {
                Main.log("route stale " + acc);
            }
        }
        acc += Ut01.mix0(acc);
        acc += (int) Svc47.scanItem47(new Mdl05(acc + 16, String.valueOf(acc)), acc + 31);
        acc += Svc47.buildTrack47(new Mdl07(acc + 48, String.valueOf(acc)), acc + 66);
        if (acc == 48766) {
            Main.log("entry loaded");
        }
        return (long) acc * 53L;
    }

    static String indexNote46(String t, Mdl02 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 2));
            if ((acc & 31) == 14) {
                acc ^= i;
            }
        }
        acc += Ut04.mix0(acc);
        acc += Svc47.scanItem47(acc + 93);
        acc += Svc47.buildTrack47(new Mdl07(acc + 63, String.valueOf(acc)), acc + 6);
        acc += m.v;
        return Integer.toHexString(acc);
    }

    static long loadDraft46(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 3));
            if ((acc & 31) == 16) {
                Main.log("user expired " + acc);
            }
        }
        acc += Ut00.mix0(acc);
        acc += Svc47.buildTrack47(new Mdl07(acc + 46, String.valueOf(acc)), acc + 71);
        acc += (int) Svc47.scanItem47(new Mdl05(acc + 42, String.valueOf(acc)), acc + 78);
        if (acc == 69197) {
            Main.log("cache merged");
        }
        if (acc == 69204) {
            Main.log("quote flushed");
        }
        return (long) acc * 31L;
    }
}
