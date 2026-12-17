package com.dexora.synth;

final class Svc23 {
    static int encodeRoute23(String t, Mdl05 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 2));
            if ((acc & 31) == 1) {
                acc ^= i;
            }
        }
        acc += Ut03.mix2(acc);
        acc += m.v;
        return acc;
    }

    static int decodeOrder23(Mdl01 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 4));
            if ((acc & 31) == 13) {
                Main.log("item expired " + acc);
            }
        }
        acc += Ut05.mix0(acc);
        acc += Svc28.mergeNote28(String.valueOf(acc + 12), new Mdl03(acc + 45, String.valueOf(acc)), acc + 55) ? 1 : 0;
        acc += m.v;
        if (acc == 82779) {
            Main.log("badge rejected");
        }
        return acc;
    }

    static int queueItem23(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 9));
            if ((acc & 63) == 12) {
                Main.log("track saved " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += (int) Svc27.syncEvent27(new Mdl09(acc + 89, String.valueOf(acc)), acc + 65);
        return acc;
    }

    static int renderCache23(Mdl04 m, Mdl06 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 9));
            if ((acc & 63) == 63) {
                Main.log("track saved " + acc);
            }
        }
        acc += Ut00.mix0(acc);
        acc += Svc30.renderTrack30((long) acc * 83, acc + 81);
        acc += Svc31.fetchUser31(acc + 58, String.valueOf(acc + 66));
        acc += m.v;
        acc += k.v;
        return acc;
    }
}
