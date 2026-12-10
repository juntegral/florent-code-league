package m27;

import static org.junit.Assert.*;

import java.util.HashSet;
import org.junit.Test;

/**
 * Unit tests for Rng (plain JVM, no engine). Uniformity uses a chi-square test whose critical value is the
 * 0.999 quantile from the Wilson-Hilferty approximation, so each test has a false-alarm rate near 0.1%.
 * The draws are deterministic, so a pass or fail is reproducible.
 */
public class RngTest {

    /** Wilson-Hilferty approximation of the chi-square quantile with k degrees of freedom; z = normal quantile. */
    static double chi2Quantile(int k, double z) {
        double a = 2.0 / (9.0 * k);
        double t = 1 - a + z * Math.sqrt(a);
        return k * t * t * t;
    }

    /** Normal 0.999 quantile. */
    static final double Z999 = 3.090232;

    static double chi2(long[] counts, double expected) {
        double s = 0;
        for (long c : counts) s += (c - expected) * (c - expected) / expected;
        return s;
    }

    @Test
    public void sameKeySameDraws() {
        Rng.beginTurn(17, 250);
        long a1 = Rng.nextLong(), a2 = Rng.nextLong();
        int p1 = Rng.pick(3, 1000);
        Rng.beginTurn(17, 250);
        assertEquals(a1, Rng.nextLong());
        assertEquals(a2, Rng.nextLong());
        assertEquals(p1, Rng.pick(3, 1000));
    }

    @Test
    public void distinctRobotsAndRoundsGetDistinctStreams() {
        HashSet<Long> seen = new HashSet<>();
        int n = 0;
        for (int id = 10000; id < 10200; id++) {
            for (int round = 1; round <= 2000; round += 7) {
                Rng.beginTurn(id, round);
                seen.add(Rng.nextLong());
                n++;
            }
        }
        assertEquals("first draws collide across (id, round)", n, seen.size());
    }

    @Test
    public void pickDoesNotDependOnOtherDraws() {
        Rng.beginTurn(5, 9);
        int before = Rng.pick(1, 8);
        for (int i = 0; i < 13; i++) Rng.nextLong();
        assertEquals(before, Rng.pick(1, 8));
    }

    @Test
    public void pickTagsDiffer() {
        // Across many turns, two tags must not always agree (they would if the tag were ignored).
        int agree = 0, n = 2000;
        for (int r = 1; r <= n; r++) {
            Rng.beginTurn(42, r);
            if (Rng.pick(1, 8) == Rng.pick(2, 8)) agree++;
        }
        assertTrue("tags look identical: " + agree, agree < n / 4);
    }

    @Test
    public void nextIntUniform() {
        int[] bounds = {2, 3, 7, 8, 100};
        for (int bound : bounds) {
            long[] counts = new long[bound];
            int draws = 2000 * bound;
            Rng.beginTurn(1234, 1);
            for (int i = 0; i < draws; i++) counts[Rng.nextInt(bound)]++;
            double x = chi2(counts, (double) draws / bound);
            assertTrue("bound " + bound + " chi2 " + x, x < chi2Quantile(bound - 1, Z999));
        }
    }

    @Test
    public void pickUniformAcrossRobotsAndRounds() {
        int bound = 8;
        long[] counts = new long[bound];
        int draws = 0;
        for (int id = 1; id <= 40; id++) {
            for (int r = 1; r <= 500; r++) {
                Rng.beginTurn(id, r);
                counts[Rng.pick(1, bound)]++;
                draws++;
            }
        }
        double x = chi2(counts, (double) draws / bound);
        assertTrue("chi2 " + x, x < chi2Quantile(bound - 1, Z999));
    }

    @Test
    public void largeBoundHasNoModuloBias() {
        // With bound = 3 * 2^29, plain (31 bits % bound) would put twice the mass on [0, 2^29).
        int bound = 3 << 29;
        int lowHalf = 1 << 29;
        int n = 60000, low = 0;
        Rng.beginTurn(7, 7);
        for (int i = 0; i < n; i++) if (Rng.nextInt(bound) < lowHalf) low++;
        // Unbiased: p = 1/3; biased: p = 1/2. Accept within 4 standard deviations of 1/3.
        double sd = Math.sqrt(n * (1.0 / 3) * (2.0 / 3));
        assertTrue("low=" + low, Math.abs(low - n / 3.0) < 4 * sd);
    }

    @Test
    public void shuffleUniformOverPermutations() {
        long[] counts = new long[6];
        int n = 60000;
        Rng.beginTurn(99, 1);
        for (int i = 0; i < n; i++) {
            Integer[] a = {0, 1, 2};
            Rng.shuffle(a);
            counts[a[0] * 2 + (a[1] > a[2] ? 1 : 0)]++;
        }
        double x = chi2(counts, n / 6.0);
        assertTrue("chi2 " + x, x < chi2Quantile(5, Z999));
    }

    @Test
    public void chanceRate() {
        int n = 40000, hits = 0;
        Rng.beginTurn(3, 3);
        for (int i = 0; i < n; i++) if (Rng.chance(1, 4)) hits++;
        double sd = Math.sqrt(n * 0.25 * 0.75);
        assertTrue("hits=" + hits, Math.abs(hits - n / 4.0) < 4 * sd);
    }

    @Test(expected = IllegalArgumentException.class)
    public void zeroBoundRejected() {
        Rng.nextInt(0);
    }
}
