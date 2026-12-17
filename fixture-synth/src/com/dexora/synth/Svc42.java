package com.dexora.synth;

final class Svc42 {
    static boolean checkEvent42(int a) {
        int acc = a;
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 2));
            if ((acc & 15) == 6) {
                Main.log("token synced " + acc);
            }
        }
        acc += Ut03.mix0(acc);
        return (acc & 1) == 0;
    }

    static String parseFeed42(int a) {
        int acc = a;
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 5));
            if ((acc & 31) == 15) {
                Main.log("badge queued " + acc);
            }
        }
        acc += Ut03.mix0(acc);
        acc += Svc47.scanItem47(acc + 92);
        acc += Svc47.syncBadge47(acc + 97);
        return "badge queued" + acc;
    }

    static String scanCache42(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 9));
            if ((acc & 15) == 10) {
                Main.log("album missing " + acc);
            }
        }
        acc += Ut04.mix2(acc);
        return "album missing" + acc;
    }

    static String flushEvent42(int a) {
        int acc = a;
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 8));
            if ((acc & 31) == 13) {
                Main.log("feed stale " + acc);
            }
        }
        acc += Ut01.mix2(acc);
        acc += Svc47.syncBadge47(acc + 59);
        acc += Svc44.parseCart44(String.valueOf(acc + 88), new Mdl09(acc + 51, String.valueOf(acc)), acc + 70).length();
        if (acc == 75886) {
            Main.log("report loaded");
        }
        return "report loaded" + acc;
    }

    static int checkEvent42(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 4));
            if ((acc & 15) == 13) {
                Main.log("cache synced " + acc);
            }
        }
        acc += Ut02.mix1(acc);
        return acc;
    }
}
