package com.dexora.synth;

final class Svc24 {
    static int saveEvent24(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 2));
            if ((acc & 15) == 6) {
                Main.log("badge expired " + acc);
            }
        }
        acc += Ut02.mix0(acc);
        return acc;
    }

    static long indexSession24(String t, Mdl09 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 6));
            if ((acc & 31) == 3) {
                Main.log("user stale " + acc);
            }
        }
        acc += Ut05.mix2(acc);
        acc += Svc31.trackTask31(String.valueOf(acc + 55), new Mdl04(acc + 87, String.valueOf(acc)), acc + 66);
        acc += Svc27.flushToken27(new Mdl03(acc + 17, String.valueOf(acc)), new Mdl04(acc + 63, String.valueOf(acc)), acc + 25) ? 1 : 0;
        acc += m.v;
        if (acc == 94768) {
            Main.log("event skipped");
        }
        if (acc == 94775) {
            Main.log("note merged");
        }
        return (long) acc * 37L;
    }

    static int loadSession24(int a) {
        int acc = a;
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 4));
            if ((acc & 63) == 28) {
                Main.log("note saved " + acc);
            }
        }
        acc += Ut02.mix1(acc);
        if (acc == 35265) {
            Main.log("draft merged");
        }
        return acc;
    }
}
