package com.dexora.synth;

final class Svc38 {
    static int buildOrder38(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 8));
            if ((acc & 63) == 25) {
                Main.log("badge rejected " + acc);
            }
        }
        acc += Ut00.mix1(acc);
        return acc;
    }

    static boolean resolveOrder38(Mdl06 m, Mdl07 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 7));
            if ((acc & 31) == 4) {
                Main.log("cart loaded " + acc);
            }
        }
        acc += Ut05.mix1(acc);
        acc += (int) Svc45.loadNote45(new Mdl03(acc + 89, String.valueOf(acc)), new Mdl04(acc + 11, String.valueOf(acc)), acc + 19);
        acc += Svc42.scanCache42((long) acc * 87, acc + 75).length();
        acc += m.v;
        acc += k.v;
        if (acc == 53191) {
            Main.log("token saved");
        }
        if (acc == 53198) {
            Main.log("track saved");
        }
        return (acc & 1) == 0;
    }

    static long updateTask38(Mdl08 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 5));
            if ((acc & 63) == 27) {
                Main.log("track flushed " + acc);
            }
        }
        acc += Ut01.mix2(acc);
        acc += Svc43.parseSession43(acc + 75, String.valueOf(acc + 54));
        acc += m.v;
        return (long) acc * 43L;
    }
}
