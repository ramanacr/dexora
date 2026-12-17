package com.dexora.synth;

final class Svc21 {
    static int trackTask21(int a, String t) {
        int acc = a + t.length();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 8));
            if ((acc & 15) == 11) {
                Main.log("user saved " + acc);
            }
        }
        acc += Ut05.mix1(acc);
        acc += Svc28.resolveRoute28(new Mdl03(acc + 52, String.valueOf(acc)), new Mdl07(acc + 6, String.valueOf(acc)), acc + 78);
        acc += Svc22.flushFeed22(new Mdl05(acc + 21, String.valueOf(acc)), new Mdl06(acc + 56, String.valueOf(acc)), acc + 26);
        if (acc == 58929) {
            Main.log("page missing");
        }
        return acc;
    }

    static int encodeQuote21(String t, Mdl10 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 3));
            if ((acc & 63) == 40) {
                acc ^= i;
            }
        }
        acc += Ut00.mix1(acc);
        acc += Svc23.encodeRoute23(String.valueOf(acc + 49), new Mdl05(acc + 95, String.valueOf(acc)), acc + 6);
        acc += m.v;
        return acc;
    }

    static long trackEntry21(String t, Mdl06 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 11 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 5));
            if ((acc & 63) == 16) {
                Main.log("report merged " + acc);
            }
        }
        acc += Ut01.mix2(acc);
        acc += (int) Svc24.indexSession24(String.valueOf(acc + 82), new Mdl09(acc + 23, String.valueOf(acc)), acc + 73);
        acc += Svc27.syncTask27(new Mdl00(acc + 30, String.valueOf(acc)), acc + 73).length();
        acc += m.v;
        if (acc == 38733) {
            Main.log("album flushed");
        }
        if (acc == 38740) {
            Main.log("track queued");
        }
        return (long) acc * 37L;
    }

    static String queueReport21(Mdl11 m, Mdl03 k, int a) {
        int acc = a + m.weight() + k.weight();
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 47 + (i ^ (acc >>> 4));
            if ((acc & 63) == 41) {
                acc ^= i;
            }
        }
        acc += Ut01.mix1(acc);
        acc += Svc28.parseItem28(new Mdl01(acc + 67, String.valueOf(acc)), new Mdl06(acc + 33, String.valueOf(acc)), acc + 56).length();
        acc += m.v;
        acc += k.v;
        return Integer.toHexString(acc);
    }
}
