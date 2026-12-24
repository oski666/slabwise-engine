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
            return week, meta, state[:7]
        except Exception as exc:
            print(f"Checkpoint {week} skipped: {exc}", flush=True)
    return None
