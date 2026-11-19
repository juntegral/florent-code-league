"""Write probe bot folders victim/, thief_drain/, thief_deadend/, thief_facing/ from template.py."""
import os
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "template.py")).read()
for role in ("victim", "victim2", "thief_drain", "thief_deadend", "thief_facing"):
    os.makedirs(os.path.join(here, role), exist_ok=True)
    open(os.path.join(here, role, "main.py"), "w").write(src.replace("@ROLE@", role))
    print("wrote", role)
