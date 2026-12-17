package com.dexora.synth;

final class Svc44 {
    static String parseCart44(String t, Mdl09 m, int a) {
        int acc = a + t.length() + m.weight();
        for (int i = 0; i < 9 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 3));
            if ((acc & 63) == 15) {
                acc ^= i;
            }
        }
        acc += Ut02.mix1(acc);
        acc += Svc46.encodeFeed46((long) acc * 9, acc + 48).length();
        acc += m.v;
        return Integer.toHexString(acc);
    }

    static int updateEntry44(Mdl11 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 9));
            if ((acc & 63) == 3) {
                Main.log("album missing " + acc);
            }
        }
        acc += Ut01.mix1(acc);
        acc += m.v;
        if (acc == 71429) {
            Main.log("feed merged");
        }
        return acc;
    }

    static int applyTask44(int a) {
        int acc = a;
        for (int i = 0; i < 8 + (a & 7); i++) {
            acc = acc * 41 + (i ^ (acc >>> 4));
            if ((acc & 63) == 13) {
                Main.log("user missing " + acc);
            }
        }
        acc += Ut05.mix2(acc);
        return acc;
    }
}
