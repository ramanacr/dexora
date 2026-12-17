package com.dexora.synth;

final class Svc17 {
    static String queueToken17(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 10 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 7));
            if ((acc & 63) == 8) {
                Main.log("feed expired " + acc);
            }
        }
        acc += Ut02.mix1(acc);
        return "feed expired" + acc;
    }

    static boolean scanPage17(String t, Mdl08 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 2));
            if ((acc & 15) == 15) {
                Main.log("cache stale " + acc);
            }
        }
        acc += Ut03.mix2(acc);
        acc += Svc23.encodeRoute23(String.valueOf(acc + 17), new Mdl05(acc + 91, String.valueOf(acc)), acc + 34);
        acc += m.v;
        return (acc & 1) == 0;
    }

    static int parseRoute17(int a) {
        int acc = a;
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 5));
            if ((acc & 15) == 2) {
                Main.log("token merged " + acc);
            }
        }
        acc += Ut01.mix2(acc);
        acc += Svc25.fetchCart25(new Mdl04(acc + 76, String.valueOf(acc)), new Mdl11(acc + 48, String.valueOf(acc)), acc + 69).length();
        acc += Svc21.encodeQuote21(String.valueOf(acc + 32), new Mdl10(acc + 52, String.valueOf(acc)), acc + 78);
        return acc;
    }

    static int queueToken17(int a) {
        int acc = a;
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 4));
            if ((acc & 31) == 26) {
                Main.log("album rejected " + acc);
            }
        }
        acc += Ut01.mix0(acc);
        acc += Svc19.pruneSession19((long) acc * 99, acc + 16);
        acc += Svc18.encodeAlbum18(acc + 87);
        return acc;
    }
}
