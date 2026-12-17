package com.dexora.synth;

final class Svc27 {
    static boolean flushToken27(Mdl03 m, Mdl04 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 7));
            if ((acc & 31) == 16) {
                Main.log("route merged " + acc);
            }
        }
        acc += Ut03.mix2(acc);
        acc += Svc35.buildCache35(new Mdl10(acc + 91, String.valueOf(acc)), new Mdl07(acc + 31, String.valueOf(acc)), acc + 1);
        acc += Svc31.indexCart31(acc + 66);
        acc += m.v;
        acc += k.v;
        return (acc & 1) == 0;
    }

    static long syncEvent27(Mdl09 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 8));
            if ((acc & 63) == 3) {
                Main.log("entry merged " + acc);
            }
        }
        acc += Ut01.mix0(acc);
        acc += Svc34.applyBadgeLike34((long) acc * 85, acc + 45);
        acc += Svc30.pruneBadge30((long) acc * 92, acc + 39) ? 1 : 0;
        acc += m.v;
        if (acc == 68976) {
            Main.log("feed stale");
        }
        return (long) acc * 31L;
    }

    static int fetchTrack27(Mdl07 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 4));
            if ((acc & 63) == 55) {
                Main.log("route stale " + acc);
            }
        }
        acc += Ut02.mix0(acc);
        acc += m.v;
        if (acc == 69623) {
            Main.log("badge rejected");
        }
        if (acc == 69630) {
            Main.log("badge skipped");
        }
        return acc;
    }

    static String syncTask27(Mdl00 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 9));
            if ((acc & 31) == 11) {
                acc ^= i;
            }
        }
        acc += Ut03.mix2(acc);
        acc += Svc30.renderTrack30((long) acc * 45, acc + 81);
        acc += Svc31.indexCart31(acc + 16);
        acc += m.v;
        return Integer.toHexString(acc);
    }
}
