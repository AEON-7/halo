"""B5 Playable HTML5 games (effort 0.9, 16k) for eval v7 FINAL: 30 NEW games, each with real keyboard/mouse control checks and one pure rule hook.
Games avoid every eval-v6 and discovery-sweep game."""
import math, json
from common import HSUF, E
GCON = ("Checker interface: window.game must exist as soon as the page has loaded. The round starts immediately with no menu, splash screen or "
        "click-to-begin, key input is listened for on window, and calling game.reset() restarts play at once with the score back at 0. "
        "game.getState() returns a plain object that always includes at least these live fields.")
T = []
def add(i, body, state, controls, hook, probes):
    T.append(dict(id=i, block="B5", domain="html_games", kind="html_game", prompt=body + " " + GCON + " State fields: " + state + " " + hook + " " + HSUF, controls=controls, probes=probes, has_score="score" in state.split("}")[0]))
H = lambda k, ms, path, op: dict(t="hold", key=k, ms=ms, path=path, op=op)
TP = lambda k, path, op, val=None: dict(t="tap", key=k, path=path, op=op, val=val)
CL = lambda fx, fy, path, op="inc": dict(t="click", fx=fx, fy=fy, path=path, op=op)
DR = lambda a, b, c, d, path, op="changed": dict(t="drag", p=(a, b, c, d), path=path, op=op)
MV = lambda fx, fy, path, op="changed": dict(t="move", fx=fx, fy=fy, path=path, op=op)
J = json.dumps
def call(fn, *a): return "game.%s(%s)" % (fn, ",".join(J(x) for x in a))
def P(fn, cases, rel=1e-9): return [E(call(fn, *a), v, rel) for a, v in cases]
def slide_left(row):
    v = [x for x in row if x]; out = []; i = 0
    while i < len(v):
        if i + 1 < len(v) and v[i] == v[i + 1]: out.append(2 * v[i]); i += 2
        else: out.append(v[i]); i += 1
    return out + [0] * (len(row) - len(out))
def adj(g, r, c): return sum(g[i][j] for i in range(max(0, r - 1), min(len(g), r + 2)) for j in range(max(0, c - 1), min(len(g[0]), c + 2)) if (i, j) != (r, c))
def curl(m, t): return sum(1 for x in m if x < min(t)) if min(m) < min(t) else 0
def solvable(ts): v = [x for x in ts if x]; return sum(1 for i in range(len(v)) for j in range(i + 1, len(v)) if v[i] > v[j]) % 2 == 0
def bj(cs):
    s = sum(min(c, 10) for c in cs)
    return s + 10 if 1 in cs and s + 10 <= 21 else s
MG = [[1, 0, 0], [0, 0, 1], [1, 1, 0]]
add("h01_lunar_lander", "Build a lunar-lander game: a lander descends over jagged terrain toward a flat landing pad, firing its main engine against gravity and rotating to steer, with a fuel gauge and crash or landing messages.",
    "{score, fuel, lander: {x, y, vx, vy, angle}}.", [H("ArrowUp", 600, "fuel", "dec")],
    "Holding ArrowUp fires the main engine and burns fuel; the round starts with a full tank. Also expose game.landingOk(vy, angle) returning true only when |vy| <= 2 and |angle| <= 10 (degrees).",
    P("landingOk", [((1.5, 4), True), ((2.5, 0), False), ((-1, 12), False), ((-2, -10), True)]))
add("h02_whack_a_mole", "Make a whack-a-mole game: moles pop out of a grid of holes for short random moments and the player bonks them with the mouse before a countdown runs out.",
    "{score, clicks, timeLeft}.", [CL(0.5, 0.5, "clicks")],
    "Every left click on the canvas, hit or miss, adds one to state.clicks. Also expose game.holeIndex(col, row, cols) returning the row-major index row*cols + col.",
    P("holeIndex", [((2, 1, 3), 5), ((0, 0, 4), 0), ((3, 2, 4), 11)]))
