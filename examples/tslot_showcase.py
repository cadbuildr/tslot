"""T-slot showcase: a 1010 table with corner brackets and end caps, and a
1515 box joined with anchor fasteners, side by side, with their BOMs."""

from cadbuildr.foundation import Assembly, show

from cadbuildr import tslot

table = tslot.table(800, 500, 750, series="1010")  # corner brackets, end caps
box = tslot.box(600, 400, 300, series="1515", joints="anchor")

for name, frame in (("table", table), ("box", box)):
    print(f"\n{name}\n{frame.bom_table()}")
    problems = frame.check()
    print("check:", problems or "OK")

scene = Assembly()
scene.add_component(table)
scene.add_component(box, tf=[900, 0, 0])
show(scene)
