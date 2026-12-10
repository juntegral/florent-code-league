package m27;

import battlecode.common.Clock;
import battlecode.common.RobotController;

/**
 * Bytecode instrumentation: per-section counters and turn-overrun detection.
 *
 * Why (see mit27/PLAN.md, part 2):
 * - A turn that exceeds the unit's bytecode limit is cut off and resumes in the next round, so the robot
 *   silently loses a turn and acts on stale state. The engine does not tell the bot; this class does.
 * - Per-section costs tell which part to make cheaper before adding features (BFS, sensing loops).
 *
 * Numbers: the limit is read from the engine at run time (UnitType.getBytecodeLimit()); the meter's own
 * cost is measured at init and subtracted. Logging is event-driven (a new per-section maximum or a new
 * minimum headroom), so no print interval is chosen: in a sequence of n turns the expected number of new
 * records is about ln(n) (harmonic number), i.e. about 8 for 2,000 rounds.
 *
 * Markers: on an overrun the robot prints "M27OVR ..." and sets its indicator string, so the replay shows it.
 */
public final class BcMeter {
    static RobotController rc;
    static int limit;
    static String[] names;
    static int[] startBc;
    static int[] total;
    static int[] calls;
    static int[] max;
    static int overhead;
    static int turnRound;
    /** Rounds lost to overruns so far (a turn that ends k rounds late loses k turns). */
    public static int overrunRounds;
    /** Smallest bytecodes left at the end of a turn that did not overrun. */
    public static int minHeadroom = Integer.MAX_VALUE;

    private BcMeter() {}

    /** Call once at robot start. sectionNames defines the section ids 0..n-1. */
    public static void init(RobotController r, String[] sectionNames) {
        rc = r;
        limit = r.getType().getBytecodeLimit();
        names = sectionNames;
        int n = sectionNames.length;
        startBc = new int[n];
        total = new int[n];
        calls = new int[n];
        max = new int[n];
        // Self-calibration: the cost of an empty begin/end pair as seen by the delta itself.
        begin(0);
        overhead = delta(0);
    }

    /** Call at the start of every turn, before any section. */
    public static void turnStart() {
        turnRound = rc.getRoundNum();
    }

    public static void begin(int sec) {
        startBc[sec] = Clock.getBytecodeNum();
    }

    /**
     * Bytecodes since begin(sec), minus the meter's own cost. If the count went down, the section crossed
     * into the next turn: add one limit. A section spanning two or more turn ends is undercounted, but that
     * turn is already reported as an overrun by turnEnd().
     */
    static int delta(int sec) {
        int d = Clock.getBytecodeNum() - startBc[sec];
        if (d < 0) d += limit;
        d -= overhead;
        return d < 0 ? 0 : d;
    }

    public static void end(int sec) {
        int d = delta(sec);
        total[sec] += d;
        calls[sec]++;
        if (d > max[sec]) {
            max[sec] = d;
            System.out.println("M27SEC " + names[sec] + " max=" + d + " limit=" + limit + " oh=" + overhead + " r=" + turnRound);
        }
    }

    /** Call right before Clock.yield(). Detects whether this turn ran past its round. */
    public static void turnEnd() {
        int now = rc.getRoundNum();
        if (now != turnRound) {
            int lost = now - turnRound;
            overrunRounds += lost;
            String msg = "M27OVR start=" + turnRound + " now=" + now + " lost=" + lost + " total=" + overrunRounds;
            System.out.println(msg);
            rc.setIndicatorString(msg);
            return;
        }
        int left = Clock.getBytecodesLeft();
        if (left < minHeadroom) {
            minHeadroom = left;
            System.out.println("M27HEAD left=" + left + " limit=" + limit + " r=" + turnRound);
        }
    }

    /** Mean cost of a section so far (0 if never run). */
    public static int mean(int sec) {
        return calls[sec] == 0 ? 0 : total[sec] / calls[sec];
    }

    public static int max(int sec) {
        return max[sec];
    }

    public static int overhead() {
        return overhead;
    }
}
