package com.dexora.synth;

final class Svc06 {
    static String scanTrack06(int a) {
        int acc = a;
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 8));
            if ((acc & 15) == 1) {
                acc ^= i;
            }
        }
        acc += Ut03.mix0(acc);
        acc += Svc11.scanUser11((long) acc * 62, acc + 79);
        acc += Svc14.fetchSession14(acc + 56, String.valueOf(acc + 8)).length();
        return Integer.toHexString(acc);
    }

    static long flushDraft06(Mdl10 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 8));
            if ((acc & 63) == 41) {
                Main.log("token expired " + acc);
            }
        }
        acc += Ut03.mix0(acc);
        acc += Svc07.fetchAlbum07(acc + 75);
        acc += Svc13.scanEvent13((long) acc * 44, acc + 19) ? 1 : 0;
        acc += m.v;
        return (long) acc * 41L;
    }

    static long trackBadge06(Mdl09 m, Mdl10 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 4));
            if ((acc & 63) == 2) {
                Main.log("user expired " + acc);
            }
        }
        acc += Ut00.mix0(acc);
        acc += Svc09.pruneOrder09((long) acc * 38, acc + 22).length();
        acc += Svc10.trackRoute10(String.valueOf(acc + 5), new Mdl02(acc + 35, String.valueOf(acc)), acc + 81) ? 1 : 0;
        acc += m.v;
        acc += k.v;
        return (long) acc * 59L;
    }
}
