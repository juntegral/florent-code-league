package m27burn;

import battlecode.common.*;

/**
 * Positive control for BcMeter and the log scanner (test fixture, never submitted).
 * Built by tools/check_parts.sh as a renamed copy of src/m27 with this file replacing RobotPlayer.
 *
 * On its own turns BURN_TURNS each robot prints "M27BURN start=<round>" and spins until the round changes,
 * which forces exactly one overrun; BcMeter must then print "M27OVR start=<same round> ... lost=1".
 * On turn EXC_TURN it prints "M27EXPECTEXC" and calls an action without its can-check so the engine throws;
 * the host must print "M27EXC". The turn numbers are arbitrary test points (any small distinct values work):
 * small so that most robots live long enough to reach them.
 * The king also builds rats (like the m27 host) so the control covers both unit types and their limits.
 */
public class RobotPlayer {
    static final int[] BURN_TURNS = {3, 7};
    static final int EXC_TURN = 5;
    static final String[] SECTIONS = {"turn"};
    static int turns;
    static int exceptions;

    public static void run(RobotController rc) {
        BcMeter.init(rc, SECTIONS);
        while (true) {
            BcMeter.turnStart();
            BcMeter.begin(0);
            try {
                turns++;
                for (int t : BURN_TURNS) {
                    if (turns == t) {
                        int r = rc.getRoundNum();
                        System.out.println("M27BURN start=" + r);
                        while (rc.getRoundNum() == r) {
                            // spin: the engine cuts the turn at the bytecode limit and resumes next round
                        }
                    }
                }
                if (rc.getType() == UnitType.RAT_KING && rc.isActionReady()) {
                    MapLocation here = rc.getLocation();
                    for (Direction d : Direction.allDirections()) {
                        MapLocation spot = here.add(d).add(d);
                        if (d != Direction.CENTER && rc.canBuildRat(spot)) {
                            rc.buildRat(spot);
                            break;
                        }
                    }
                }
                if (turns == EXC_TURN) {
                    System.out.println("M27EXPECTEXC");
                    // Far outside any build radius: the engine throws GameActionException.
                    rc.buildRat(new MapLocation(-1, -1));
                }
            } catch (Exception e) {
                exceptions++;
                System.out.println("M27EXC " + exceptions + " " + e);
            } finally {
                BcMeter.end(0);
                BcMeter.turnEnd();
                Clock.yield();
            }
        }
    }
}