add("h03_alien_wave", "Create a fixed-shooter game where rows of marching aliens step sideways and drop lower at each edge while the player's cannon slides along the bottom and shoots up through crumbling bunkers.",
    "{score, lives, shotsFired, player: {x, y}}.", [H("ArrowRight", 500, "player.x", "inc"), TP("Space", "shotsFired", "inc")],
    "Arrow keys move the cannon, Space fires; begin with the cannon at the bottom centre. Also expose game.marchSpeed(base, killed, total) returning base*(1 + killed/total).",
    P("marchSpeed", [((1, 0, 40), 1), ((2, 20, 40), 3), ((1.5, 39, 40), 1.5 * (1 + 39 / 40))]))
add("h04_paddle_duel", "Build a two-paddle table-tennis game against a computer opponent, where the ball's return angle depends on where it strikes the paddle and the rally speeds up over time.",
    "{score, paddle: {y}, ball: {x, y}} where paddle.y is the vertical canvas position of the player's paddle.", [H("ArrowDown", 500, "paddle.y", "inc")],
    "ArrowUp/ArrowDown move the player's paddle, which starts vertically centred. Also expose game.bounceAngle(offset, half, maxDeg) returning maxDeg*offset/half clamped to the range [-maxDeg, maxDeg].",
    P("bounceAngle", [((0, 50, 60), 0), ((25, 50, 60), 30), ((-80, 50, 60), -60)]))
add("h05_falling_blocks", "Make a falling-block puzzle where tetromino pieces drop into a 10x20 well, can be shifted and rotated, and completed rows clear with a flash.",
    "{score, lines, piece: {x, y, rot}} where piece.x is the active piece's column and piece.rot (0-3) advances on every ArrowUp press, even for the square piece.",
    [TP("ArrowLeft", "piece.x", "dec"), TP("ArrowUp", "piece.rot", "changed")],
    "Spawn each piece near the middle columns. Also expose game.lineScore(n) giving the classic points for clearing n rows at once: 0, 40, 100, 300, 1200 for n = 0..4.",
    P("lineScore", [((0,), 0), ((1,), 40), ((2,), 100), ((4,), 1200)]))
add("h06_wraparound_snake", "Create a snake game on a grid whose edges wrap around to the opposite side, where eating pellets lengthens the snake and biting its own tail ends the run.",
    "{score, length, head: {x, y}, dir} where dir is the string 'up', 'down', 'left' or 'right'.", [TP("ArrowDown", "dir", "changed")],
    "The snake begins moving right. Also expose game.wrap(v, n) returning v wrapped into 0..n-1, i.e. ((v % n) + n) % n.",
    P("wrap", [((-1, 20), 19), ((20, 20), 0), ((7, 20), 7)]))
add("h07_bubble_shooter", "Build a bubble-shooter game: a launcher at the bottom aims at the mouse pointer and fires coloured bubbles that stick to a ceiling cluster, popping groups of matching colours.",
    "{score, aim, shotsFired} where aim is the launcher angle in degrees, updated as the mouse moves.", [MV(0.2, 0.5, "aim"), CL(0.5, 0.3, "shotsFired")],
    "A left click fires toward the pointer. Also expose game.pops(groupSize) returning true when a connected same-colour group of that size bursts (3 or more).",
    P("pops", [((2,), False), ((3,), True), ((7,), True)]))
add("h08_tower_defense", "Make a tower-defence game: waves of creeps follow a path along the top fifth of the canvas toward the exit while the player places turrets that shoot them and earn gold.",
    "{score, gold, towers} where towers is the number of turrets placed.", [CL(0.3, 0.5, "towers")],
    "A left click anywhere below the path places a turret if gold allows; start with enough gold for at least three. Also expose game.towerCost(base, owned) returning base + 25*owned.",
    P("towerCost", [((100, 0), 100), ((100, 3), 175), ((60, 10), 310)]))
add("h09_lane_dodger", "Create a three-lane highway dodging game: oncoming cars and oil slicks scroll down toward the player's car, which hops between lanes.",
    "{score, lane} with lane 0, 1 or 2 from left to right.", [TP("ArrowLeft", "lane", "dec")],
    "Start in the middle lane (1); ArrowLeft/ArrowRight change lane. Also expose game.laneX(lane, width, lanes) returning the lane centre (lane + 0.5)*width/lanes.",
    P("laneX", [((0, 600, 3), 100), ((2, 600, 3), 500), ((1, 800, 4), 300)]))
