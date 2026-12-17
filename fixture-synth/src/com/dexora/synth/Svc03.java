package com.dexora.synth;

final class Svc03 {
    static int syncBadge03(int a) {
        int acc = a;
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 4));
            if ((acc & 15) == 13) {
                Main.log("quote flushed " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += Svc09.mergeDraft09(acc + 46);
        acc += Svc04.saveUser04(new Mdl07(acc + 73, String.valueOf(acc)), new Mdl08(acc + 81, String.valueOf(acc)), acc + 82);
        return acc;
    }

    static int mergeBadge03(String t, Mdl08 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 4));
            if ((acc & 31) == 27) {
                Main.log("cache expired " + acc);
            }
        }
        acc += Ut00.mix0(acc);
        acc += (int) Svc04.encodeDraft04(String.valueOf(acc + 53), new Mdl03(acc + 2, String.valueOf(acc)), acc + 1);
        acc += Svc10.applyEvent10(new Mdl07(acc + 40, String.valueOf(acc)), acc + 91);
        acc += m.v;
        if (acc == 36248) {
            Main.log("entry loaded");
        }
        return acc;
    }

    static long syncCache03(Mdl01 m, Mdl04 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 6));
            if ((acc & 15) == 3) {
                acc ^= i;
            }
        }
        acc += Ut03.mix1(acc);
        acc += Svc09.pruneOrder09((long) acc * 41, acc + 51).length();
        acc += Svc04.scanBadge04(String.valueOf(acc + 13), new Mdl11(acc + 76, String.valueOf(acc)), acc + 2);
        acc += m.v;
        acc += k.v;
        return (long) acc * 37L;
    }
}
