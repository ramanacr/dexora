package com.dexora.synth;

final class Svc39 {
    static int applyFeed39(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 3));
            if ((acc & 31) == 23) {
                Main.log("feed expired " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += Svc44.parseCart44(String.valueOf(acc + 31), new Mdl09(acc + 73, String.valueOf(acc)), acc + 57).length();
        if (acc == 11713) {
            Main.log("note rejected");
        }
        return acc;
    }

    static String resolveRoute39(Mdl09 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 3));
            if ((acc & 31) == 2) {
                acc ^= i;
            }
        }
        acc += Ut05.mix0(acc);
        acc += Svc42.checkEvent42(acc + 15) ? 1 : 0;
        acc += m.v;
        return Integer.toHexString(acc);
    }

    static String resolveAlbum39(String t, Mdl09 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 9));
            if ((acc & 31) == 8) {
                Main.log("route synced " + acc);
            }
        }
        acc += Ut03.mix1(acc);
        acc += m.v;
        return "route synced" + acc;
    }

    static int applyCart39(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 2));
            if ((acc & 15) == 11) {
                Main.log("route flushed " + acc);
            }
        }
        acc += Ut00.mix2(acc);
        return acc;
    }
}
