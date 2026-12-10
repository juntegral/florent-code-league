package m27;

/**
 * Deterministic random numbers keyed by (robot ID, round, purpose tag).
 *
 * Why (see mit27/PLAN.md, part 1):
 * - Same code + same map -> same game, so a replay can be re-run and a paired comparison of two commits
 *   differs only where the code differs.
 * - The stream is re-keyed every turn from (ID, round). A draw added or removed in one turn or in one
 *   component does not shift the random choices of later turns ("common random numbers"), which keeps the
 *   paired variance low when only one behaviour changes.
 * - Every robot gets its own stream. A shared constant seed (as in the example player's new Random(6147))
 *   makes every robot draw the same sequence, so their "random" choices are correlated.
 *
 * Constants: SplitMix64 (Steele, Lea, Flood 2014, "Fast Splittable Pseudorandom Number Generators",
 * OOPSLA; same values as java.util.SplittableRandom). mix() is a bijection on 64-bit values.
 * Static state is per robot in Battlecode (each robot has its own class instance), so no sharing occurs.
 */
public final class Rng {
    static final long GAMMA = 0x9E3779B97F4A7C15L;
    static final long M1 = 0xBF58476D1CE4E5B9L;
    static final long M2 = 0x94D049BB133111EBL;

    /** Key of the current turn: mix of the injective packing (id, round). */
    static long turnKey;
    /** Sequential state inside the turn. */
    static long state;

    private Rng() {}

    static long mix(long z) {
        z = (z ^ (z >>> 30)) * M1;
        z = (z ^ (z >>> 27)) * M2;
        return z ^ (z >>> 31);
    }

    /** Call once at the start of every turn. Distinct (id, round) pairs give distinct keys. */
    public static void beginTurn(int robotId, int round) {
        turnKey = mix(((long) robotId << 32) | (round & 0xFFFFFFFFL));
        state = turnKey;
    }

    /** Next 64 random bits of this turn's sequential stream. */
    public static long nextLong() {
        state += GAMMA;
        return mix(state);
    }

    /** Uniform int in [0, bound), bound > 0, from the sequential stream. */
    public static int nextInt(int bound) {
        return below(nextLong(), bound);
    }

    /** True with probability num/den (0 <= num <= den, den > 0), from the sequential stream. */
    public static boolean chance(int num, int den) {
        return below(nextLong(), den) < num;
    }

    /**
     * Uniform int in [0, bound) that depends only on (robot, round, tag): independent of how many other
     * draws happened this turn. Use one tag per decision so decisions do not disturb each other.
     */
    public static int pick(int tag, int bound) {
        return below(mix(turnKey ^ mix(GAMMA * (tag + 1L))), bound);
    }

    /** In-place Fisher-Yates shuffle from the sequential stream. */
    public static void shuffle(Object[] a) {
        for (int i = a.length - 1; i > 0; i--) {
            int j = nextInt(i + 1);
            Object t = a[i];
            a[i] = a[j];
            a[j] = t;
        }
    }

    /**
     * Map 64 random bits to [0, bound) without modulo bias: take 31 bits and reject the lowest
     * (2^31 mod bound) values, so the accepted count is a multiple of bound. Rejection probability is
     * below bound / 2^31; a rejected value is re-mixed rather than drawn, so the stream length is unchanged.
     */
    static int below(long r, int bound) {
        if (bound <= 0) throw new IllegalArgumentException("bound must be positive");
        int threshold = (int) ((1L << 31) % bound);
        int x = (int) (r >>> 33);
        while (x < threshold) {
            r = mix(r + GAMMA);
            x = (int) (r >>> 33);
        }
        return x % bound;
    }
}
