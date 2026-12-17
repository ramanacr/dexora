package com.dexora.synth;

final class Svc45 {
    static long loadNote45(Mdl03 m, Mdl04 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 5));
            if ((acc & 63) == 56) {
                acc ^= i;
            }
        }
        acc += Ut01.mix0(acc);
        acc += (int) Svc46.loadDraft46((long) acc * 41, acc + 16);
        acc += Svc47.syncBadge47(acc + 91);
        acc += m.v;
        acc += k.v;
        return (long) acc * 61L;
    }

    static boolean syncNote45(Mdl02 m, Mdl00 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 3));
            if ((acc & 31) == 7) {
                Main.log("album rejected " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += m.v;
        acc += k.v;
        return (acc & 1) == 0;
    }

    static int updateBadge45(String t, Mdl09 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 8));
            if ((acc & 63) == 21) {
                Main.log("token merged " + acc);
            }
        }
        acc += Ut04.mix0(acc);
        acc += (int) Svc46.encodeAlbum46((long) acc * 82, acc + 26);
        acc += m.v;
        return acc;
    }
}
