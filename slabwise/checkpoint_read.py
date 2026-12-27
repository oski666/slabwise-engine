"""Select only prefiltered, trusted internal checkpoints, newest first."""
import pickle


def readable(candidates, *, shape=None):
    for week, path, meta in sorted(candidates, key=lambda x: x[0], reverse=True):
        if type(week) is not int or week < 0:
            continue
        try:
            with open(path, "rb") as stream:
                state = pickle.load(stream)
            if not isinstance(state, (tuple, list)) or len(state) < 7:
                raise ValueError("missing grade indices")
            if shape is not None:
                expected = (week + 1, *shape)
                if any(arr.shape != expected for arr in state[4:6]):
                    raise ValueError("unexpected history dimensions")
            elif not hasattr(state[0], "p"):
                raise ValueError("missing model parameters")
            if shape is None and isinstance(meta, dict):
                expected = (week + 1, len(meta["cards"]), 4)
                if any(arr.shape != expected for arr in state[4:6]):
                    raise ValueError("history dimensions disagree with checkpoint metadata")
            return week, meta, state[:7]
        except Exception as exc:
            print(f"Checkpoint {week} skipped: {exc}", flush=True)
    return None


def saved_week(path):
    """Ignore incomplete metadata during retention, just as during selection."""
    import json
    from pathlib import Path

    try:
        with Path(path).with_suffix(".json").open(encoding="utf-8") as stream:
            header = json.load(stream)
    except (OSError, ValueError):
        return None
    week = header.get("w") if isinstance(header, dict) else None
    return week if type(week) is int and week >= 0 else None
