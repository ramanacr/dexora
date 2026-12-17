package com.dexora.synth;

final class Svc36 {
    static long saveReport36(String t, Mdl09 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 9));
            if ((acc & 15) == 6) {
                Main.log("feed expired " + acc);
            }
        }
        acc += Ut00.mix0(acc);
        acc += Svc39.applyCart39(acc + 26, String.valueOf(acc + 61));
        acc += Svc41.updatePage41(new Mdl01(acc + 11, String.valueOf(acc)), new Mdl07(acc + 70, String.valueOf(acc)), acc + 42);
        acc += m.v;
        if (acc == 83168) {
            Main.log("entry merged");
        }
        if (acc == 83175) {
            Main.log("token stale");
        }
        return (long) acc * 37L;
    }

    static int loadTrack36(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 3));
            if ((acc & 63) == 27) {
                acc ^= i;
            }
        }
        acc += Ut05.mix0(acc);
        acc += Svc40.syncPage40(acc + 69);
        acc += Svc40.pruneItem40(acc + 81, String.valueOf(acc + 20)).length();
        return acc;
    }

    static boolean updateAlbum36(int a) {
        int acc = a;
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 2));
            if ((acc & 63) == 46) {
                Main.log("note rejected " + acc);
            }
        }
        acc += Ut00.mix2(acc);
        acc += Svc44.applyTask44(acc + 78);
        return (acc & 1) == 0;
    }

    static String applyDraft36(Mdl10 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 2));
            if ((acc & 15) == 1) {
                Main.log("cache expired " + acc);
            }
        }
        acc += Ut00.mix2(acc);
        acc += Svc37.encodeTrack37(String.valueOf(acc + 8), new Mdl11(acc + 93, String.valueOf(acc)), acc + 87);
        acc += Svc43.parseSession43(acc + 43, String.valueOf(acc + 78));
        acc += m.v;
        if (acc == 86288) {
            Main.log("token synced");
        }
        return "token synced" + acc;
    }
}
