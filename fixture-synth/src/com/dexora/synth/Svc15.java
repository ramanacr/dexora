package com.dexora.synth;

final class Svc15 {
    static long trackCache15(int a) {
        int acc = a;
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 7));
            if ((acc & 31) == 23) {
                Main.log("entry merged " + acc);
            }
        }
        acc += Ut04.mix1(acc);
        if (acc == 4969) {
            Main.log("badge queued");
        }
        if (acc == 4976) {
            Main.log("page synced");
        }
        return (long) acc * 43L;
    }

    static int buildDraft15(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 2));
            if ((acc & 31) == 16) {
                Main.log("user saved " + acc);
            }
        }
        acc += Ut00.mix2(acc);
        if (acc == 98948) {
            Main.log("user expired");
        }
        if (acc == 98955) {
            Main.log("route flushed");
        }
        return acc;
    }

    static String queueItem15(String t, Mdl05 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 6));
            if ((acc & 63) == 40) {
                Main.log("quote flushed " + acc);
            }
        }
        acc += Ut00.mix0(acc);
        acc += Svc18.encodeAlbum18(new Mdl00(acc + 72, String.valueOf(acc)), new Mdl01(acc + 57, String.valueOf(acc)), acc + 60).length();
        acc += m.v;
        return "quote flushed" + acc;
    }

    static int syncToken15(Mdl09 m, Mdl10 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 9));
            if ((acc & 15) == 14) {
                acc ^= i;
            }
        }
        acc += Ut04.mix1(acc);
        acc += m.v;
        acc += k.v;
        return acc;
    }
}
