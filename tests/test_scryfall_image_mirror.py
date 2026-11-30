"""Artwork must be addressable by printing and face, just like full cards."""

from pathlib import Path

from scripts.scryfall_image_mirror import extract_download_tasks


def test_artwork_is_mirrored_by_printing_even_without_scanner_corpus():
    root = Path("/mirror")
    for sid in ("aa-one", "bb-reprint"):
        card = {
            "id": sid,
            "illustration_id": "shared-art",
            "image_uris": {"normal": "full-card", "art_crop": "artwork"},
        }
        assert list(extract_download_tasks(card, root, None, {"shared-art"})) == [
            ("full-card", root / sid[:2] / sid / "front/normal.jpg"),
            ("artwork", root / sid[:2] / sid / "front/art_crop.jpg"),
        ]


def test_both_faces_get_their_own_artwork():
    card = {
        "id": "aa-double",
        "card_faces": [
            {"image_uris": {"art_crop": "front-art"}},
            {"image_uris": {"art_crop": "back-art"}},
        ],
    }
    assert list(extract_download_tasks(card, Path("/mirror"), None, set())) == [
        ("front-art", Path("/mirror/aa/aa-double/front/art_crop.jpg")),
        ("back-art", Path("/mirror/aa/aa-double/back/art_crop.jpg")),
    ]
