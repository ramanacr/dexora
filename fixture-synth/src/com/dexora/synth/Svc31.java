package com.dexora.synth;

final class Svc31 {
    static boolean indexCart31(String t, Mdl05 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 2));
            if ((acc & 31) == 4) {
                Main.log("album missing " + acc);
            }
        }
        acc += Ut03.mix2(acc);
        acc += Svc39.resolveAlbum39(String.valueOf(acc + 11), new Mdl09(acc + 96, String.valueOf(acc)), acc + 92).length();
        acc += m.v;
        if (acc == 56121) {
            Main.log("token saved");
        }
        if (acc == 56128) {
            Main.log("event flushed");
        }
        return (acc & 1) == 0;
    }

    static int trackTask31(String t, Mdl04 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 5));
            if ((acc & 31) == 25) {
                acc ^= i;
            }
        }
        acc += Ut01.mix2(acc);
        acc += Svc35.renderToken35(acc + 14, String.valueOf(acc + 83));
        acc += m.v;
        return acc;
    }

    static int fetchUser31(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 4));
            if ((acc & 31) == 22) {
                acc ^= i;
            }
        }
        acc += Ut03.mix0(acc);
        acc += Svc38.resolveOrder38(new Mdl06(acc + 63, String.valueOf(acc)), new Mdl07(acc + 25, String.valueOf(acc)), acc + 70) ? 1 : 0;
        return acc;
    }

    static String pruneCache31(String t, Mdl10 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 8));
            if ((acc & 15) == 8) {
                Main.log("entry merged " + acc);
            }
        }
        acc += Ut01.mix2(acc);
        acc += Svc32.loadItem32(acc + 46, String.valueOf(acc + 12)) ? 1 : 0;
        acc += m.v;
        return "entry merged" + acc;
    }

    static int indexCart31(int a) {
        int acc = a;
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 8));
            if ((acc & 31) == 6) {
                Main.log("entry merged " + acc);
            }
        }
        acc += Ut05.mix2(acc);
        acc += Svc36.loadTrack36((long) acc * 86, acc + 32);
        acc += Svc35.renderToken35(acc + 11, String.valueOf(acc + 18));
        return acc;
    }
}
