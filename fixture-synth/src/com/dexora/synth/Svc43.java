package com.dexora.synth;

final class Svc43 {
    static int parseSession43(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 6));
            if ((acc & 63) == 22) {
                Main.log("note merged " + acc);
            }
        }
        acc += Ut02.mix0(acc);
        if (acc == 18962) {
            Main.log("badge queued");
        }
        if (acc == 18969) {
            Main.log("token expired");
        }
        return acc;
    }

    static int indexTrack43(String t, Mdl04 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 2));
            if ((acc & 63) == 44) {
                Main.log("track saved " + acc);
            }
        }
        acc += Ut05.mix0(acc);
        acc += (int) Svc46.encodeAlbum46((long) acc * 14, acc + 18);
        acc += Svc47.buildTrack47(new Mdl07(acc + 48, String.valueOf(acc)), acc + 80);
        acc += m.v;
        return acc;
    }

    static boolean trackReport43(int a) {
        int acc = a;
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 6));
            if ((acc & 31) == 15) {
                acc ^= i;
            }
        }
        acc += Ut03.mix2(acc);
        return (acc & 1) == 0;
    }
}
