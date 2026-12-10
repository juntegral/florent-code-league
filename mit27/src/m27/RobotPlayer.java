package m27;

import battlecode.common.*;

/**
 * Test host for the game-independent parts (Rng, BcMeter) on the BC2026 API. Not a strategy: rats walk
 * forward and turn to a random direction when blocked; the king builds rats at a random free spot.
 * The behaviour exists only so the parts run under real engine load with many robots.
 *
 * Markers: every RNG-driven action sets the indicator string ("rng ..."); exceptions print "M27EXC".
 */
public class RobotPlayer {
    static final int S_TURN = 0;
    static final int S_ACT = 1;
    static final String[] SECTIONS = {"turn", "act"};

    /** One tag per random decision, so the decisions do not shift each other's draws (Rng.pick). */
    static final int TAG_TURN_DIR = 1;

    static final Direction[] DIRS = {
        Direction.NORTH, Direction.NORTHEAST, Direction.EAST, Direction.SOUTHEAST,
        Direction.SOUTH, Direction.SOUTHWEST, Direction.WEST, Direction.NORTHWEST,
    };

    static int exceptions;

    public static void run(RobotController rc) {
        BcMeter.init(rc, SECTIONS);
        while (true) {
            BcMeter.turnStart();
            BcMeter.begin(S_TURN);
            try {
                Rng.beginTurn(rc.getID(), rc.getRoundNum());
                BcMeter.begin(S_ACT);
                if (rc.getType() == UnitType.RAT_KING) {
                    king(rc);
                } else {
                    rat(rc);
                }
                BcMeter.end(S_ACT);
            } catch (Exception e) {
                exceptions++;
                System.out.println("M27EXC " + exceptions + " " + e);
                e.printStackTrace();
            } finally {
                BcMeter.end(S_TURN);
                BcMeter.turnEnd();
                Clock.yield();
            }
        }
    }

    static void rat(RobotController rc) throws GameActionException {
        if (rc.canMoveForward()) {
            rc.moveForward();
            return;
        }
        Direction d = DIRS[Rng.pick(TAG_TURN_DIR, DIRS.length)];
        if (rc.canTurn(d)) {
            rc.turn(d);
            rc.setIndicatorString("rng turn " + d);
        }
    }

    static void king(RobotController rc) throws GameActionException {
        if (!rc.isActionReady()) return;
        // Two steps out keeps the spot outside the king's own footprint and inside
        // RAT_KING_BUILD_DISTANCE_SQUARED (distance squared 4 or 8); canBuildRat checks the rest.
        Direction[] order = DIRS.clone();
        Rng.shuffle(order);
        MapLocation here = rc.getLocation();
        for (Direction d : order) {
            MapLocation spot = here.add(d).add(d);
            if (rc.canBuildRat(spot)) {
                rc.buildRat(spot);
                rc.setIndicatorString("rng build " + d);
                return;
            }
        }
    }
}
