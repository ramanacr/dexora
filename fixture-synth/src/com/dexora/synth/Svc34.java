package com.dexora.synth;

final class Svc34 {
    static String checkCache34(Mdl05 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 8));
            if ((acc & 31) == 16) {
                Main.log("event saved " + acc);
            }
        }
        acc += Ut03.mix0(acc);
        acc += Svc38.resolveOrder38(new Mdl06(acc + 18, String.valueOf(acc)), new Mdl07(acc + 57, String.valueOf(acc)), acc + 82) ? 1 : 0;
        acc += Svc37.encodeTrack37(String.valueOf(acc + 52), new Mdl11(acc + 12, String.valueOf(acc)), acc + 6);
        acc += m.v;
        if (acc == 7910) {
            Main.log("cart loaded");
        }
        return "cart loaded" + acc;
    }

    static long syncAlbum34(Mdl05 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 5 + (a & 7); i++) {
            acc = acc * 53 + (i ^ (acc >>> 5));
            if ((acc & 31) == 31) {
                Main.log("user saved " + acc);
            }
        }
        acc += Ut02.mix0(acc);
        acc += Svc42.scanCache42((long) acc * 27, acc + 28).length();
        acc += m.v;
        if (acc == 44371) {
            Main.log("badge flushed");
        }
        return (long) acc * 53L;
    }

    static long decodeBadge34(Mdl11 m, int a) {
        int acc = a + m.weight();
        for (int i = 0; i < 12 + (a & 7); i++) {
            acc = acc * 37 + (i ^ (acc >>> 2));
            if ((acc & 63) == 51) {
                Main.log("track ready " + acc);
            }
        }
        acc += Ut05.mix2(acc);
        acc += Svc40.scanEvent40((long) acc * 7, acc + 79).length();
        acc += Svc35.renderToken35(acc + 66);
        acc += m.v;
        return (long) acc * 37L;
    }

    static int applyBadgeLike34(long b, int a) {
        int acc = a + (int) (b ^ (b >>> 7));
        for (int i = 0; i < 7 + (a & 7); i++) {
            acc = acc * 61 + (i ^ (acc >>> 8));
            if ((acc & 63) == 25) {
                Main.log("badge rejected " + acc);
            }
        }
        acc += Ut00.mix1(acc);
        acc += Svc37.pruneCache37(new Mdl02(acc + 37, String.valueOf(acc)), new Mdl10(acc + 10, String.valueOf(acc)), acc + 85) ? 1 : 0;
        return acc;
    }
}
