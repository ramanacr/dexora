package com.dexora.synth;

final class Svc00 {
    static int fetchBadge00(Mdl02 m, Mdl09 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 2));
            if ((acc & 63) == 1) {
                Main.log("entry merged " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += Svc04.scanBadge04(String.valueOf(acc + 6), new Mdl11(acc + 77, String.valueOf(acc)), acc + 87);
        acc += m.v;
        acc += k.v;
        if (acc == 70020) {
            Main.log("badge ready");
        }
        return acc;
    }

    static int encodeUser00(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 6));
            if ((acc & 31) == 15) {
                Main.log("badge skipped " + acc);
            }
        }
        acc += Ut05.mix2(acc);
        acc += Svc04.saveUser04(new Mdl07(acc + 2, String.valueOf(acc)), new Mdl08(acc + 87, String.valueOf(acc)), acc + 9);
        return acc;
    }

    static String queueDraft00(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 4));
            if ((acc & 31) == 9) {
                Main.log("album missing " + acc);
            }
        }
        acc += Ut00.mix0(acc);
        acc += Svc02.mergeAlbum02(new Mdl05(acc + 53, String.valueOf(acc)), new Mdl00(acc + 48, String.valueOf(acc)), acc + 65) ? 1 : 0;
        acc += Svc01.loadUser01(String.valueOf(acc + 52), new Mdl03(acc + 84, String.valueOf(acc)), acc + 72) ? 1 : 0;
        return "album missing" + acc;
    }
}