add("h10_minesweeper", "Build a Minesweeper clone with a 9x9 board of 10 mines: left click reveals, right click flags, empty areas flood-open and numbers show adjacent mines.",
    "{score, revealed, flags, clicks} where clicks counts every left click on the board.", [CL(0.5, 0.5, "clicks")],
    "Also expose game.adjacentMines(grid, r, c) for a 2-D array of 0/1 mine flags, returning how many of the up to eight neighbours of (r, c) hold a mine.",
    P("adjacentMines", [((MG, r, c), adj(MG, r, c)) for r, c in ((1, 1), (0, 1), (2, 2))]))
add("h11_tile_merge", "Make a 2048-style sliding tile game on a 4x4 grid where arrow keys slide every tile, equal tiles merge into their sum and a new 2 or 4 appears after each move.",
    "{score, moves, maxTile} where moves counts every arrow-key press, even one that moves nothing.", [TP("ArrowLeft", "moves", "inc")],
    "Also expose game.slideLeft(row) returning the 4-element row after a left slide, where each tile merges at most once, e.g. [2,2,2,2] becomes [4,4,0,0].",
    P("slideLeft", [((r,), slide_left(r)) for r in ([2, 2, 4, 0], [2, 2, 2, 2], [4, 0, 4, 8], [2, 4, 8, 16])]))
add("h12_archery", "Create an archery range game: the player raises or lowers the bow, a wind indicator pushes arrows sideways, and arrows thud into a ringed target.",
    "{score, arrows, aim: {angle}} where arrows counts arrows released.", [H("ArrowUp", 500, "aim.angle", "inc"), TP("Space", "arrows", "inc")],
    "ArrowUp/ArrowDown change aim.angle, Space releases an arrow. Also expose game.ringScore(dist, radius) returning 10 - floor(10*dist/radius) when dist < radius and 0 otherwise.",
    P("ringScore", [((0, 50), 10), ((12, 50), 8), ((49.9, 50), 1), ((50, 50), 0)]))
add("h13_ice_fishing", "Build an ice-fishing game: a line drops through a hole in the ice into dark water where fish of different sizes swim at different depths, and the player reels them up.",
    "{score, casts, line: {depth}}.", [H("ArrowDown", 600, "line.depth", "inc")],
    "Holding ArrowDown lowers the hook, ArrowUp reels in. Also expose game.fishValue(kg, rare) returning Math.round(kg*10), tripled when rare is true.",
    P("fishValue", [((1.23, False), 12), ((0.8, True), 24), ((4.06, False), 41)]))
add("h14_coin_dash", "Make a side-scrolling platformer where a fox runs and jumps across floating ledges collecting coins, with streak bonuses for chains of coins.",
    "{score, jumps, player: {x, y}} where jumps counts jumps started.", [H("ArrowRight", 500, "player.x", "inc"), TP("Space", "jumps", "inc")],
    "The fox starts standing on solid ground with open floor to its right; Space jumps. Also expose game.coinValue(streak) returning 10*min(streak, 5).",
    P("coinValue", [((0,), 0), ((1,), 10), ((3,), 30), ((9,), 50)]))
add("h15_anagram_race", "Create an anagram race: a scrambled word is shown as letter tiles and the player types the unscrambled word before a timer bar empties.",
    "{score, typed, keystrokes} where keystrokes counts every letter key pressed.", [TP("KeyA", "keystrokes", "inc")],
    "Also expose game.isAnagram(a, b) returning true when the two strings use exactly the same letters, ignoring case and spaces.",
    P("isAnagram", [(("Listen", "Silent"), True), (("Dormitory", "dirty room"), True), (("abc", "abd"), False)]))
add("h16_dots_and_boxes", "Build Dots and Boxes against a simple AI on a 4x4 grid of boxes: click between two dots to draw a line, and completing a box claims it and gives another turn.",
    "{score, linesDrawn, clicks} where clicks counts every left click on the board.", [CL(0.5, 0.5, "clicks")],
    "Also expose game.edgeCount(n) returning the total number of lines in an n-by-n grid of boxes, 2*n*(n + 1).",
    P("edgeCount", [((1,), 4), ((3,), 24), ((5,), 60)]))
