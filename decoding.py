"""Decoding options for llm.generate(), chosen by a parameter.

Command line:  python rag_compare.py --decoding top_p
Environment:   DECODING=top_p
The command line wins; the default is greedy.
"""
import argparse
import os

# top_k=0 and top_p=1.0 switch those filters off, so each method acts alone
DECODING_METHODS = {
    "greedy": {"do_sample": False, "num_beams": 1},
    # Sampling : More varied wording; higher temperature means more randomness
    "sampling": {"do_sample": True, "num_beams": 1, "temperature": 0.7,
                 "top_k": 0, "top_p": 1.0},
    # top_p : Picks from the likeliest tokens that together reach 90% probability
    "top_p": {"do_sample": True, "num_beams": 1, "top_p": 0.9, "top_k": 0},
    # top_k : Picks from the 50 likeliest tokens
    "top_k": {"do_sample": True, "num_beams": 1, "top_k": 50, "top_p": 1.0},
    # Beam search : Keeps several candidate answers in progress; slower and uses more memory
    "beam": {"do_sample": False, "num_beams": 4},
}


def get_decoding():
    """Return the generate() settings for the selected method."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--decoding",
        choices=DECODING_METHODS,
        default=os.environ.get("DECODING") or "greedy",
    )
    name = parser.parse_known_args()[0].decoding
    # argparse doesn't validate defaults, so check the environment value too
    if name not in DECODING_METHODS:
        raise SystemExit(f"Unknown decoding method: {name}")
    print(f"Decoding method: {name}")
    return DECODING_METHODS[name]