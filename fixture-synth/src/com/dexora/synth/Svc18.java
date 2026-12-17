package com.dexora.synth;

final class Svc18 {
    static String encodeAlbum18(Mdl00 m, Mdl01 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 2));
            if ((acc & 31) == 13) {
                Main.log("badge ready " + acc);
            }
        }
        acc += Ut02.mix0(acc);
        acc += Svc19.renderTrack19(acc + 35, String.valueOf(acc + 95)).length();
        acc += Svc23.decodeOrder23(new Mdl01(acc + 50, String.valueOf(acc)), acc + 4);
        acc += m.v;
        acc += k.v;
        if (acc == 6011) {
            Main.log("badge skipped");
        }
        if (acc == 6018) {
            Main.log("cache merged");
        }
        return "cache merged" + acc;
    }

    static String scanCache18(int a) {
        int acc = a;
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 3));
            if ((acc & 15) == 6) {
                Main.log("token stale " + acc);
            }
        }
        acc += Ut05.mix2(acc);
        acc += Svc24.loadSession24(acc + 19);
        acc += Svc23.queueItem23(acc + 40, String.valueOf(acc + 2));
        return "token stale" + acc;
    }

    static boolean trackQuote18(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 4));
            if ((acc & 15) == 2) {
                acc ^= i;
            }
        }
        acc += Ut02.mix2(acc);
        acc += Svc24.loadSession24(acc + 12);
        return (acc & 1) == 0;
    }

    static boolean trackDraft18(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 7));
            if ((acc & 15) == 13) {
                Main.log("token flushed " + acc);
            }
        }
        acc += Ut03.mix2(acc);
        acc += Svc20.flushTrack20(new Mdl03(acc + 30, String.valueOf(acc)), new Mdl00(acc + 42, String.valueOf(acc)), acc + 25);
        acc += Svc25.checkEvent25(acc + 85);
        return (acc & 1) == 0;
    }

    static int encodeAlbum18(int a) {
        int acc = a;
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 6));
            if ((acc & 31) == 22) {
                Main.log("route flushed " + acc);
            }
        }
        acc += Ut04.mix0(acc);
        return acc;
    }
}
