# SPDX-License-Identifier: CC-BY-SA-4.0
"""Check installed socket orientation, contact nets, local domains and ring continuity."""
import csv
from collections import defaultdict
from pathlib import Path

import pcbnew as pcb

ROOT = Path(__file__).resolve().parents[2] / "hardware"


def load(name):
    path = ROOT / name / (name + ".kicad_pcb")
    text = path.read_text()
    assert text.count('(color "Black")') == 2, name
    assert text.count('(color "White")') == 2, name
    assert '(rev "1.7")' in text
    board = pcb.LoadBoard(str(path))
    return board


def check(count, carriers):
    name = f"TorusBridge_A{count * 4}"
    lid = load(name)
    sockets = {f.GetReference(): f for f in lid.GetFootprints()}
    assert len(sockets) == count * 8
    groups = defaultdict(list)
    used = set()
    with (ROOT / name / "contacts.csv").open() as stream:
        for j, contact, card, side, ref, pin, signal, link in list(csv.reader(stream))[1:]:
            card = int(card)
            assert 0 <= card < count
            assert (j, contact) not in used
            used.add((j, contact))
            pad = sockets[j].FindPadByNumber(contact)
            assert pad.GetNetname() == link, (j, contact, link)
            x, y = pcb.ToMM(pad.GetPosition())
            front = (contact[0] == "A") == (side == "Base")
            assert abs(y - (count * 40.64 - 4.9 - card * 40.64
                           - (30.84 if side == "Mezz" else 0)
                           + (-2.3 if contact[0] == "A" else 2.3))) < .001
            x = x + 60 if side == "Base" else 308 - (x + 60)
            fp = carriers[side].FindFootprintByReference(ref)
            matches = [d for d in fp.Pads() if d.GetNumber() == pin and
                       d.IsOnLayer(pcb.F_Cu if front else pcb.B_Cu) and
                       abs(pcb.ToMM(d.GetPosition())[0] - x) < .001]
            assert len(matches) == 1, (j, contact, card, ref, pin, x)
            finger = matches[0]
            assert finger.GetNetname() == signal
            assert abs(pcb.ToMM(finger.GetPosition())[1] - 5.48) < .001
            if int(contact[1:]) % 3 == 1:
                assert signal == "GND", (ref, contact, signal)
            if link == "GND":
                assert signal == "GND" or (ref.startswith("J_BRIDGE") and signal.endswith("PRSNT_N"))
            else:
                groups[link].append((card, side, ref, signal))
    assert len(used) == count * 448
    assert len(groups) == count * 65
    for link, ends in groups.items():
        assert len(ends) == 2, (link, ends)
        (a, left, src, tx), (b, right, dst, rx) = ends
        ring = src.startswith("J_BRIDGE")
        assert ring == dst.startswith("J_BRIDGE")
        if ring and count == 2:
            assert a != b and left == right
        else:
            assert a == b and left != right
        if src.startswith("J_MGMT") or "CLK" in tx:
            assert tx == rx, ends
        else:
            assert tx.split("_")[-1] == rx.split("_")[-1]
            assert ("_TX" in tx) != ("_TX" in rx)
            assert tx.split("_")[-2][2:] == rx.split("_")[-2][2:]
            if src.startswith("J_INT1"):
                assert tx.split("_")[1] == rx.split("_")[1]
    print(f"{name}: {len(used)} contacts, {len(groups)} point-to-point connections")


if __name__ == "__main__":
    boards = {side: load("TorusCore_A4_" + side) for side in ("Base", "Mezz")}
    for board in boards.values():
        assert min(min(d.GetStart().y, d.GetEnd().y) for d in board.GetDrawings()
                   if d.GetLayer() == pcb.Edge_Cuts) == 0
    for size in (1, 2):
        check(size, boards)
