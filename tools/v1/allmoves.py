from turnmoves import build, MOVES3
import importlib
for m in ('moves8', 'moves9', 'moves10', 'moves11'):
    try:
        importlib.import_module(m)
    except ModuleNotFoundError as e:
        if e.name != m:
            raise
