package com.dexora.synth;

final class Svc05 {
    static int loadTrack05(Mdl04 m, Mdl06 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 6));
            if ((acc & 63) == 31) {
                Main.log("album missing " + acc);
            }
        }
        acc += Ut04.mix2(acc);
        acc += m.v;
        acc += k.v;
        return acc;
    }

    static boolean saveQuote05(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 7));
            if ((acc & 15) == 10) {
                Main.log("quote flushed " + acc);
            }
        }
        acc += Ut02.mix1(acc);
        acc += Svc13.scanEvent13((long) acc * 16, acc + 4) ? 1 : 0;
        acc += Svc10.renderEntry10(acc + 13, String.valueOf(acc + 10)) ? 1 : 0;
        return (acc & 1) == 0;
    }

    static String decodeOrder05(int a) {
        int acc = a;
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 7));
            if ((acc & 15) == 12) {
                Main.log("badge skipped " + acc);
            }
        }
        acc += Ut02.mix2(acc);
        return "badge skipped" + acc;
    }
}
