# Repository guidance

This is the source repository for a portable FDE Companion AI Harness. For an explicit FDE companion session, read HARNESS.md and use catalog.json to locate selected capabilities. Repository maintenance, naming, translation and ordinary coding do not automatically invoke an FDE workshop or every bundled skill.

Maintain canonical core and skills here; host packages are generated outputs. Resolve references locally. Do not load eval expected answers as runtime context, change existing helper contracts casually, initialize external engines or publish data as part of a local check.

Checks: `python tools/validate.py` and `python -m unittest discover -s tests -v`. Tests use temporary directories and synthetic input. Optional dependencies are declared separately; never install them implicitly. Document observed checks separately from unexecuted host/model behavior.
