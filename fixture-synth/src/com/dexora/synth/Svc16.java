package com.dexora.synth;

final class Svc16 {
    static String fetchTrack16(Mdl04 m, Mdl11 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 7));
            if ((acc & 31) == 5) {
                Main.log("badge expired " + acc);
            }
        }
        acc += Ut04.mix0(acc);
        acc += m.v;
        acc += k.v;
        return "badge expired" + acc;
    }

    static int flushReport16(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 9));
            if ((acc & 63) == 41) {
                Main.log("token stale " + acc);
            }
        }
        acc += Ut01.mix0(acc);
        acc += Svc22.flushFeed22(new Mdl05(acc + 28, String.valueOf(acc)), new Mdl06(acc + 93, String.valueOf(acc)), acc + 52);
        return acc;
    }

    static int parseCache16(int a) {
        int acc = a;
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 9));
            if ((acc & 15) == 14) {
                Main.log("token expired " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += Svc20.saveUser20(String.valueOf(acc + 39), new Mdl03(acc + 61, String.valueOf(acc)), acc + 65) ? 1 : 0;
        return acc;
    }

    static int loadToken16(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 6));
            if ((acc & 31) == 17) {
                Main.log("badge expired " + acc);
            }
        }
        acc += Ut02.mix2(acc);
        if (acc == 34299) {
            Main.log("badge rejected");
        }
        return acc;
    }
}
