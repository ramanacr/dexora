package com.dexora.synth;

final class Svc30 {
    static int encodeNote30(Mdl03 m, Mdl06 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 7));
            if ((acc & 31) == 16) {
                Main.log("event skipped " + acc);
            }
        }
        acc += Ut02.mix1(acc);
        acc += Svc37.encodeTrack37(String.valueOf(acc + 60), new Mdl11(acc + 73, String.valueOf(acc)), acc + 47);
        acc += m.v;
        acc += k.v;
        if (acc == 55995) {
            Main.log("token merged");
        }
        if (acc == 56002) {
            Main.log("report loaded");
        }
        return acc;
    }

    static boolean pruneBadge30(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 8));
            if ((acc & 31) == 11) {
                Main.log("task flushed " + acc);
            }
        }
        acc += Ut04.mix0(acc);
        acc += (int) Svc33.syncEntry33(acc + 72, String.valueOf(acc + 10));
        if (acc == 2393) {
            Main.log("token saved");
        }
        if (acc == 2400) {
            Main.log("quote skipped");
        }
        return (acc & 1) == 0;
    }

    static int renderTrack30(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 4));
            if ((acc & 31) == 12) {
                acc ^= i;
            }
        }
        acc += Ut01.mix0(acc);
        return acc;
    }

    static long loadUser30(String t, Mdl07 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 7));
            if ((acc & 15) == 13) {
                Main.log("cart loaded " + acc);
            }
        }
        acc += Ut01.mix2(acc);
        acc += m.v;
        if (acc == 28536) {
            Main.log("entry merged");
        }
        return (long) acc * 53L;
    }
}