add("h17_curling", "Make a curling game: the player sets throw power and curl, stones glide down a sheet of ice with friction, and sweeping extends their slide toward the house.",
    "{score, stones, aim: {power}}.", [H("ArrowUp", 500, "aim.power", "inc")],
    "Holding ArrowUp raises aim.power before a throw. Also expose game.endScore(mine, theirs), given arrays of distances to the button, returning how many of my stones are closer than the opponent's closest stone (0 if theirs is closest).",
    P("endScore", [(([0.5, 1.2, 3], [1.0, 2.0]), curl([0.5, 1.2, 3], [1.0, 2.0])), (([0.3, 0.4, 0.9], [1.0]), 3), (([2.0], [0.7, 1.5]), 0)]))
add("h18_drone_courier", "Create a drone-delivery game: the player flies a quadcopter over a city, picks up parcels from a depot and drops them on rooftops before the battery runs low.",
    "{score, packages, drone: {x, y}} using canvas coordinates (y grows downward).", [H("ArrowUp", 500, "drone.y", "dec")],
    "Arrow keys fly the drone, which starts hovering mid-screen. Also expose game.pay(km, minutes) returning max(0, 5 + 2*km - 0.5*minutes) rounded to 2 decimals.",
    P("pay", [((3, 10), 6), ((10, 4), 23), ((1, 30), 0)]))
add("h19_asteroid_miner", "Build an asteroid-mining game: a little ship rotates and thrusts around a drifting asteroid field, lasering rocks into ore chunks and hauling them home.",
    "{score, ore, ship: {angle}}.", [H("ArrowLeft", 500, "ship.angle", "changed")],
    "ArrowLeft/ArrowRight rotate the ship. Also expose game.oreValue(tons, purity) returning Math.floor(tons*purity*100).",
    P("oreValue", [((2.5, 0.8), math.floor(2.5 * 0.8 * 100)), ((1.3, 0.45), math.floor(1.3 * 0.45 * 100)), ((7, 0.33), math.floor(7 * 0.33 * 100))]))
add("h20_garden_plots", "Make a cosy gardening game: click soil plots to plant seeds, water them, and watch them grow through sprout, bud and bloom stages as in-game days pass.",
    "{score, day, seedsPlanted}.", [CL(0.5, 0.5, "seedsPlanted")],
    "Fill the canvas with plantable plots so a click on any empty plot plants a seed. Also expose game.stage(days, mature) returning min(3, floor(3*days/mature)).",
    P("stage", [((0, 9), 0), ((4, 9), 1), ((6, 9), 2), ((12, 9), 3)]))
add("h21_traffic_signals", "Create a traffic-controller game: cars queue at a four-way junction and the player clicks to cycle the signals, scoring for cars cleared and losing points for crashes.",
    "{score, cars, signalChanges} where signalChanges counts every click on the canvas.", [CL(0.5, 0.5, "signalChanges")],
    "Also expose game.nextLight(colour) returning the next aspect in the cycle green -> yellow -> red -> green.",
    P("nextLight", [(("green",), "yellow"), (("yellow",), "red"), (("red",), "green")]))
add("h22_paper_toss", "Build an office paper-toss game: flick a crumpled paper ball with a mouse drag toward a bin while a desk fan blows a varying crosswind.",
    "{score, throws, wind}.", [DR(0.5, 0.9, 0.5, 0.3, "throws", "inc")],
    "A drag-and-release on the canvas throws; throws counts throws. Also expose game.drift(wind, t) returning 0.5*wind*t*t.",
    P("drift", [((2, 1.5), 2.25), ((-3, 2), -6), ((0, 4), 0)]))
add("h23_star_catcher", "Make a star-catching game: gold, silver and bronze stars tumble from the night sky and the player slides a basket to catch them while dodging falling rocks.",
    "{score, basket: {x}}.", [H("ArrowLeft", 500, "basket.x", "dec")],
    "The basket starts at the bottom centre. Also expose game.starPoints(kind) returning 50 for 'gold', 20 for 'silver', 5 for 'bronze' and 0 for anything else.",
    P("starPoints", [(("gold",), 50), (("silver",), 20), (("bronze",), 5), (("rock",), 0)]))
