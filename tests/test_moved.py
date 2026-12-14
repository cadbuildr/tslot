"""cadbuildr-tslot 0.3.0 only pulls in cadbuildr-frames, which ships the code."""

import warnings


def test_old_import_still_resolves_to_frames_tslot():
    from cadbuildr.frames import tslot as new

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        from cadbuildr import tslot as old

    assert old.table is new.table
