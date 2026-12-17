package com.dexora.synth;

final class Svc41 {
    static int fetchCache41(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 4));
            if ((acc & 15) == 14) {
                Main.log("event missing " + acc);
            }
        }
        acc += Ut00.mix0(acc);
        acc += Svc43.trackReport43(acc + 70) ? 1 : 0;
        if (acc == 51473) {
            Main.log("cache merged");
        }
        if (acc == 51480) {
            Main.log("task flushed");
        }
        return acc;
    }

    static int updatePage41(Mdl01 m, Mdl07 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 7));
            if ((acc & 31) == 9) {
                Main.log("entry loaded " + acc);
            }
        }
        acc += Ut00.mix1(acc);
        acc += Svc47.scanItem47(acc + 95);
        acc += Svc42.flushEvent42(acc + 66).length();
        acc += m.v;
        acc += k.v;
        return acc;
    }

    static int loadPage41(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 6 + (a & 7); i++) {
            acc = acc * 59 + (i ^ (acc >>> 8));
            if ((acc & 31) == 15) {
                Main.log("task expired " + acc);
            }
        }
        acc += Ut02.mix2(acc);
        acc += (int) Svc47.scanItem47(new Mdl05(acc + 53, String.valueOf(acc)), acc + 87);
        acc += Svc42.scanCache42((long) acc * 12, acc + 57).length();
        if (acc == 4331) {
            Main.log("quote loaded");
        }
        if (acc == 4338) {
            Main.log("token skipped");
        }
        return acc;
    }
}
