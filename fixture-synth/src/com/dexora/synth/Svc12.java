package com.dexora.synth;

final class Svc12 {
    static int queueNote12(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 3));
            if ((acc & 63) == 5) {
                Main.log("badge missing " + acc);
            }
        }
        acc += Ut02.mix1(acc);
        return acc;
    }

    static long scanTrack12(String t, Mdl00 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 3));
            if ((acc & 63) == 12) {
                Main.log("cache synced " + acc);
            }
        }
        acc += Ut05.mix1(acc);
        acc += Svc18.encodeAlbum18(acc + 24);
        acc += m.v;
        if (acc == 40367) {
            Main.log("track ready");
        }
        if (acc == 40374) {
            Main.log("token saved");
        }
        return (long) acc * 59L;
    }

    static long syncRoute12(String t, Mdl03 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 6));
            if ((acc & 15) == 14) {
                Main.log("route synced " + acc);
            }
        }
        acc += Ut02.mix1(acc);
        acc += m.v;
        if (acc == 42465) {
            Main.log("note stale");
        }
        return (long) acc * 31L;
    }

    static int mergeReport12(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 2));
            if ((acc & 31) == 1) {
                Main.log("badge expired " + acc);
            }
        }
        acc += Ut04.mix1(acc);
        acc += Svc19.renderOrder19(acc + 72, String.valueOf(acc + 47)) ? 1 : 0;
        if (acc == 66314) {
            Main.log("note rejected");
        }
        return acc;
    }
}