add("h24_eight_puzzle", "Create a sliding eight-puzzle on a 3x3 board: click a tile next to the gap to slide it, with a move counter and a shuffle that always produces a solvable board.",
    "{score, moves, clicks} where clicks counts every left click on the board.", [CL(0.5, 0.5, "clicks")],
    "Also expose game.solvable(tiles) for a flat array of 9 numbers with 0 as the gap, returning true when the number of inversions among the non-zero tiles is even.",
    P("solvable", [((t,), solvable(t)) for t in ([1, 2, 3, 4, 5, 6, 7, 8, 0], [1, 2, 3, 4, 5, 6, 8, 7, 0], [8, 1, 2, 0, 4, 3, 7, 6, 5])]))
add("h25_dungeon_steps", "Make a turn-based dungeon crawler: the hero moves one tile per key press through a torch-lit grid, bumping into monsters to attack them, collecting potions and finding stairs.",
    "{score, hp, turn, player: {x, y}} with player.x the hero's column.", [TP("ArrowRight", "player.x", "inc")],
    "Start the hero in an open corridor with free floor to its right. Also expose game.damage(atk, def) returning max(1, atk - def).",
    P("damage", [((7, 3), 4), ((2, 9), 1), ((10, 10), 1)]))
add("h26_valet_parking", "Build a top-down valet-parking game: steer a car with momentum through a crowded car park and stop it neatly inside a marked bay without touching other cars.",
    "{score, car: {x, y, angle, speed}}.", [H("ArrowUp", 500, "car.speed", "inc")],
    "ArrowUp accelerates (raising car.speed from rest), ArrowDown brakes, left/right steer. Also expose game.parkedOk(dx, dy, dAngle) returning true when |dx| <= 10, |dy| <= 10 and |dAngle| <= 8.",
    P("parkedOk", [((3, -4, 2), True), ((12, 0, 0), False), ((0, 0, -9), False)]))
add("h27_hot_air_balloon", "Create a hot-air balloon game: heat the envelope with the burner to climb into wind layers blowing different directions and drift to a landing field.",
    "{score, fuel, balloon: {alt}}.", [H("Space", 600, "fuel", "dec")],
    "Holding Space fires the burner and uses fuel; start with a full fuel tank. Also expose game.lift(Tin, Tout) returning the lift factor 1 - Tout/Tin for absolute temperatures.",
    P("lift", [((373, 288), 1 - 288 / 373), ((300, 300), 0), ((350, 280), 1 - 280 / 350)]))
add("h28_conveyor_sort", "Make a conveyor sorting game: red, green and blue parcels ride a belt toward a junction and the player flips a gate to send each one into the matching bin.",
    "{score, sorted, gate} where gate is 'left' or 'right' and Space toggles it.", [TP("Space", "gate", "changed")],
    "Also expose game.binFor(colour) returning 0 for 'red', 1 for 'green', 2 for 'blue' and -1 for anything else.",
    P("binFor", [(("red",), 0), (("green",), 1), (("blue",), 2), (("purple",), -1)]))
add("h29_dice_poker", "Build a dice-poker game with five dice: roll up to three times per turn, click dice to hold them between rolls and score combinations such as pairs, full houses and straights.",
    "{score, rolls} where rolls counts every roll made.", [TP("Space", "rolls", "inc")],
    "Space rolls the unheld dice. Also expose game.isLargeStraight(dice) returning true when the five values are 1-2-3-4-5 or 2-3-4-5-6 in any order.",
    P("isLargeStraight", [(([3, 1, 4, 5, 2],), True), (([2, 3, 4, 5, 6],), True), (([1, 2, 3, 4, 6],), False), (([1, 1, 2, 3, 4],), False)]))
add("h30_blackjack", "Make a blackjack table game against a dealer who stands on 17: deal two cards each, hit or stand, with animated cards, chip betting and bust detection.",
    "{score, hands, playerTotal} where hands counts hands dealt.", [TP("KeyD", "hands", "inc")],
    "D deals a new hand, H hits and S stands. Also expose game.handValue(cards) for card ranks 1-13 (1 = ace, 11-13 = face cards worth 10), counting one ace as 11 whenever that does not exceed 21.",
    P("handValue", [((c,), bj(c)) for c in ([1, 13], [1, 1, 9], [10, 5, 9], [1, 1, 1])]))
assert len(T) == 30 and len({t["id"] for t in T}) == 30
