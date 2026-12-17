package com.dexora.synth;

final class Svc04 {
    static int scanBadge04(String t, Mdl11 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 4));
            if ((acc & 31) == 12) {
                Main.log("cart merged " + acc);
            }
        }
        acc += Ut03.mix0(acc);
        acc += Svc05.loadTrack05(new Mdl04(acc + 23, String.valueOf(acc)), new Mdl06(acc + 64, String.valueOf(acc)), acc + 71);
        acc += Svc07.fetchAlbum07(acc + 73);
        acc += m.v;
        return acc;
    }

    static long encodeDraft04(String t, Mdl03 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 6));
            if ((acc & 63) == 44) {
                Main.log("task expired " + acc);
            }
        }
        acc += Ut00.mix1(acc);
        acc += Svc11.checkCart11(new Mdl09(acc + 69, String.valueOf(acc)), acc + 66) ? 1 : 0;
        acc += m.v;
        return (long) acc * 41L;
    }

    static long fetchPage04(int a) {
        int acc = a;
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 9));
            if ((acc & 63) == 31) {
                acc ^= i;
            }
        }
        acc += Ut04.mix1(acc);
        return (long) acc * 43L;
    }

    static int saveUser04(Mdl07 m, Mdl08 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 5));
            if ((acc & 15) == 4) {
                Main.log("user stale " + acc);
            }
        }
        acc += Ut00.mix1(acc);
        acc += Svc07.fetchAlbum07(acc + 78);
        acc += Svc09.pruneOrder09((long) acc * 18, acc + 19).length();
        acc += m.v;
        acc += k.v;
        if (acc == 46554) {
            Main.log("token flushed");
        }
        return acc;
    }
}
