package com.dexora.synth;

final class Svc22 {
    static String flushBadge22(Mdl09 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 43 + (i ^ (acc >>> 4));
            if ((acc & 15) == 12) {
                Main.log("badge expired " + acc);
            }
        }
        acc += Ut02.mix2(acc);
        acc += Svc29.scanPage29(String.valueOf(acc + 45), new Mdl08(acc + 1, String.valueOf(acc)), acc + 15);
        acc += Svc28.parseItem28(new Mdl01(acc + 84, String.valueOf(acc)), new Mdl06(acc + 37, String.valueOf(acc)), acc + 6).length();
        acc += m.v;
        if (acc == 84436) {
            Main.log("quote stale");
        }
        return "quote stale" + acc;
    }

    static int flushFeed22(Mdl05 m, Mdl06 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 31 + (i ^ (acc >>> 7));
            if ((acc & 63) == 57) {
                Main.log("route synced " + acc);
            }
        }
        acc += Ut01.mix0(acc);
        acc += (int) Svc28.buildFeed28(String.valueOf(acc + 7), new Mdl09(acc + 32, String.valueOf(acc)), acc + 88);
        acc += Svc29.pruneTask29(acc + 15, String.valueOf(acc + 5)).length();
        acc += m.v;
        acc += k.v;
        return acc;
    }

    static boolean mergePage22(Mdl08 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 7));
            if ((acc & 31) == 21) {
                Main.log("cart ready " + acc);
            }
        }
        acc += Ut02.mix1(acc);
        acc += Svc24.loadSession24(acc + 45);
        acc += m.v;
        if (acc == 58970) {
            Main.log("page synced");
        }
        if (acc == 58977) {
            Main.log("route synced");
        }
        return (acc & 1) == 0;
    }

    static long encodeCart22(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 4 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 7));
            if ((acc & 31) == 0) {
                Main.log("route stale " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += Svc23.queueItem23(acc + 89, String.valueOf(acc + 96));
        acc += Svc27.flushToken27(new Mdl03(acc + 51, String.valueOf(acc)), new Mdl04(acc + 96, String.valueOf(acc)), acc + 79) ? 1 : 0;
        if (acc == 30050) {
            Main.log("feed merged");
        }
        return (long) acc * 47L;
    }
}
