"""The least belt a block of n machines of w x w can have, without drawing it.
Touch: every machine has a hand, with a belt tile behind it, so all of the machine lies within w + 1 of that tile. Moving along a joined belt, each
further tile brings at most 2w + 3 new tiles into that reach, and these must hold the machines, their hands and the belt itself:
    n (w^2 + 1) + L <= (2w + 3)^2 + (L - 1)(2w + 3).   Holds for any shape of belt, with turns and branches, but not for undergrounds.
Carry: a belt tile moves 15 items a second one tile on, so tiles >= items a second x mean distance / 15; from one source the mean distance to an area A is
at least 2/3 sqrt(A / 2)."""
import math
touch = lambda n, w: max(0, n * (w * w + 1) / (2 * w + 2) - (2 * w + 3))
rows = lambda n, w: n * w / 2                                      # straight rows, machines on both sides, joins left out
carry = lambda n, w, d, speed=15: n * d * 2 / 3 * math.sqrt(n * w * (w + 3) / 2) / speed
if __name__ == '__main__':
    for n in (10, 100, 300, 1000, 3000): print(n, 'assemblers: one belt touching all, at least', round(touch(n, 3)), '; in straight rows', round(rows(n, 3)), '; carrying 1 item/s each from one place, at least', round(carry(n, 3, 1)), '; 0.3 item/s', round(carry(n, 3, 0.3)))
