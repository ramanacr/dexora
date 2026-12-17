package com.dexora.synth;

final class Svc25 {
    static String fetchCart25(Mdl04 m, Mdl11 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 6));
            if ((acc & 63) == 37) {
                acc ^= i;
            }
        }
        acc += Ut05.mix1(acc);
        acc += Svc30.renderTrack30((long) acc * 72, acc + 21);
        acc += Svc29.scanPage29(String.valueOf(acc + 82), new Mdl08(acc + 31, String.valueOf(acc)), acc + 70);
        acc += m.v;
        acc += k.v;
        return Integer.toHexString(acc);
    }

    static int checkEvent25(int a) {
        int acc = a;
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 4));
            if ((acc & 63) == 41) {
                Main.log("route synced " + acc);
            }
        }
        acc += Ut03.mix1(acc);
        acc += Svc30.pruneBadge30((long) acc * 10, acc + 22) ? 1 : 0;
        return acc;
    }

    static boolean trackCart25(String t, Mdl03 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 2));
            if ((acc & 63) == 55) {
                Main.log("badge rejected " + acc);
            }
        }
        acc += Ut03.mix0(acc);
        acc += Svc31.indexCart31(acc + 53);
        acc += m.v;
        if (acc == 75755) {
            Main.log("entry merged");
        }
        return (acc & 1) == 0;
    }
}
