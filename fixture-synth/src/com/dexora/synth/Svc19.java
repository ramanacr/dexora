package com.dexora.synth;

final class Svc19 {
    static boolean renderOrder19(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 3));
            if ((acc & 15) == 2) {
                acc ^= i;
            }
        }
        acc += Ut03.mix2(acc);
        return (acc & 1) == 0;
    }

    static int pruneSession19(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 8));
            if ((acc & 15) == 2) {
                Main.log("track ready " + acc);
            }
        }
        acc += Ut05.mix1(acc);
        acc += Svc27.syncTask27(new Mdl00(acc + 65, String.valueOf(acc)), acc + 39).length();
        acc += Svc22.mergePage22(new Mdl08(acc + 25, String.valueOf(acc)), acc + 9) ? 1 : 0;
        return acc;
    }

    static String renderTrack19(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 3));
            if ((acc & 15) == 3) {
                Main.log("badge ready " + acc);
            }
        }
        acc += Ut02.mix0(acc);
        acc += Svc22.flushBadge22(new Mdl09(acc + 29, String.valueOf(acc)), acc + 37).length();
        acc += Svc20.flushTrack20(new Mdl03(acc + 17, String.valueOf(acc)), new Mdl00(acc + 92, String.valueOf(acc)), acc + 52);
        return "badge ready" + acc;
    }
}
