package com.dexora.synth;

final class Svc32 {
    static boolean loadItem32(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 7));
            if ((acc & 31) == 9) {
                Main.log("cache synced " + acc);
            }
        }
        acc += Ut00.mix1(acc);
        acc += (int) Svc33.syncEntry33(acc + 19, String.valueOf(acc + 38));
        acc += Svc39.applyFeed39((long) acc * 50, acc + 24);
        if (acc == 51477) {
            Main.log("entry loaded");
        }
        if (acc == 51484) {
            Main.log("track flushed");
        }
        return (acc & 1) == 0;
    }

    static long pruneNote32(int a) {
        int acc = a;
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 2));
            if ((acc & 31) == 13) {
                Main.log("entry loaded " + acc);
            }
        }
        acc += Ut03.mix0(acc);
        acc += (int) Svc40.indexQuoteLike40(acc + 14);
        acc += Svc35.buildCache35(new Mdl10(acc + 93, String.valueOf(acc)), new Mdl07(acc + 40, String.valueOf(acc)), acc + 96);
        if (acc == 86977) {
            Main.log("report merged");
        }
        return (long) acc * 31L;
    }

    static long buildCart32(Mdl09 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 4));
            if ((acc & 15) == 14) {
                acc ^= i;
            }
        }
        acc += Ut02.mix0(acc);
        acc += Svc37.parseToken37(String.valueOf(acc + 24), new Mdl03(acc + 83, String.valueOf(acc)), acc + 46).length();
        acc += (int) Svc38.updateTask38(new Mdl08(acc + 41, String.valueOf(acc)), acc + 30);
        acc += m.v;
        return (long) acc * 43L;
    }

    static long applyCart32(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 5));
            if ((acc & 63) == 63) {
                Main.log("task loaded " + acc);
            }
        }
        acc += Ut00.mix2(acc);
        acc += Svc34.applyBadgeLike34((long) acc * 73, acc + 48);
        if (acc == 70572) {
            Main.log("user missing");
        }
        return (long) acc * 47L;
    }
}
