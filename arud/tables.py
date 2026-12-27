"""Generate C++ pattern data from the same iEasyBooks tables used to build the font."""
from pathlib import Path
import itertools
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "third_party/poetry-kitab/scripts"))
import arud_engine as engine


def generate():
    # Keep the original division into feet alongside the concatenated patterns.
    original = engine.expand_patterns
    try:
        engine.expand_patterns = lambda choices: list(itertools.product(*choices))
        patterns = engine.build_submeter_languages()
    finally:
        engine.expand_patterns = original
    assert set(patterns) <= set(engine.SUBMETER_PRIORITY)
    print("// Generated from iEasyBooks Poetry Kitab, MIT. See third_party/poetry-kitab/LICENSE.")
    print("static const Pattern patterns[] = {")
    for form in engine.SUBMETER_PRIORITY:
        for feet in patterns.get(form, []):
            name = engine.METER_EN_TO_AR[engine.base_meter(form)]
            print('    {"%s", "%s", "%s", "%s"},' % (form, name, "".join(feet), " ".join(feet)))
    print("};")
    print("static const std::map<Text, std::map<int, char>> special = {")
    for word, changes in engine.HIDDEN_ALIF_EXACT.items():
        items = ", ".join("{%d, '%s'}" % (i, '-' if action == 'silent' else '+')
                          for i, action in changes.items())
        print('    {U"%s", {%s}},' % (word, items))
    print("};")
    print("static const std::set<Text> relatives = {")
    for word in sorted(engine.SINGLE_LAM_REL):
        print('    U"%s",' % word)
    print("};")


if __name__ == "__main__":
    generate()
